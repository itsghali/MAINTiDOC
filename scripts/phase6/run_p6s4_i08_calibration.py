"""Isolated warm CPU batch comparison on frozen, already-reviewed retrieval inputs.

No indexing, no database writes, no Qwen generation. This calibrates scheduling,
not relevance or final answer quality. Run exclusively on the reviewed workstation.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts/phase1')]
from maintidoc.assistant.rerank_calibration import BATCHES, choose


def inputs(evidence):
    from s4_recovery_evidence import verified_mapping, RANKINGS
    corpus, questions = verified_mapping(evidence)
    raw = (evidence / RANKINGS / 'rankings.jsonl').read_bytes()
    eligible = [r for r in map(json.loads, raw.splitlines()) if r['method'] == 'R2_rrf'
                and questions[r['id']]['question_type'] == 'general']
    # Deterministic selection, independent of expected answers and old scores.
    eligible.sort(key=lambda r: sha256(r['id'].encode()).hexdigest())
    cases = []
    used = set()
    for depth in (3, 6, 12):
        for r in eligible:
            if r['id'] in used or len(r['ids']) < depth:
                continue
            texts = list(dict.fromkeys(corpus[cid]['text'] for cid in r['ids'][:depth]))
            if len(texts) != depth or any(not isinstance(t, str) or not t.strip() for t in texts):
                continue
            used.add(r['id'])
            cases.append(dict(id=f'pool-{depth}', question=questions[r['id']]['question'], texts=texts,
                              source_case=r['id']))
            break
        else:
            raise ValueError('FROZEN_POOL_UNAVAILABLE')
    return cases, sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    if out.exists():
        raise FileExistsError('CALIBRATION_OUTPUT_EXISTS')
    out.parent.mkdir(parents=True, exist_ok=True)
    os.environ.update(MAINTIDOC_NETWORK_PROFILE='local-v1', MAINTIDOC_OBSERVABILITY_MODE='off',
                      LANGSMITH_TRACING='false', LANGCHAIN_TRACING_V2='false')
    from maintidoc.config import get_cpu_settings, get_runtime_settings
    from maintidoc.observability import describe_failure
    from run_s4_asset_recovery import worker_profile
    from run_s2_reranker_pilot import MODEL_PATH, MODEL_SHA256, MODEL_REVISION, verify_weights
    from s4_resource_samples import memory, GIB
    from s4_storage import snapshot
    import assistant_service as app
    report = dict(status='FAILED', rows=[], selected_batch=None)
    client = None
    start = perf_counter()
    evidence = ROOT / 'data/phase6/s4'

    def guard():
        available = memory()
        if available['physical_available_bytes'] < 2 * GIB or available['commit_available_bytes'] < 4 * GIB:
            raise RuntimeError('CALIBRATION_RESOURCE_FLOOR')
        if perf_counter() - start > 900:
            raise RuntimeError('CALIBRATION_DEADLINE')

    try:
        guard()
        settings = get_runtime_settings()
        if snapshot(settings.model_root)['status'] != 'READY':
            raise RuntimeError('STORAGE_NOT_READY')
        opening = json.loads((evidence / 'opening-approval.json').read_bytes())
        closure = (evidence.parent / 's3/closure-approval.json').read_bytes()
        decision = json.loads(closure)['model_decision']
        if (opening['opened_sprint'] != 'P6-S4' or opening['progression_explicitly_authorized'] is not True
                or sha256(closure).hexdigest() != opening['previous_sprint_closure_sha256']
                or (decision['selected_variant'], decision['revision'], decision['weights_sha256'])
                   != ('original', MODEL_REVISION, MODEL_SHA256)):
            raise ValueError('APPROVED_MODEL_MISMATCH')
        path = settings.validate_model_path(app.PATHS['reranker']).resolve(strict=True)
        if path != MODEL_PATH.resolve(strict=True):
            raise ValueError('RERANKER_PATH_MISMATCH')
        verify_weights()
        cases, rank_hash = inputs(evidence)
        profile = worker_profile()
        cpu = get_cpu_settings()
        report.update(cpu_threads=cpu.threads, interop_threads=cpu.interop_threads,
                      model_sha256=MODEL_SHA256, runtime_versions=dict(profile[2]),
                      archived_ranking_sha256=rank_hash,
                      cases=[dict(id=c['id'], source_case=c['source_case'], pairs=len(c['texts']),
                                  input_sha256=sha256(json.dumps([c['question'], c['texts']], ensure_ascii=False).encode()).hexdigest())
                             for c in cases])
        guard()
        client = app.WorkerClient(profile)
        stamp = 'p6-s4-i08-' + MODEL_SHA256

        def call(case, batch):
            guard()
            payload = dict(phase='rerank', paths={'reranker': str(path)}, versions=dict(profile[2]),
                           model_stamp=stamp, question=case['question'], texts=case['texts'], rerank_batch_size=batch)
            result = client.call(payload, wait_check=guard)
            if 'error' in result:
                report['worker_failure'] = result.get('diagnostic')
                raise RuntimeError('RERANKER_CALIBRATION_FAILED')
            return result

        # Warm the identical worker once; no cold time included in comparisons.
        first = call(cases[0], 4)
        if 'reranker' not in first['execution'].get('cache_misses', []):
            raise ValueError('UNEXPECTED_COLD_STATE')
        report['warmup'] = first['execution']
        # Rotate order to limit cache/thermal bias. Exactly 18 measured calls.
        for repeat in range(2):
            for index, case in enumerate(cases):
                order = BATCHES[(repeat + index) % 3:] + BATCHES[:(repeat + index) % 3]
                if repeat:
                    order = tuple(reversed(order))
                for batch in order:
                    result = call(case, batch)
                    execution = result['execution']
                    if (execution.get('cache_misses') or 'reranker' not in execution.get('cache_hits', [])
                            or execution.get('rerank_batch_size') != batch
                            or len(result['scores']) != len(case['texts'])):
                        raise ValueError('INVALID_WARM_MEASUREMENT')
                    row = dict(case=case['id'], repeat=repeat, batch=batch,
                               seconds=execution['inference_api_seconds'], scores=result['scores'])
                    report['rows'].append(row)
                    print(f"{case['id']} repeat={repeat + 1} batch={batch}: {row['seconds']:.3f}s", flush=True)
        selected, summary = choose(report['rows'], expected_cases=[c['id'] for c in cases])
        report.update(selected_batch=selected, summary=summary, status='COMPLETE')
    except Exception as error:
        report['failure'] = describe_failure(error)
        # Do not print paths, private content or unsanitized backend errors.
    finally:
        if client is not None:
            try:
                client.close()
                if client.process.poll() is None:
                    raise RuntimeError('CPU_CLEANUP_FAILED')
            except Exception as error:
                report.update(status='FAILED', selected_batch=None, cleanup_failure=describe_failure(error))
        report['wall_seconds'] = perf_counter() - start
        out.write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(out, flush=True)
    if report['status'] != 'COMPLETE':
        return 1
    print(f"SELECTED_BATCH={report['selected_batch']}", flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
