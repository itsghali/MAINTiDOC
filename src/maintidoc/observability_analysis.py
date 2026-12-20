"""Interval-accurate span analyzer (never double-counts nested/overlapping spans)."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
import json
from pathlib import Path
from typing import Any


def _parse_iso_ms(value: str) -> float:
    return datetime.fromisoformat(value).timestamp() * 1000.0


def _merge_intervals(intervals: list[tuple[float, float]]) -> list[tuple[float, float]]:
    if not intervals:
        return []
    ordered = sorted((float(s), float(e)) for s, e in intervals if e >= s)
    if not ordered:
        return []
    merged: list[tuple[float, float]] = [ordered[0]]
    for start, end in ordered[1:]:
        prev_s, prev_e = merged[-1]
        if start <= prev_e:
            merged[-1] = (prev_s, max(prev_e, end))
        else:
            merged.append((start, end))
    return merged


def _merged_duration(intervals: list[tuple[float, float]]) -> float:
    return sum(end - start for start, end in _merge_intervals(intervals))


def _has_overlap(intervals: list[tuple[float, float]]) -> bool:
    ordered = sorted((float(s), float(e)) for s, e in intervals if e >= s)
    for i in range(1, len(ordered)):
        if ordered[i][0] < ordered[i - 1][1]:
            return True
    return False


def _normalize_span(raw: dict[str, Any]) -> dict[str, Any] | None:
    name = raw.get('name') or raw.get('operation')
    if not isinstance(name, str) or not name:
        return None
    if 'start_time' in raw and 'end_time' in raw:
        try:
            start_ms = _parse_iso_ms(str(raw['start_time']))
            end_ms = _parse_iso_ms(str(raw['end_time']))
        except ValueError:
            return None
        dur_raw = raw.get('duration_ms')
        duration_ms = float(dur_raw) if isinstance(dur_raw, (int, float)) else max(0.0, end_ms - start_ms)
        if end_ms < start_ms:
            end_ms = start_ms + max(0.0, duration_ms)
    elif 'start_ms' in raw and 'elapsed_ms' in raw:
        start_ms = float(raw['start_ms'])
        duration_ms = max(0.0, float(raw['elapsed_ms']))
        end_ms = start_ms + duration_ms
    else:
        return None
    return {
        'name': name,
        'run_id': raw.get('run_id'),
        'parent_run_id': raw.get('parent_run_id'),
        'trace_id': raw.get('trace_id'),
        'correlation_id': raw.get('correlation_id'),
        'start_ms': start_ms,
        'end_ms': end_ms,
        'duration_ms': max(0.0, duration_ms),
        'status': raw.get('status', 'ok'),
        'metadata': raw.get('metadata') if isinstance(raw.get('metadata'), dict) else (
            raw.get('measurements') if isinstance(raw.get('measurements'), dict) else {}
        ),
    }


def _subtract_merged(base: list[tuple[float, float]], cut: list[tuple[float, float]]) -> float:
    """Duration of union(base) minus union(cut) (interval arithmetic, no double count)."""
    remaining = 0.0
    cuts = _merge_intervals(cut)
    for start, end in _merge_intervals(base):
        cursor = start
        for cs, ce in cuts:
            if ce <= cursor or cs >= end:
                continue
            if cs > cursor:
                remaining += cs - cursor
            cursor = max(cursor, ce)
            if cursor >= end:
                break
        if cursor < end:
            remaining += end - cursor
    return remaining


# Spans whose instances must carry these measurements to be considered measured.
_EXPECTED_MEASUREMENTS = {
    'runtime.worker_reply': ('worker_seconds',),
    'job.queue_wait': ('queue_wait_seconds',),
    'job.readiness_wait': ('readiness_wait_seconds',),
}
_MAX_INSTANCES = 50


def _child_intervals_for(span: dict[str, Any], children_by_parent: dict[str, list[dict[str, Any]]]) -> list[tuple[float, float]]:
    rid = span.get('run_id')
    if not isinstance(rid, str) or not rid:
        return []
    out: list[tuple[float, float]] = []
    for child in children_by_parent.get(rid, ()):
        cs = max(span['start_ms'], child['start_ms'])
        ce = min(span['end_ms'], child['end_ms'])
        if ce > cs:
            out.append((cs, ce))
    return out


_SUMMED_COUNTERS = (
    'cache_hits',
    'cache_misses',
    'worker_reused',
    'model_calls',
    'mcp_calls',
    'candidate_count',
    'result_count',
    'rerank_count',
    'admission_warm',
    'admission_warming',
    'admission_degraded',
    'memory_refused',
    'memory_measured',
)
_MAX_MEASUREMENTS = (
    'queue_wait_seconds',
    'worker_startup_seconds',
    'torch_import_seconds',
    'model_loading_seconds',
    'inference_api_seconds',
    'gpu_lock_wait_seconds',
    'cold_load_seconds',
    'readiness_wait_seconds',
    'commit_available_bytes',
    'commit_required_bytes',
    'commit_deficit_bytes',
    'physical_available_bytes',
)


def analyze_trace_spans(raw_spans: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute wall time, per-span inclusive (merged), exclusive, and overlap diagnostics."""
    spans = [s for s in (_normalize_span(item) for item in raw_spans) if s is not None]
    if not spans:
        return {
            'span_count': 0,
            'wall_ms': 0.0,
            'overlap_detected': False,
            'has_parent_links': False,
            'concurrent_operations': [],
            'interrupted_parent_count': 0,
            'error_span_count': 0,
            'measurement_status': 'MISSING',
            'spans': {},
        }

    children_by_parent: dict[str, list[dict[str, Any]]] = defaultdict(list)
    has_parent_links = False
    for s in spans:
        pid = s.get('parent_run_id')
        if isinstance(pid, str) and pid:
            children_by_parent[pid].append(s)
            has_parent_links = True

    all_intervals = [(s['start_ms'], s['end_ms']) for s in spans]
    known_ids = {s['run_id'] for s in spans if isinstance(s.get('run_id'), str)}
    # A child whose parent never closed means the parent was interrupted (spans are
    # only written on exit): keep it visible instead of silently dropping time.
    missing_parents = sorted({s['parent_run_id'] for s in spans
                              if isinstance(s.get('parent_run_id'), str) and s['parent_run_id']
                              and s['parent_run_id'] not in known_ids})
    origin = min(s['start_ms'] for s in spans)
    by_name: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for s in spans:
        by_name[s['name']].append(s)

    summary_by_name: dict[str, dict[str, Any]] = {}
    any_overlap = False
    for name, items in by_name.items():
        intervals = [(s['start_ms'], s['end_ms']) for s in items]
        overlap = _has_overlap(intervals)
        if overlap:
            any_overlap = True
        inclusive_ms = _merged_duration(intervals)
        sum_duration_ms = sum(s['duration_ms'] for s in items)
        instances = []
        all_child_cov: list[tuple[float, float]] = []
        if has_parent_links:
            exclusive_ms = 0.0
            for s in items:
                child = _child_intervals_for(s, children_by_parent)
                all_child_cov.extend(child)
                own = max(0.0, (s['end_ms'] - s['start_ms']) - _merged_duration(child))
                exclusive_ms += own
                instances.append((s, own))
            exclusive_merged_ms = _subtract_merged(intervals, all_child_cov)
        else:
            exclusive_ms = inclusive_ms
            exclusive_merged_ms = inclusive_ms
            instances = [(s, s['end_ms'] - s['start_ms']) for s in items]
        expected = _EXPECTED_MEASUREMENTS.get(name, ())
        unmeasured = sum(1 for s in items if expected and not any(
            isinstance(s['metadata'].get(k), (int, float)) for k in expected))
        counters: dict[str, int] = {}
        measurements: dict[str, float] = {}
        for s in items:
            meta = s['metadata']
            for ck in _SUMMED_COUNTERS:
                val = meta.get(ck)
                if type(val) in (int, bool):
                    counters[ck] = counters.get(ck, 0) + int(val)
            for mk in _MAX_MEASUREMENTS:
                val = meta.get(mk)
                if isinstance(val, (int, float)):
                    measurements[mk] = max(measurements.get(mk, 0.0), float(val))
        entry: dict[str, Any] = {
            'count': len(items),
            'error_count': sum(1 for s in items if s['status'] == 'error'),
            'inclusive_merged_ms': round(inclusive_ms, 3),
            'inclusive_sum_ms': round(sum_duration_ms, 3),
            'exclusive_sum_ms': round(exclusive_ms, 3),
            # Backward-compatible aliases (prefer the explicit *_merged_ms / *_sum_ms fields).
            'inclusive_ms': round(inclusive_ms, 3),
            'exclusive_ms': round(exclusive_ms, 3),
            'max_inclusive_ms': round(max(s['duration_ms'] for s in items), 3),
            'sum_duration_ms': round(sum_duration_ms, 3),
            'overlap_detected': overlap,
            # R1-B: explicit separation. per-instance exclusive (sum may exceed wall when
            # instances run in parallel) vs merged exclusive (<= inclusive_merged_ms).
            'exclusive_merged_ms': round(exclusive_merged_ms, 3),
            'exclusive_max_instance_ms': round(max((own for _, own in instances), default=0.0), 3),
            'instances': [
                {'offset_ms': round(sp['start_ms'] - origin, 3),
                 'inclusive_ms': round(sp['end_ms'] - sp['start_ms'], 3),
                 'exclusive_ms': round(own, 3), 'status': sp['status']}
                for sp, own in sorted(instances, key=lambda x: x[0]['start_ms'])[:_MAX_INSTANCES]
            ],
        }
        if unmeasured:
            entry['missing_measurement_count'] = unmeasured
        if overlap:
            entry['overlap_note'] = (
                'Parallel/overlapping instances detected: exclusive_sum_ms sums each instance '
                'independently and may exceed inclusive_merged_ms.'
            )
        if counters:
            entry['counters'] = counters
        if measurements:
            entry['max_measurements'] = {k: round(v, 4) for k, v in measurements.items()}
        summary_by_name[name] = entry

    sorted_spans = dict(sorted(summary_by_name.items(), key=lambda kv: (-kv[1]['inclusive_ms'], kv[0])))
    # Distinct operations running concurrently under the same parent.
    concurrent: set[tuple[str, str]] = set()
    for siblings in children_by_parent.values():
        ordered = sorted(siblings, key=lambda x: x['start_ms'])
        for i, first in enumerate(ordered):
            for second in ordered[i + 1:]:
                if second['start_ms'] >= first['end_ms']:
                    break
                if first['name'] != second['name']:
                    concurrent.add(tuple(sorted((first['name'], second['name']))))
    return {
        'span_count': len(spans),
        'wall_ms': round(_merged_duration(all_intervals), 3),
        'overlap_detected': any_overlap or bool(concurrent),
        'has_parent_links': has_parent_links,
        'concurrent_operations': [list(pair) for pair in sorted(concurrent)],
        'interrupted_parent_count': len(missing_parents),
        'error_span_count': sum(1 for sp in spans if sp['status'] == 'error'),
        'spans': sorted_spans,
    }


def load_jsonl_spans(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.is_file():
        return rows
    for line in path.read_text(encoding='utf-8-sig', errors='replace').splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            rows.append(obj)
    return rows


def analyze_by_correlation(raw_spans: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in raw_spans:
        cid = item.get('correlation_id')
        if isinstance(cid, str) and cid:
            groups[cid].append(item)
    return {cid: analyze_trace_spans(items) for cid, items in sorted(groups.items())}
