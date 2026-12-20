"""Summarize one R1-B live run directory into summary.json (+ printed table).

Reads evaluation.json, browser-capture.json, memory-timeline.jsonl and
server.stderr.log. Never prints credentials or document text beyond the
already-captured claim statements' verdicts.
"""
import json
import sys
from pathlib import Path

KEY_SPANS = ('job.readiness_wait', 'job.queue_wait', 'runtime.database_lock', 'runtime.cpu_worker',
             'runtime.worker_reply', 'retrieval.encode', 'retrieval.rerank', 'ollama.admission',
             'ollama.prepare', 'ollama.generate', 'answer.verify', 'request.documentary',
             'runtime.memory_admission', 'auth.authorization')


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig')) if Path(path).is_file() else None


def main(run):
    run = Path(run)
    evaluation = load_json(run / 'evaluation.json') or {}
    capture = load_json(run / 'browser-capture.json') or {}
    spans_by_cid = (evaluation.get('track_c_performance') or {}).get('correlated_backend_spans') or {}
    turns = []
    for result, raw in zip(evaluation.get('turns', []), capture.get('turns', [])):
        cid = raw.get('correlation_id')
        spans = (spans_by_cid.get(cid) or {}).get('spans') or {}
        key = {name: dict(count=spans[name]['count'], inclusive_merged_ms=spans[name]['inclusive_merged_ms'],
                          exclusive_merged_ms=spans[name].get('exclusive_merged_ms'),
                          errors=spans[name]['error_count'], counters=spans[name].get('counters'),
                          max_measurements=spans[name].get('max_measurements'))
               for name in KEY_SPANS if name in spans}
        turns.append(dict(case_id=result['case_id'], wall_s=raw.get('wall_s'), state=raw.get('state'),
                          error=raw.get('error'), decision=raw.get('decision'), claims=len(raw.get('claims') or []),
                          correctness=result['correctness_verdict'], failures=result['failures'],
                          spans=key))
    timeline = []
    if (run / 'memory-timeline.jsonl').is_file():
        for line in (run / 'memory-timeline.jsonl').read_text(encoding='utf-8-sig').splitlines():
            try:
                timeline.append(json.loads(line))
            except ValueError:
                pass
    commit = [t['commit_available_mib'] for t in timeline if 'commit_available_mib' in t]
    roles = {}
    for t in timeline:
        per_role = {}
        for p in t.get('processes') or []:
            per_role[p['role']] = per_role.get(p['role'], 0) + p['private_mib']
        for role, value in per_role.items():
            roles[role] = max(roles.get(role, 0), round(value, 1))
    stderr = (run / 'server.stderr.log').read_text(encoding='utf-8', errors='replace') if (run / 'server.stderr.log').is_file() else ''
    prewarm = [json.loads(l.split(' ', 1)[1]) for l in stderr.splitlines()
               if l.startswith(('MAINTIDOC_PREWARM_MEMORY ', 'MAINTIDOC_PREWARM_PLAN '))]
    failures_logged = [l for l in stderr.splitlines() if l.startswith('MAINTIDOC_WORKER_FAILURE')]
    summary = dict(
        run=run.name,
        smoke=(evaluation.get('track_a_smoke') or {}).get('verdict'),
        correctness=(evaluation.get('track_b_correctness') or {}).get('verdict'),
        correctness_counts=(evaluation.get('track_b_correctness') or {}).get('counts'),
        failure_counts=(evaluation.get('track_b_correctness') or {}).get('failure_classification_counts'),
        runtime_verification=evaluation.get('runtime_verification'),
        reload_verification=evaluation.get('reload_verification'),
        reload_s=(evaluation.get('track_c_performance') or {}).get('reload_s'),
        wall_p50=(evaluation.get('track_c_performance') or {}).get('wall_s_p50'),
        wall_p95=(evaluation.get('track_c_performance') or {}).get('wall_s_p95'),
        by_phase=(evaluation.get('track_c_performance') or {}).get('by_phase'),
        health=capture.get('health'),
        min_commit_available_mib=min(commit) if commit else None,
        max_commit_available_mib=max(commit) if commit else None,
        peak_private_mib_by_role=roles,
        prewarm=prewarm,
        worker_failures_logged=failures_logged,
        consistency_failed=sum(1 for t in turns if t['error'] == 'CONSISTENCY_FAILED'),
        encoding_failed=sum(1 for t in turns if t['error'] == 'ENCODING_FAILED'),
        resource_limit=sum(1 for t in turns if t['error'] == 'RESOURCE_LIMIT'),
        turns=turns,
    )
    (run / 'summary.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({k: v for k, v in summary.items() if k not in ('turns', 'prewarm', 'health')}, indent=1))
    for t in turns:
        db = (t['spans'].get('runtime.database_lock') or {}).get('inclusive_merged_ms')
        rw = (t['spans'].get('job.readiness_wait') or {}).get('inclusive_merged_ms')
        print(f"{t['case_id']:28s} {t['wall_s']!s:>8} {t['state']:9s} {str(t['error']):16s} "
              f"{str(t['decision']):8s} claims={t['claims']} {t['correctness']:28s} db_lock_ms={db} readiness_ms={rw} {t['failures']}")


if __name__ == '__main__':
    main(sys.argv[1])
