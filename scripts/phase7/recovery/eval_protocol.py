"""R1 evaluation protocol: separates Smoke (A), Functional Correctness (B), and Performance (C).

A terminal browser state (e.g. 'Terminé', 'Interrompu', 'Annulé') NEVER qualifies an
answer as correct. Semantic citation support requires an independent reviewer record
(human or external independent audit) — the answering LLM is never the sole judge.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import sys
import unicodedata
from typing import Any

# Ensure src/ is importable when run as a script.
_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / 'src'))

from maintidoc.observability_analysis import analyze_by_correlation, load_jsonl_spans


def _fold(text: str) -> str:
    norm = unicodedata.normalize('NFKD', (text or '').casefold())
    stripped = ''.join(ch for ch in norm if not unicodedata.combining(ch))
    return re.sub(r'\s+', ' ', stripped).strip()


def _matches_any(haystack: str, variants: list[str] | str) -> bool:
    folded = _fold(haystack)
    options = [variants] if isinstance(variants, str) else list(variants)
    return any(_fold(opt) in folded for opt in options if opt)


def _matches_pattern(haystack: str, patterns: list[str] | str) -> bool:
    """Regex alternatives (written in folded ASCII form) matched on accent/case-folded text.

    Evaluation fixtures only; runtime code never contains document-specific answers.
    """
    folded = _fold(haystack)
    options = [patterns] if isinstance(patterns, str) else list(patterns)
    for pattern in options:
        try:
            if pattern and re.search(pattern, folded):
                return True
        except re.error:
            continue
    return False


def _normalize_decision(raw_decision: str | None) -> str | None:
    if not isinstance(raw_decision, str):
        return None
    val = raw_decision.strip().lower()
    if val in {'refused', 'refusal', 'refuse'}:
        return 'refuse'
    if val in {'clarify', 'clarification'}:
        return 'clarify'
    if val in {'abstain', 'abstention'}:
        return 'abstain'
    if val == 'answer':
        return 'answer'
    return val


def classify_failure(turn: dict[str, Any], case: dict[str, Any]) -> str:
    error = turn.get('error')
    reason = turn.get('error_reason')
    state = turn.get('state')
    if reason == 'RUNTIME_REVISION_INCOMPATIBLE':
        return 'RUNTIME_REVISION_INCOMPATIBLE'
    if reason in {'PAYLOAD_DECODE_FAILED', 'PAYLOAD_CHECKSUM_MISMATCH', 'CHECKPOINT_INVALID', 'REVISION_MISMATCH', 'BUDGET_MISMATCH', 'STORAGE_KEY_MISMATCH'}:
        return 'DATA_INTEGRITY_FAILURE'
    if error in {'INFRA_FAILURE', 'MEMORY_ERROR', 'COMMIT_EXHAUSTED'} or reason == 'INFRA_FAILURE':
        return 'INFRA_FAILURE'
    if error == 'ACCESS_DENIED':
        return 'AUTHORIZATION_FAILURE'
    if error in {'STORAGE_UNAVAILABLE', 'AUTHORITY_UNAVAILABLE'}:
        return 'STORAGE_FAILURE'
    if error == 'CONSISTENCY_FAILED':
        return 'DATA_INTEGRITY_FAILURE'
    if error in {'MODEL_UNAVAILABLE', 'ENCODING_FAILED', 'RESOURCE_LIMIT', 'EXECUTION_FAILED', 'EXECUTION_INTERRUPTED'}:
        return 'MODEL_OR_RETRIEVAL_FAILURE'
    if state in {'failed', 'cancelled'} or error:
        return 'RUNTIME_ERROR'
    expected = _normalize_decision(case.get('expected_decision'))
    actual = _normalize_decision(turn.get('decision'))
    if expected in {'abstain', 'clarify', 'refuse'} and actual == expected:
        return 'LEGITIMATE_ABSTENTION_OR_REFUSAL'
    if expected == 'answer' and actual in {'abstain', 'clarify', 'refuse', None}:
        return 'UNEXPECTED_ABSTENTION'
    return 'NONE'


def evaluate_turn(
    turn: dict[str, Any],
    case: dict[str, Any],
    *,
    independent_reviews: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Evaluate a single turn strictly across Track A (smoke), Track B (correctness), and Track C (perf)."""
    case_id = str(case.get('id') or turn.get('case_id') or 'unknown')
    state = str(turn.get('state') or 'unknown')
    error = turn.get('error')
    error_reason = turn.get('error_reason')
    decision = _normalize_decision(turn.get('decision'))
    expected_decision = _normalize_decision(case.get('expected_decision', 'answer'))
    claims = turn.get('claims') if isinstance(turn.get('claims'), list) else []
    evidence = turn.get('evidence') if isinstance(turn.get('evidence'), list) else []
    clarification = str(turn.get('clarification') or '')
    answer_text = ' '.join(
        [str(c.get('statement') or '') for c in claims if isinstance(c, dict)] + ([clarification] if clarification else [])
    ).strip()

    # Track A — Browser Execution Smoke (never implies correctness)
    smoke_ok = (
        turn.get('accepted_status') == 202
        and state in {'complete', 'failed', 'cancelled'}
        and not turn.get('csp_violations')
    )
    smoke_verdict = 'SMOKE_ONLY_PASS' if smoke_ok else 'SMOKE_FAIL'

    # Track B — Functional Correctness
    checks: dict[str, Any] = {}
    failures: list[str] = []

    completed_ok = (state == 'complete' and not error)
    checks['completed_without_error'] = completed_ok
    if not completed_ok:
        failures.append(classify_failure(turn, case))

    accepted = [_normalize_decision(d) for d in (case.get('accepted_decisions') or [])]
    if accepted:
        decision_ok = decision in accepted
    else:
        decision_ok = (decision == expected_decision) if expected_decision else (decision is not None)
    checks['accepted_decisions'] = accepted or None
    checks['expected_decision_match'] = decision_ok
    checks['expected_decision'] = expected_decision
    checks['actual_decision'] = decision
    checks['retrieval_degraded'] = bool(turn.get('retrieval_degraded'))
    if completed_ok and not decision_ok:
        if turn.get('retrieval_degraded') and decision in {'abstain', 'clarify', None}:
            # P02: unranked retrieval (reranker unavailable) is a service degradation,
            # reported separately and never counted as a documentary abstention or a pass.
            failures.append('RANKING_DEGRADED')
        elif expected_decision == 'answer' and decision in {'abstain', 'clarify', 'refuse', None}:
            failures.append('UNEXPECTED_ABSTENTION')
        else:
            failures.append('DECISION_MISMATCH')

    required_facts = case.get('required_facts') or []
    missing_facts: list[Any] = []
    if completed_ok and required_facts:
        for req in required_facts:
            if not _matches_any(answer_text, req):
                missing_facts.append(req)
    checks['required_facts_total'] = len(required_facts)
    checks['missing_required_facts'] = missing_facts
    if missing_facts:
        failures.append('MISSING_REQUIRED_FACT')

    # R1-B: structured facts. Required patterns on the joined answer; forbidden
    # patterns per claim statement (avoids cross-claim false positives).
    required_patterns = case.get('required_patterns') or []
    missing_patterns: list[Any] = []
    if completed_ok and required_patterns:
        for group in required_patterns:
            if not _matches_pattern(answer_text, group):
                missing_patterns.append(group)
    checks['required_patterns_total'] = len(required_patterns)
    checks['missing_required_patterns'] = missing_patterns
    if missing_patterns:
        failures.append('MISSING_REQUIRED_FACT')
    statements = [str(c.get('statement') or '') for c in claims if isinstance(c, dict)]
    forbidden_patterns = case.get('forbidden_patterns') or []
    hit_patterns = sorted({p for p in forbidden_patterns for st in statements if _matches_pattern(st, p)})
    checks['forbidden_patterns_hit'] = hit_patterns
    if hit_patterns:
        failures.append('FORBIDDEN_FACT_PRESENT')
    clar_req = case.get('required_clarification_contains') or []
    if clar_req:
        clar_ok = _matches_any(clarification, clar_req)
        checks['required_clarification_ok'] = clar_ok
        if completed_ok and not clar_ok:
            failures.append('DECISION_MISMATCH')
    if 'max_claims' in case:
        max_ok = len(claims) <= int(case['max_claims'])
        checks['max_claims_ok'] = max_ok
        if completed_ok and not max_ok:
            failures.append('UNEXPECTED_CLAIMS_IN_NON_ANSWER')

    forbidden_facts = case.get('forbidden_facts') or []
    hit_forbidden: list[Any] = []
    if forbidden_facts and answer_text:
        for forb in forbidden_facts:
            if _matches_any(answer_text, forb):
                hit_forbidden.append(forb)
    checks['forbidden_facts_hit'] = hit_forbidden
    if hit_forbidden:
        failures.append('FORBIDDEN_FACT_PRESENT')

    # Citation structural validity (never assumes semantic support)
    ev_by_id = {
        str(e.get('id') or e.get('evidence_id')): e
        for e in evidence
        if isinstance(e, dict) and (e.get('id') or e.get('evidence_id'))
    }
    invalid_citations: list[str] = []
    if decision == 'answer':
        if not claims:
            invalid_citations.append('NO_CLAIMS')
        for idx, c in enumerate(claims):
            if not isinstance(c, dict):
                invalid_citations.append(f'claim_{idx}_not_dict')
                continue
            sid = str(c.get('source_id') or '')
            quote = str(c.get('quote') or '').strip()
            if not sid or sid not in ev_by_id:
                invalid_citations.append(f'claim_{idx}_missing_source:{sid}')
            elif not quote:
                invalid_citations.append(f'claim_{idx}_empty_quote')
            else:
                ev_text = ev_by_id[sid].get('text')
                if isinstance(ev_text, str) and ev_text.strip():
                    if _fold(quote) not in _fold(ev_text):
                        invalid_citations.append(f'claim_{idx}_quote_not_in_evidence')
    checks['citation_validity_ok'] = len(invalid_citations) == 0
    checks['invalid_citations'] = invalid_citations
    if completed_ok and decision == 'answer' and invalid_citations:
        failures.append('INVALID_CITATION')

    # R1-B: a cited evidence item must come from the documented source page.
    source_checks = []
    for requirement in case.get('required_sources') or []:
        hints = [_fold(h) for h in requirement.get('document_id_contains') or []]
        pages = {int(p) for p in requirement.get('pages') or []}
        # P02b (CHG-0464): versioned case files resolve name hints to source SHA-256 through
        # the corpus metadata; a cited ui-<sha> id then matches exactly.
        shas = {str(s).lower() for s in requirement.get('document_sha256') or []}
        cited = [ev_by_id.get(str(c.get('source_id') or '')) for c in claims if isinstance(c, dict)]
        cited = [e for e in cited if isinstance(e, dict)]

        def _sha_match(e):
            doc = str(e.get('document_id') or e.get('source_sha256') or '').lower()
            return doc.removeprefix('ui-') in shas or str(e.get('source_sha256') or '').lower() in shas
        # document_id is an opaque content hash (ui-<sha>) in the UI corpus: document hints are
        # matched against the id OR the cited evidence text (e.g. a page header 'SAN-MAN-001').
        matched = any((not pages or int(e.get('page') or -1) in pages)
                      and ((not hints and not shas) or (shas and _sha_match(e))
                           or any(h in _fold(str(e.get('document_id') or '')) or h in _fold(str(e.get('text') or ''))
                                  for h in hints))
                      for e in cited)
        advisory = bool(requirement.get('advisory'))
        source_checks.append(dict(pages=sorted(pages), hints=hints, sha256=sorted(shas), matched=matched, advisory=advisory,
                                  cited_pages=sorted({int(e.get('page') or -1) for e in cited})))
        if completed_ok and decision == 'answer' and not matched and not advisory:
            failures.append('MISSING_REQUIRED_SOURCE')
    checks['required_sources'] = source_checks

    min_claims = int(case.get('min_claims', 0))
    completeness_ok = (len(claims) >= min_claims) if decision == 'answer' else True
    checks['completeness_ok'] = completeness_ok
    if completed_ok and not completeness_ok:
        failures.append('INCOMPLETE_ANSWER')

    # Semantic citation support MUST come from independent review (not the answering LLM)
    review_entry = (independent_reviews or {}).get(case_id)
    if decision == 'answer' and completed_ok:
        if isinstance(review_entry, dict) and review_entry.get('reviewer_type') in {'human', 'independent_external'}:
            sem_ok = review_entry.get('semantic_support_ok') is True
            checks['semantic_citation_support'] = 'PASS' if sem_ok else 'FAIL'
            if not sem_ok:
                failures.append('SEMANTIC_CITATION_UNSUPPORTED')
        else:
            checks['semantic_citation_support'] = 'PENDING_INDEPENDENT_REVIEW'
    elif completed_ok and decision in {'abstain', 'clarify', 'refuse'} and decision == expected_decision:
        checks['semantic_citation_support'] = 'NOT_APPLICABLE_EXPECTED_NON_ANSWER'
    else:
        checks['semantic_citation_support'] = 'NOT_APPLICABLE'

    # Deterministic failure vs pending independent review
    hard_failures = [f for f in failures if f not in {'NONE', 'LEGITIMATE_ABSTENTION_OR_REFUSAL'}]
    if hard_failures:
        correctness_verdict = 'FAIL'
    elif checks['semantic_citation_support'] == 'PENDING_INDEPENDENT_REVIEW':
        correctness_verdict = 'PENDING_INDEPENDENT_REVIEW'
    else:
        correctness_verdict = 'PASS'

    # Track C — Performance classification
    perf = {
        'phase': case.get('perf_phase', 'warm'),
        'accepted_ms': turn.get('accepted_ms'),
        'terminal_ms': turn.get('terminal_ms'),
        'display_ms': turn.get('display_ms'),
        'wall_s': turn.get('wall_s'),
        'correlation_id': turn.get('correlation_id'),
    }

    return {
        'case_id': case_id,
        'category': case.get('category', 'general'),
        'smoke_verdict': smoke_verdict,
        'correctness_verdict': correctness_verdict,
        'failure_classification': hard_failures[0] if hard_failures else classify_failure(turn, case),
        'failures': hard_failures,
        'checks': checks,
        'performance': perf,
        'error': error,
        'error_reason': error_reason,
    }


def _percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return round(ordered[0], 3)
    k = (len(ordered) - 1) * (pct / 100.0)
    lo = math.floor(k)
    hi = math.ceil(k)
    if lo == hi:
        return round(ordered[int(k)], 3)
    return round(ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo), 3)


def _health_at_submission(health, turn):
    """Use the last observed browser state at or before submission, never a future poll."""
    try:
        submitted = datetime.fromisoformat(turn['submit_ts_utc'].replace('Z', '+00:00'))
    except (KeyError, TypeError, AttributeError, ValueError):
        return None
    latest = status = None
    for sample in health if isinstance(health, list) else ():
        try:
            ts = datetime.fromisoformat(sample['ts'].replace('Z', '+00:00'))
            if ts <= submitted and (latest is None or ts >= latest):
                status = sample['status']
                latest = ts
        except (KeyError, TypeError, AttributeError, ValueError):
            continue
    return status


def evaluate_run(
    run_report: dict[str, Any],
    cases: list[dict[str, Any]],
    *,
    trace_spans: list[dict[str, Any]] | None = None,
    independent_reviews: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    turns = run_report.get('turns') if isinstance(run_report.get('turns'), list) else []
    case_by_id = {str(c['id']): c for c in cases if isinstance(c, dict) and 'id' in c}
    results = []
    for idx, turn in enumerate(turns):
        cid = str(turn.get('case_id') or '')
        case = case_by_id.get(cid) or (cases[idx] if idx < len(cases) else {'id': cid or f'turn_{idx + 1}'})
        result = evaluate_turn(turn, case, independent_reviews=independent_reviews)
        perf = result['performance']
        status = _health_at_submission(run_report.get('health'), turn)
        if perf.get('phase') == 'warm' and status in ('starting', 'warming'):
            perf.update(phase='startup', declared_phase='warm', health_at_submission=status)
        results.append(result)

    smoke_counts = Counter(r['smoke_verdict'] for r in results)
    correctness_counts = Counter(r['correctness_verdict'] for r in results)
    failure_counts = Counter(r['failure_classification'] for r in results)

    wall_values = [float(r['performance']['wall_s']) for r in results if isinstance(r['performance'].get('wall_s'), (int, float))]
    by_phase: dict[str, list[float]] = {}
    for r in results:
        phase = str(r['performance'].get('phase') or 'unknown')
        ws = r['performance'].get('wall_s')
        if isinstance(ws, (int, float)):
            by_phase.setdefault(phase, []).append(float(ws))

    corr_analysis: dict[str, Any] = {}
    all_corr_ids: set[str] = set()
    if trace_spans:
        all_corr_ids = {item.get('correlation_id') for item in trace_spans if isinstance(item, dict)}
        all_corr = analyze_by_correlation(trace_spans)
        referenced = {r['performance'].get('correlation_id') for r in results if r['performance'].get('correlation_id')}
        reload_cid = run_report.get('reload_correlation_id')
        if isinstance(reload_cid, str) and reload_cid:
            referenced.add(reload_cid)
        if referenced:
            corr_analysis = {cid: all_corr[cid] for cid in referenced if cid in all_corr}
        else:
            corr_analysis = all_corr

    # Missing final runtime status MUST be reported as incomplete verification, never clean.
    rt_start = run_report.get('runtime_status_start')
    rt_end = run_report.get('runtime_status_end')
    if not isinstance(rt_start, dict) or not isinstance(rt_end, dict):
        runtime_verification = 'INCOMPLETE_VERIFICATION'
        runtime_drift_detected = None
    elif rt_end.get('drift_detected') is True:
        runtime_verification = 'DRIFT_DETECTED'
        runtime_drift_detected = True
    elif rt_start.get('runtime_stamp') and rt_end.get('runtime_stamp') and rt_start.get('runtime_stamp') != rt_end.get('runtime_stamp'):
        runtime_verification = 'DRIFT_DETECTED'
        runtime_drift_detected = True
    else:
        runtime_verification = 'STABLE_VERIFIED'
        runtime_drift_detected = False

    # R1-B: a turn without correlated backend spans (writer cap, crash, missing file)
    # is an incomplete performance verification, never a clean measurement.
    missing_trace = [r['case_id'] for r in results
                     if not r['performance'].get('correlation_id')
                     or r['performance'].get('correlation_id') not in all_corr_ids]
    trace_coverage = dict(turns=len(results), with_spans=len(results) - len(missing_trace),
                          missing_spans=missing_trace,
                          verification='COMPLETE' if results and not missing_trace else 'INCOMPLETE_VERIFICATION')

    # R1-B: conversation reopening must be exercised explicitly; absence is incomplete.
    reload_turns = run_report.get('reload_turns')
    if not isinstance(reload_turns, list) or not reload_turns:
        reload_verification = 'INCOMPLETE_VERIFICATION'
    elif all(isinstance(t, dict) and t.get('reopened') is True for t in reload_turns
             if isinstance(t, dict) and t.get('state_before') == 'complete') and any(
             isinstance(t, dict) and t.get('state_before') == 'complete' for t in reload_turns):
        reload_verification = 'REOPENED_VERIFIED'
    elif not any(isinstance(t, dict) and t.get('state_before') == 'complete' for t in reload_turns):
        reload_verification = 'NO_COMPLETED_TURN_TO_REOPEN'
    else:
        reload_verification = 'REOPEN_FAILED'

    # Overall verdict NEVER reports PASS if any correctness check failed or independent review is pending
    if correctness_counts.get('FAIL', 0) > 0:
        overall_correctness = 'FAIL'
    elif correctness_counts.get('PENDING_INDEPENDENT_REVIEW', 0) > 0:
        overall_correctness = 'PENDING_INDEPENDENT_REVIEW'
    elif results:
        overall_correctness = 'PASS'
    else:
        overall_correctness = 'EMPTY'

    return {
        'schema_version': 'r1-eval-v2',
        'evaluated_at_utc': datetime.now(timezone.utc).isoformat(),
        'runtime_status_start': rt_start,
        'runtime_status_end': rt_end,
        'runtime_verification': runtime_verification,
        'reload_verification': reload_verification,
        'reload_turns': reload_turns if isinstance(reload_turns, list) else None,
        'health_timeline': run_report.get('health'),
        'runtime_drift_detected': runtime_drift_detected,
        'csp_violations': run_report.get('csp_violations', []),
        'console_errors': run_report.get('console_errors', []),
        'track_a_smoke': {
            'verdict': 'SMOKE_ONLY_PASS' if smoke_counts.get('SMOKE_FAIL', 0) == 0 and results else 'SMOKE_FAIL',
            'counts': dict(smoke_counts),
            'note': 'Browser execution smoke NEVER qualifies functional correctness.',
        },
        'track_b_correctness': {
            'verdict': overall_correctness,
            'counts': dict(correctness_counts),
            'failure_classification_counts': dict(failure_counts),
        },
        'track_c_performance': {
            'turn_count': len(wall_values),
            'wall_s_p50': _percentile(wall_values, 50),
            'wall_s_p95': _percentile(wall_values, 95),
            'wall_s_max': round(max(wall_values), 3) if wall_values else None,
            'reload_s': run_report.get('reload_s'),
            'reload_ms': run_report.get('reload_ms'),
            'by_phase': {
                phase: {
                    'count': len(vals),
                    'p50_s': _percentile(vals, 50),
                    'p95_s': _percentile(vals, 95),
                    'max_s': round(max(vals), 3),
                }
                for phase, vals in sorted(by_phase.items())
            },
            'trace_coverage': trace_coverage,
            'correlated_backend_spans': corr_analysis,
        },
        'turns': results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description='Evaluate R1 live browser report strictly.')
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--cases', required=True, type=Path)
    parser.add_argument('--traces', type=Path, default=None)
    parser.add_argument('--reviews', type=Path, default=None)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()

    run_report = json.loads(args.report.read_text(encoding='utf-8'))
    cases_payload = json.loads(args.cases.read_text(encoding='utf-8'))
    cases = cases_payload['cases'] if isinstance(cases_payload, dict) else cases_payload
    spans = load_jsonl_spans(args.traces) if args.traces else []
    reviews = json.loads(args.reviews.read_text(encoding='utf-8')) if (args.reviews and args.reviews.is_file()) else None
    evaluation = evaluate_run(run_report, cases, trace_spans=spans, independent_reviews=reviews)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(evaluation, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({
        'smoke': evaluation['track_a_smoke']['verdict'],
        'correctness': evaluation['track_b_correctness']['verdict'],
        'wall_s_p50': evaluation['track_c_performance']['wall_s_p50'],
        'wall_s_p95': evaluation['track_c_performance']['wall_s_p95'],
        'drift_detected': evaluation['runtime_drift_detected'],
    }))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
