"""P02b (CHG-0463): stage-by-stage latency of warm Web turns, from existing traces.

Reads one run directory (``browser-capture.json`` + ``traces/*.jsonl``), keeps the
warm turns (``perf_phase == 'warm'``) and, per turn, builds the span tree of its
correlation id. Reports, per span name, the inclusive time (sum per turn), the
call count, and the *exclusive* time of the top-level request stages, plus the
browser-side gap between the job end and display. Medians over n turns; no
percentile is claimed beyond what n supports. Read-only.

    python scripts/phase7/recovery/p02b_latency_stages.py --run-dir <run> [--out <json>]
"""
from __future__ import annotations

import argparse
import glob
import json
import statistics
from collections import defaultdict
from datetime import datetime
from pathlib import Path


def _ts(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00')).timestamp()


def load(run_dir):
    capture = json.loads((run_dir / 'browser-capture.json').read_text(encoding='utf-8'))
    spans = defaultdict(list)
    for path in glob.glob(str(run_dir / 'traces' / '*.jsonl')):
        for line in open(path, encoding='utf-8'):
            row = json.loads(line)
            if row.get('correlation_id'):
                spans[row['correlation_id']].append(row)
    return capture, spans


def turn_breakdown(rows):
    by_id = {r['run_id']: r for r in rows}
    children = defaultdict(list)
    for r in rows:
        children[r.get('parent_run_id')].append(r)
    inclusive, counts = defaultdict(float), defaultdict(int)
    intervals = defaultdict(list)
    for r in rows:
        inclusive[r['name']] += r['duration_ms'] / 1000
        counts[r['name']] += 1
        start = _ts(r['start_time'])
        intervals[r['name']].append((start, start + r['duration_ms'] / 1000))
    # Wall time occupied by each span name (union of intervals): parallel source reads
    # in worker threads make the inclusive sums larger than the elapsed time.
    union = {}
    for name, spans in intervals.items():
        total, end = 0.0, None
        for a, b in sorted(spans):
            if end is None or a > end:
                total += b - a
                end = b
            elif b > end:
                total += b - end
                end = b
        union[name] = total

    def exclusive(r):
        return r['duration_ms'] / 1000 - sum(c['duration_ms'] / 1000 for c in children[r['run_id']])
    excl = defaultdict(float)
    for r in rows:
        excl[r['name']] += max(0.0, exclusive(r))
    # Attribution of the nested integrity/authorization work to its top-level ancestor.
    def ancestor(r):
        seen = r
        while seen.get('parent_run_id') in by_id:
            parent = by_id[seen['parent_run_id']]
            if parent['name'] == 'job.execute':
                return seen['name']
            seen = parent
        return seen['name']
    attributed = defaultdict(float)
    for r in rows:
        if r['name'] in {'request.integrity', 'request.service_binding', 'request.corpus_reauthorization',
                         'request.authorization'} and not any(
                by_id.get(r.get('parent_run_id'), {}).get('name') == r['name'] for _ in [0]):
            attributed[f"{r['name']} <- {ancestor(r)}"] += r['duration_ms'] / 1000
    job = [r for r in rows if r['name'] == 'job.execute']
    job_end = max((_ts(r['end_time']) for r in job), default=None)
    return dict(inclusive=inclusive, counts=counts, exclusive=excl, union=union, attributed=attributed, job_end=job_end)


def summarize(run_dir):
    capture, spans = load(run_dir)
    turns = [t for t in capture['turns'] if t.get('perf_phase') == 'warm' and t.get('state') == 'complete']
    per = []
    for t in turns:
        b = turn_breakdown(spans.get(t['correlation_id'], []))
        submit = _ts(t['submit_ts_utc'])
        display_end = submit + t['display_ms'] / 1000
        b['wall'] = t['wall_s']
        b['job_to_display'] = (display_end - b['job_end']) if b['job_end'] else None
        b['case'] = t['case_id']
        per.append(b)

    def med(values):
        values = [v for v in values if v is not None]
        return round(statistics.median(values), 3) if values else None
    names = sorted({n for b in per for n in b['inclusive']})
    stages = {n: dict(median_wall_s=med([b['union'].get(n, 0.0) for b in per]),
                      median_inclusive_s=med([b['inclusive'].get(n, 0.0) for b in per]),
                      median_exclusive_s=med([b['exclusive'].get(n, 0.0) for b in per]),
                      median_calls=med([b['counts'].get(n, 0) for b in per])) for n in names}
    attributed = sorted({n for b in per for n in b['attributed']})
    return dict(run=run_dir.name, n_warm=len(per), wall_median_s=med([b['wall'] for b in per]),
                wall_values_s=[b['wall'] for b in per],
                job_execute_median_s=med([b['inclusive'].get('job.execute', 0.0) for b in per]),
                job_to_display_median_s=med([b['job_to_display'] for b in per]),
                stages=stages,
                nested_checks_by_parent={n: med([b['attributed'].get(n, 0.0) for b in per]) for n in attributed},
                cases=[b['case'] for b in per])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    out = summarize(args.run_dir)
    text = json.dumps(out, ensure_ascii=False, indent=2)
    if args.out:
        args.out.write_text(text, encoding='utf-8')
    top = sorted(out['stages'].items(), key=lambda kv: -(kv[1]['median_wall_s'] or 0))[:40]
    print(f"n_warm={out['n_warm']} wall_median={out['wall_median_s']} job={out['job_execute_median_s']} "
          f"job_to_display={out['job_to_display_median_s']}")
    for name, s in top:
        print(f"{name:45s} wall {s['median_wall_s']:7.3f}  incl {s['median_inclusive_s']:7.3f}  excl {s['median_exclusive_s']:7.3f}  calls {s['median_calls']}")
    for name, value in out['nested_checks_by_parent'].items():
        print(f"  {name:70s} {value}")


if __name__ == '__main__':
    main()
