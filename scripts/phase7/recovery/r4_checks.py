"""Generate bounded R4 scenarios and check evidence, without modifying model files."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import re
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / 'data/phase7/s2/recovery'
SCENARIOS = ('baseline', 'performance', 'recovery', 'photo', 'low-memory', 'expiry')


def write(path, obj):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(obj, stream, indent=2, ensure_ascii=False)


def plan():
    source = json.loads((DATA / 'manifests/r1b-live-cases-v1.json').read_bytes())
    control = ROOT / 'data/phase6/s4/qualification-50-v1/upload-control-v1.json'
    if sha256(control.read_bytes()).hexdigest() != '4c9038e0e098cab5ea7df1809d4d06d865bf41a9b658902c50adc79de71ff1f4':
        raise ValueError('PHOTO_MANIFEST_CHANGED')
    photo = json.loads(control.read_bytes())
    if sha256((ROOT / photo['photo_path']).read_bytes()).hexdigest() != photo['photo_sha256']:
        raise ValueError('PHOTO_FIXTURE_CHANGED')
    reference = next(c for c in source['cases'] if c['id'] == 'warm-1-voltage')

    def text(name, **options):
        return dict(reference, id=name, conversation_group=name, **options)

    def timing():
        return [text('settle'), text('warm'), text('idle', pause_before_s=300),
                text('immediate-repeat')]

    return {
        'baseline': timing(), 'performance': timing(),
        'recovery': [text('before-death'), text('after-death', fail_idle_worker=True,
                     expected_readiness='degraded'), text('reuse-after-death')],
        'photo': [text('before-photo'), dict(id='photo', conversation_group='photo',
                 question=photo['case']['question'], expected_decision=photo['case']['decision'],
                 photo_control=True, category='uploaded_image_control', perf_phase='photo'),
                 text('after-photo', expected_readiness='recoverable')],
        'low-memory': [text('controlled-refusal', expected_readiness='unavailable')],
        'expiry': [text('before-expiry'), text('after-expiry', pause_before_s=1810,
                   expected_readiness='degraded'), text('reuse-after-expiry')],
    }


def prepare(folder):
    cases = plan()
    folder.mkdir(exist_ok=False)
    for scenario, items in cases.items():
        write(folder / (scenario + '.json'), dict(schema_version='r1-cases-v3',
            manifest_id='r4-' + scenario, cases=items))
    # Above the entire measured 47.71 GiB commit limit. This is accounting only.
    write(folder / 'refusal-costs.json', {'components_mib': {'torch_runtime': [65536, 64, 0]}})


def verify(folder, scenario):
    try:
        result = _collect(folder, scenario)
        write(folder / 'r4-verification.json', result)
        print(scenario, 'technical checks:', result['failures'] or 'PASS', flush=True)
        return result
    except FileExistsError:
        raise
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration, IndexError) as exc:
        summary = dict(scenario=scenario, technical_pass=False,
                       failures=['INCOMPLETE_EVIDENCE', type(exc).__name__])
        write(folder / 'r4-verification.json', summary)
        print(scenario, 'technical checks:', summary['failures'], flush=True)
        return summary


def _collect(folder, scenario, *, original_traces=False):
    def read(name):
        return json.loads((folder / name).read_bytes())

    browser = read('browser-capture.json')
    stop = read('graceful-stop.json')
    cases = plan()[scenario]
    failures = []

    def require(condition, label):
        if not condition:
            failures.append(label)

    require(int((folder / 'playwright-exit-code.txt').read_text()) == 0, 'BROWSER')
    require(stop.get('workers_exited') and stop.get('qwen_unload_acknowledged'), 'SHUTDOWN')
    require(bool(browser.get('finished_utc')), 'INCOMPLETE')
    expected_pauses = [dict(case_id=c['id'], seconds=c['pause_before_s'])
                       for c in cases if c.get('pause_before_s')]
    require(browser.get('pauses', []) == expected_pauses, 'IDLE_PLAN')
    exit_record = folder / 'process-exit.json'
    if exit_record.exists():
        state = read('process-exit.json')
        require(state.get('server_exited') is True and state.get('server_exit_code') == 0
                and state.get('stop_receipt') is True, 'SERVER_EXIT')
        require(state.get('sampler_exited') is True and state.get('sampler_exit_code') == 0,
                'SAMPLER_EXIT')
    else:
        failures.append('EXIT_UNRECORDED')
    turns = browser['turns']
    require([t['case_id'] for t in turns] == [c['id'] for c in cases], 'CASE_ORDER')
    status = browser.get('runtime_status_end') or {}
    require(status.get('status') == 'stable' and status.get('drift_detected') is False, 'RUNTIME_DRIFT')
    require(status.get('runtime_stamp') and status['runtime_stamp'] ==
            browser.get('runtime_status_start', {}).get('runtime_stamp'), 'RUNTIME_CHANGED')
    require(status.get('readiness', {}).get('prewarm_attempts') == 1, 'PREWARM_RETRY')
    probes = browser.get('r4_readiness', [])
    expected_states = [('startup', 'full_prewarm', {'unavailable' if scenario == 'low-memory' else 'ready'})]
    for case in cases:
        before = case.get('expected_readiness', 'ready')
        expected_states.append((case['id'], 'before_submit',
                                {'ready', 'degraded'} if before == 'recoverable' else {before}))
        after = {'unavailable' if scenario == 'low-memory' else 'ready'}
        if case.get('photo_control'):
            after.add('degraded')
        expected_states.append((case['id'], 'after_terminal', after))
    require(len(probes) == len(expected_states), 'MISSING_READINESS')
    for probe, (case_id, stage, valid) in zip(probes, expected_states):
        observed = probe['readiness']
        require(probe['case_id'] == case_id and probe['stage'] == stage
                and observed['status'] in valid, 'READINESS_TRANSITION')
        if observed['status'] == 'ready':
            require(observed.get('qwen_resident') is True and
                    {'bge', 'reranker', 'torch_runtime'} <= set(observed.get('resident') or ()),
                    'FALSE_READY')
        elif valid == {'degraded'} or valid == {'unavailable'}:
            require('bge' not in (observed.get('resident') or ()), 'STALE_WORKER')
    logs = (folder / 'server.stderr.log').read_text(encoding='utf-8', errors='replace')
    events = [json.loads(line.split('MAINTIDOC_RESIDENCY ', 1)[1])
              for line in logs.splitlines() if 'MAINTIDOC_RESIDENCY ' in line]
    prewarms = [v for v in events if v['event'] == 'startup_prewarm']
    require(len(prewarms) == 1 and prewarms[0].get('private') is True
            and prewarms[0].get('cpu_idle_seconds') == 1800
            and prewarms[0].get('keep_alive_minutes') == 30, 'PREWARM_POLICY')
    cpu = [v for v in events if v.get('worker') == 'cpu']
    counts = Counter(v['event'] for v in cpu)
    expected = 0 if scenario == 'low-memory' else 2 if scenario in ('expiry', 'recovery') else 1
    require(counts['worker_created'] == expected, 'CPU_CREATIONS')
    require(counts['idle_eviction'] == int(scenario == 'expiry'), 'IDLE_EVICTION')
    require(counts['process_death'] == int(scenario == 'recovery'), 'WORKER_DEATH')
    require(counts['configuration_invalidated'] == counts['model_cache_invalidated'] == 0, 'INVALIDATION')
    loaded = Counter(name for v in cpu if v['event'] == 'model_loaded' for name in v['assets'])
    require(loaded['bge'] == loaded['reranker'] == expected, 'MODEL_LOADS')
    if scenario != 'low-memory':
        require(stop.get('owned_workers_checked', 0) >= 1, 'MISSING_OWNED_WORKER')
        require(all(t['state'] == 'complete' and not t['error'] for t in turns), 'TURN_FAILURE')
        require(len(browser.get('reload_turns', [])) == len(cases) and
                all(r.get('reopened') for r in browser.get('reload_turns', [])), 'REOPEN')
    else:
        require(len(turns) == 1 and turns[0]['error'] == 'RESOURCE_LIMIT', 'EXPECTED_REFUSAL')
    if scenario == 'photo':
        require([t.get('photo_attached') for t in turns] == [False, True, False], 'PHOTO_BINDING')
    replies = []
    trace = (folder / 'traces' / f"traces-{int(stop['server_pid'])}.jsonl"
             if original_traces else folder / 'combined-traces.jsonl')
    for line in trace.open(encoding='utf-8-sig'):
        item = json.loads(line)
        if item['name'] == 'runtime.worker_reply':
            replies.append(item['metadata'])
    startup = [r for r in replies if 'cpu_threads' in r]
    require(len(startup) == expected and all(
        (r['cpu_threads'], r['cpu_interop_threads'], r['rerank_batch_size']) == (4, 1, 4)
        for r in startup), 'CPU_PROFILE')
    require(all(r.get('cpu_performance_requested') == int(scenario == 'performance')
                for r in startup), 'SCHEDULING_POLICY')
    if scenario == 'performance':
        require(bool(startup) and startup[0].get('cpu_selected_cores', 0) >= 4, 'PERFORMANCE_SETS_NOT_APPLIED')
    timings = []
    if scenario in ('baseline', 'performance'):
        ranking = []
        with (folder / 'quality-r1b.jsonl').open(encoding='utf-8') as stream:
            for line in stream:
                row = json.loads(line)
                if row.get('stage') == 'retrieval_ranks':
                    ranking.append(row)
        require(len(ranking) == len(cases), 'MISSING_RANK_TRACES')
        for case, row, turn in zip(cases, ranking, turns):
            hits = next(z['hits'] for z in row['stages'] if z['stage'] == 'rerank.input')
            require(hits and not row['dropped_stages'], 'INCOMPLETE_RANKS')
            identity = [row['question_sha256'], [(z['passage_ref'], z['sha256']) for z in hits]]
            measured = row['ranking']['rerank']
            require(measured['model_loading_seconds'] == 0, 'WARM_RELOAD')
            require(all(isinstance(measured.get(k), (int, float)) for k in
                        ('inference_api_seconds', 'inference_cpu_seconds')), 'MISSING_INFERENCE_TIMING')
            timings.append(dict(case=case['id'], wall_s=turn['wall_s'],
                input_digest=sha256(json.dumps(identity).encode()).hexdigest(),
                **{k: measured.get(k) for k in ('inference_api_seconds','inference_cpu_seconds',
                    'inference_read_bytes','inference_page_faults','worker_working_set_bytes')}))
        require(len({t['input_digest'] for t in timings}) == 1, 'UNEQUAL_INPUTS')
    samples = [json.loads(l) for l in (folder / 'memory-timeline.jsonl').read_text().splitlines()]
    require(any('commit_available_mib' in r for r in samples), 'MISSING_MEMORY_SAMPLES')
    require(len(samples) >= 2 and samples[-1].get('final') is True
            and 'commit_available_mib' in samples[-1]
            and not any('sample_error' in row for row in samples), 'INCOMPLETE_MEMORY_TIMELINE')
    summary = dict(scenario=scenario, technical_pass=not failures, failures=failures,
                   memory_samples=len(samples),
                   cpu_events=dict(counts), loads=dict(loaded), shutdown=stop,
                   turns=len(turns), timings=timings, startup=startup,
                   min_commit_available_mib=min((r['commit_available_mib'] for r in samples
                                                 if 'commit_available_mib' in r), default=None))
    return summary


def import_timing_baseline(plan_folder, tag):
    # Read original evidence only. Never synthesize an exit code or fill memory gaps.
    if not re.fullmatch(r'r4-check-[0-9]{8}T[0-9]{6}Z', tag):
        raise ValueError('INVALID_BASELINE_TAG')
    source = DATA / (tag + '-baseline')
    if not (source / 'stop.request').is_file() or not (source / 'sampler.stop').is_file():
        raise ValueError('BASELINE_NOT_STOPPED')
    if json.loads((DATA / tag / 'baseline.json').read_bytes())['cases'] != plan()['baseline']:
        raise ValueError('BASELINE_INPUTS_CHANGED')
    base = _collect(source, 'baseline', original_traces=True)
    if set(base['failures']) - {'EXIT_UNRECORDED', 'INCOMPLETE_MEMORY_TIMELINE'}:
        raise ValueError('INVALID_BASELINE_EVIDENCE')
    base.update(source=source.name, timing_only=True)
    names = ['browser-capture.json', 'server.stderr.log', 'graceful-stop.json',
             'quality-r1b.jsonl', 'memory-timeline.jsonl', 'playwright-exit-code.txt',
             f"traces/traces-{int(base['shutdown']['server_pid'])}.jsonl"]
    base['source_sha256'] = {n: sha256((source / n).read_bytes()).hexdigest() for n in names}
    write(plan_folder / 'baseline-timing.json', base)
    print('Using previous baseline for timing only:', source.name, base['failures'])


def compare(base, trial):
    before, after = base['timings'], trial['timings']
    timing_only = (base.get('timing_only') is True and base.get('scenario') == 'baseline'
                   and set(base['failures']) <= {'EXIT_UNRECORDED', 'INCOMPLETE_MEMORY_TIMELINE'})
    if ((not base['technical_pass'] and not timing_only) or not trial['technical_pass'] or
            len(before) != 4 or len(after) != 4 or
            len({row['input_digest'] for row in before + after}) != 1):
        raise ValueError('MATCHED_COMPARISON_UNAVAILABLE')
    return {name: dict(idle_rerank_s=rows[2]['inference_api_seconds'],
                       idle_wall_s=rows[2]['wall_s'],
                       warm_rerank_median_s=median(rows[i]['inference_api_seconds'] for i in (1, 3)))
            for name, rows in [('default', before), ('performance', after)]}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('operation', choices=['plan', 'verify', 'compare'])
    parser.add_argument('folder', type=Path)
    parser.add_argument('--scenario', choices=SCENARIOS)
    parser.add_argument('--timing-baseline')
    args = parser.parse_args()
    if args.operation == 'plan':
        prepare(args.folder)
        if args.timing_baseline:
            import_timing_baseline(args.folder, args.timing_baseline)
    elif args.operation == 'verify':
        result = verify(args.folder, args.scenario)
        raise SystemExit(0 if result['technical_pass'] else 1)
    else:
        previous = args.folder / 'baseline-timing.json'
        base_path = previous if previous.exists() else DATA / (args.folder.name + '-baseline') / 'r4-verification.json'
        trial_path = DATA / (args.folder.name + '-performance') / 'r4-verification.json'
        base = json.loads(base_path.read_bytes())
        result = compare(base, json.loads(trial_path.read_bytes()))
        if previous.exists():
            result.update(timing_only=True, baseline=base['source'], limitations=base['failures'])
        write(args.folder / 'idle-comparison.json', result)
        print(json.dumps(result, indent=2))
