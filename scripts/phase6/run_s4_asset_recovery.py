"""Run ordered P6-S4 model coexistence and gated application diagnostics."""

import argparse
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from time import perf_counter

from maintidoc.assistant import worker
from maintidoc.ingestion.model import IngestionError
from maintidoc.observability import capture_request_diagnostics


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / 'data/phase6/s4'
STAGES = ('reranker_alone_cpu', 'bge_alone_cpu', 'bge_and_reranker_cpu', 'qwen_preload_gpu',
          'bge_with_qwen', 'reranker_with_bge_and_qwen', 'three_model_inference')
CONTEXT = 4096
VOLTAGE_RANGE = re.compile(r'\b18\s*(?:V\s*)?(?:à|et|to|[-–—])\s*32\s*V', re.IGNORECASE)


class StopProbe(Exception):
    def __init__(self, category):
        self.category = category


def failure(error, operation='worker_setup'):
    if isinstance(error, StopProbe):
        return {'category': error.category}
    if isinstance(error, IngestionError):
        return {'exception_class': 'IngestionError', 'code': error.code}
    return worker.exception_diagnostic(operation, error, 'MODEL_UNAVAILABLE')


def assets(report, app, *, coexistence_only=False):
    from maintidoc.config import get_runtime_settings
    from run_s2_reranker_pilot import MODEL_PATH, MODEL_REVISION, MODEL_SHA256
    from s4_asset_inventory import AssetMismatch, complete_inventory, record_files

    opening = json.loads((EVIDENCE / 'opening-approval.json').read_bytes())
    closure = (EVIDENCE.parent / 's3/closure-approval.json').read_bytes()
    if (opening['opened_sprint'] != 'P6-S4' or opening['progression_explicitly_authorized'] is not True
            or sha256(closure).hexdigest() != opening['previous_sprint_closure_sha256']):
        raise StopProbe('invalid_sprint_opening_evidence')
    decision = json.loads(closure)['model_decision']
    if (decision['selected_variant'], decision['model_id'], decision['revision'], decision['weights_sha256']) != (
        'original', 'BAAI/bge-reranker-v2-m3', MODEL_REVISION, MODEL_SHA256,
    ):
        raise StopProbe('approved_reranker_identity_mismatch')
    config = get_runtime_settings()
    # Record configured paths even when the deployment denies the first stat.
    report['assets'] = {
        'reranker': dict(model_id=decision['model_id'], revision=MODEL_REVISION,
                         configured_path=app.PATHS['reranker'], expected_weights_sha256=MODEL_SHA256,
                         device='cpu', dtype='float32', loader='sentence_transformers.CrossEncoder'),
        'bge': dict(model_id='BAAI/bge-m3', configured_path=app.PATHS['bge'],
                    device='cpu', dtype='float32', loader='sentence_transformers.SentenceTransformer'),
        'qwen': dict(model_id=app.MODEL, device='cuda', loader='Ollama'),
    }
    started = perf_counter()
    report['preflight']['asset'] = 'reranker'
    path = config.validate_model_path(app.PATHS['reranker']).resolve(strict=True)
    if path != MODEL_PATH.resolve(strict=True):
        raise StopProbe('production_reranker_path_mismatch')
    files = {'config.json': None, 'tokenizer_config.json': None}
    for candidate in ('tokenizer.json', 'sentencepiece.bpe.model'):
        try:
            (path / candidate).stat()
        except FileNotFoundError:
            continue
        files[candidate] = None
    if len(files) == 2:
        raise FileNotFoundError('reranker_tokenizer')
    files['model.safetensors'] = MODEL_SHA256
    record_files(report['assets']['reranker'], path, files, config)
    for name in ('config.json', 'tokenizer_config.json'):
        if not isinstance(json.loads((path / name).read_bytes()), dict):
            raise AssetMismatch('invalid_reranker_configuration')
    complete_inventory(report, app, EVIDENCE, coexistence_only=coexistence_only)
    report['preflight'].update(asset=None, asset_verification_seconds=perf_counter() - started)
    return {kind: report['assets'][kind]['resolved_path'] for kind in ('reranker', 'bge')}


def worker_profile():
    from types import SimpleNamespace
    from maintidoc.assistant.runtime_selector import select_runtime
    from maintidoc.config import subprocess_configuration_stamp
    from maintidoc.indexing.model import IndexConfig

    config = json.loads((ROOT / 'data/phase1/s1/environment.json').read_bytes())
    python, pythonpath = select_runtime(SimpleNamespace(**config))
    Path(python).stat()
    return (python, pythonpath, IndexConfig().runtime_versions, True, 'cpu_fp32',
            subprocess_configuration_stamp())


class Experiments:
    def __init__(self, app, report, paths, profile, sampler):
        self.app = app
        self.report = report
        self.paths = paths
        self.profile = profile
        self.sampler = sampler
        self.client = None
        self.current = None
        self.guard = None
        self.resource_abort = False
        self.storage_abort = False

    def pid(self):
        return self.client.process.pid if self.client is not None else None

    @contextmanager
    def cpu(self):
        try:
            yield
        finally:
            if self.client is not None:
                client = self.client
                self.client = None
                cleanup = {'pid': client.process.pid, 'status': 'FAILED'}
                self.report.setdefault('cpu_cleanup', []).append(cleanup)
                client.close()
                if client.process.poll() is None:
                    raise StopProbe('cpu_worker_cleanup_unverified')
                cleanup['status'] = 'PASS'

    def check(self):
        if self.guard.low.is_set() or self.guard.monitor_error.is_set():
            self.resource_abort = True
            raise StopProbe('resource_floor_reached' if self.guard.low.is_set() else 'commit_monitor_unavailable')

    def cpu_request(self, kind, *, load_only=True, expect_hit=False):
        self.check()
        if self.client is None:
            self.client = self.app.WorkerClient(self.profile, asset_probe=True)
        payload = dict(phase='query' if kind == 'bge' else 'rerank', paths=self.paths,
                       versions=dict(self.profile[2]), model_stamp='p6-s4-asset-recovery',
                       load_only=load_only, question='Which color is named in the sample?')
        if kind == 'reranker':
            payload['texts'] = ['The sample names the color blue.']
        with self.app.capture_worker_diagnostic() as diagnostic:
            try:
                result = self.client.call(payload, wait_check=self.check)
            except IngestionError:
                if diagnostic:
                    self.current['worker_failure'] = diagnostic[0]
                raise
        execution = result.get('execution', {})
        self.current['cpu_calls'].append(dict(asset=kind, worker_pid=self.pid(), timings=execution))
        if 'error' in result:
            self.current['worker_failure'] = result['diagnostic']
            raise StopProbe('cpu_worker_failure')
        expected = 'cache_hits' if expect_hit else 'cache_misses'
        if kind not in execution.get(expected, []):
            raise StopProbe('unexpected_cpu_cache_state')
        if not load_only:
            field, count = ('verified_vector_dimensions', 1024) if kind == 'bge' else ('verified_score_count', 1)
            if execution.get(field) != count:
                raise StopProbe('cpu_inference_output_unverified')
        self.check()

    def run(self, name, action, *, requires=True):
        row = dict(stage=name, status='BLOCKED')
        self.report['experiments'].append(row)
        print(f'[P6-S4] {name}', flush=True)
        if self.resource_abort or self.storage_abort or not requires:
            row['category'] = ('storage_stop' if self.storage_abort else
                               'resource_stop' if self.resource_abort else 'prerequisite_failed')
            print(f"[P6-S4] {name} BLOCKED ({row['category']})", flush=True)
            return False
        started = perf_counter()
        row.update(cpu_calls=[], resource_samples=[], gpu_samples=[])
        self.current = row
        with self.sampler(row, self.pid) as self.guard, capture_request_diagnostics() as trace:
            try:
                self.check()
                action()
                self.check()
                row['status'] = 'PASS'
            except Exception as error:
                row.update(status='BLOCKED' if self.resource_abort else 'FAILED', failure=failure(error))
                diagnostic = row.get('worker_failure', row['failure'])
                if diagnostic.get('winerror') in {3, 21, 23, 1117, 1167, 1392, 1393}:
                    self.storage_abort = True
            finally:
                row['ollama_trace'] = trace.snapshot()
        if row['status'] == 'PASS' and (self.guard.low.is_set() or self.guard.monitor_error.is_set()):
            row.update(status='BLOCKED', failure={'category': 'resource_monitor_stopped'})
            self.resource_abort = True
        processes = [sample['cpu_worker'] for sample in row['resource_samples'] if sample['cpu_worker']]
        if processes:
            row['cpu_sampled_peak_private_bytes'] = max(process['private_bytes'] for process in processes)
            row['cpu_sampled_peak_working_set_bytes'] = max(process['working_set_bytes'] for process in processes)
        row['wall_seconds'] = perf_counter() - started
        print(f"[P6-S4] {name} {row['status']} ({row['wall_seconds']:.1f} s)", flush=True)
        return row['status'] == 'PASS'

    def assert_resident(self):
        if not self.app.qwen_ready(CONTEXT, timeout=5):
            raise StopProbe('qwen_residency_or_context_lost')
        self.current['qwen_residency'] = self.app.gpu_residency()

    def unload_qwen(self):
        self.app.api(self.app.OLLAMA, '/api/generate', dict(model=self.app.MODEL, keep_alive=0), timeout=15)
        if any(model['name'] == self.app.MODEL for model in
               self.app.api(self.app.OLLAMA, '/api/ps', timeout=5)['models']):
            raise StopProbe('qwen_unload_not_verified')

    def qwen_load(self):
        from rt08_oracle import check_model

        self.app.ensure_ollama()
        check_model(self.app)
        current = self.app.api(self.app.OLLAMA, '/api/ps', timeout=5)['models']
        if any(model['name'] != self.app.MODEL for model in current):
            raise StopProbe('foreign_model_resident')
        if current:
            self.unload_qwen()
        self.check()
        self.owns_qwen = True
        response = self.app.api(self.app.OLLAMA, '/api/generate', dict(
            model=self.app.MODEL, stream=False, keep_alive='25m', options=dict(num_ctx=CONTEXT, num_gpu=99),
        ), timeout=240)
        self.current['qwen_preload'] = self.app.ollama_metrics(response)
        self.assert_resident()

    def coexist_load(self, kind):
        self.assert_resident()
        self.cpu_request(kind)
        self.assert_resident()

    def cpu_pair(self):
        self.cpu_request('bge')
        self.cpu_request('reranker')

    def inference(self):
        self.assert_resident()
        self.cpu_request('bge', load_only=False, expect_hit=True)
        self.cpu_request('reranker', load_only=False, expect_hit=True)
        self.assert_resident()
        response = self.app.api(self.app.OLLAMA, '/api/generate', dict(
            model=self.app.MODEL, prompt='Reply with one color word: blue.', think=False, stream=False,
            keep_alive='25m', options=dict(num_ctx=CONTEXT, num_gpu=99, num_predict=16, temperature=0),
        ), timeout=120)
        self.current['qwen_inference'] = self.app.ollama_metrics(response)
        if (response.get('done') is not True or not isinstance(response.get('response'), str)
                or not response['response'].strip() or response.get('eval_count', 0) <= 0):
            raise StopProbe('qwen_inference_incomplete')
        self.assert_resident()

    def execute(self):
        from filelock import FileLock
        from rt08_oracle import check_model

        self.owns_qwen = False
        with FileLock(self.app.GPU_LOCK, timeout=60):
            # A cold isolated CPU baseline needs the dedicated Qwen runner unloaded.
            try:
                residents = self.app.api(self.app.OLLAMA, '/api/ps', timeout=2)['models']
            except IngestionError:
                residents = []
            if any(model['name'] != self.app.MODEL for model in residents):
                raise StopProbe('foreign_model_resident')
            if residents:
                check_model(self.app)
                self.unload_qwen()
            for name, action in zip(STAGES[:3], (lambda: self.cpu_request('reranker'),
                                                  lambda: self.cpu_request('bge'), self.cpu_pair)):
                with self.cpu():
                    self.run(name, action)
            try:
                with self.cpu():
                    qwen = self.run(STAGES[3], self.qwen_load)
                    bge = self.run(STAGES[4], lambda: self.coexist_load('bge'), requires=qwen)
                    reranker = self.run(STAGES[5], lambda: self.coexist_load('reranker'), requires=bge)
                    self.run(STAGES[6], self.inference, requires=reranker)
            finally:
                if self.owns_qwen:
                    try:
                        self.unload_qwen()
                    except (IngestionError, StopProbe) as error:
                        self.report['qwen_cleanup_failure'] = failure(error)
                    else:
                        self.report['qwen_cleanup'] = 'PASS'


def pilot(*arguments, candidate=True):
    from s4_recovery_evidence import benchmark_metrics

    record = dict(status='NO_PREFLIGHT', run_directory=None, candidate_retrieval=candidate)
    command = [sys.executable, '-B', '-u', str(Path(__file__).with_name('run_s4_pilot.py')), *arguments]
    environment = dict(os.environ, MAINTIDOC_CANDIDATE_RETRIEVAL='1' if candidate else '0')
    with subprocess.Popen(command, cwd=ROOT, text=True, encoding='utf-8',
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=environment) as process:
        for line in process.stdout:
            prefix = '[P6-S4] Preflight: '
            if line.startswith(prefix):
                path = Path(line[len(prefix):].strip()).resolve(strict=True)
                if path.parent.parent != EVIDENCE or path.name != 'preflight.json':
                    raise StopProbe('invalid_pilot_evidence_path')
                preflight = json.loads(path.read_bytes())
                record.update(run_directory=str(path.parent), status='INCOMPLETE', readiness=preflight['readiness'],
                              fixture_sha256=preflight['fixture_sha256'], controls_sha256=preflight['controls_sha256'])
            elif line.startswith('[P6-S4] En cours'):
                print('[P6-S4] Application running', flush=True)
        record['exit_code'] = process.wait()
    if record['run_directory']:
        folder = Path(record['run_directory'])
        review = folder / 'review.json'
        record['trials'] = [
            json.loads(path.read_bytes()) for path in sorted(folder.rglob('diagnostics-*.json'))
        ]
        if review.is_file():
            record['status'] = json.loads(review.read_bytes())['status']
            record['application_metrics'] = benchmark_metrics(folder)
        elif record['readiness']['weights'] != 'VERIFIED' or any(
            result != 'REACHABLE' for result in record['readiness']['stores'].values()
        ):
            record['status'] = 'BLOCKED'
    return record


def verify_source_coverage():
    from manual_processing import documents, state
    from run_s4_pilot import verified_cases

    cases, _ = verified_cases(application_controls=True)
    registered = [(document['sha256'], state(document) or {}) for document in documents()]
    indexed = {checksum for checksum, job in registered if job.get('status') == 'INDEXED'}
    identity = sorted((checksum, job.get('index_id'), job.get('generation_id'))
                      for checksum, job in registered if checksum in indexed)
    return {
        'indexed_source_count': len(indexed),
        'registered_index_state_sha256': sha256(json.dumps(identity).encode()).hexdigest(),
        'cases_requiring_a_source': sum('source_sha256' in case for case in cases),
        'cases_missing_from_indexed_catalogue': [
            {'case': case['id'], 'source_sha256': case['source_sha256']}
            for case in cases if case.get('source_sha256') and case['source_sha256'] not in indexed
        ],
        'scope': 'Local registration and state files. Live ACLs and index contents require service validation.',
    }


def verify_pair(record):
    import pymupdf
    from run_s4_pilot import normalized, verify_lifecycle_row
    from s3_data import frozen_inputs, source_path

    if record['status'] != 'BENCHMARK_COMPLETE' or record['exit_code'] != 0:
        return False
    run = Path(record['run_directory'])
    trials = json.loads((run / 'application-trials.json').read_bytes())
    manifest, _ = frozen_inputs()
    searchline = manifest['sources']['searchline_fr']['sha256']
    record['pair'] = []
    with pymupdf.open(source_path(manifest, 'validation')) as pdf:
        for row in trials:
            temperature = row['temperature']
            evidence = dict(temperature=temperature, wall_seconds=row['wall_seconds'],
                            checks_passed=False, source_pages=[])
            record['pair'].append(evidence)
            if (row['case'] != 'text-searchline' or row.get('decision') != 'answer'
                    or not row['expected_decision_met'] or row.get('mcp_calls') != 0
                    or verify_lifecycle_row(temperature, row) or verify_lifecycle_row('smoke', row)):
                continue
            supported = False
            for citation in row['citations']:
                page = citation['page']
                quote = normalized(citation['quote'])
                if (citation['source_sha256'] != searchline or type(page) is not int
                        or not 1 <= page <= len(pdf) or not quote
                        or quote not in normalized(pdf[page - 1].get_text())):
                    break
                evidence['source_pages'].append(page)
                if (VOLTAGE_RANGE.search(quote)
                        and VOLTAGE_RANGE.search(normalized(citation['statement']))):
                    supported = True
            else:
                evidence['checks_passed'] = supported
            if temperature == 'cold':
                trace = json.loads((run / '1-text-searchline-cold/diagnostics-text-searchline-text_only.json').read_bytes())
                evidence['checks_passed'] &= any(stage['operation'] == 'ollama.preload' and stage['status'] == 'ok'
                                                  for stage in trace['trace']['stages'])
            if temperature == 'warm':
                preload = row['performance'].get('ollama_preload') or {}
                evidence['checks_passed'] &= preload.get('reused') is True
    passed = ([row['temperature'] for row in record['pair']] == ['cold', 'warm']
              and all(row['checks_passed'] for row in record['pair']))
    if passed:
        record['warm_under_10_seconds'] = record['pair'][1]['wall_seconds'] < 10
    return passed


def require_ready_storage(report, key, storage):
    report[key] = storage
    if storage['status'] != 'READY':
        raise StopProbe(storage['status'])
    initial_volume = report['storage'].get('windows', {}).get('volume') or {}
    current_volume = storage.get('windows', {}).get('volume') or {}
    if initial_volume.get('unique_id') and initial_volume['unique_id'] != current_volume.get('unique_id'):
        raise StopProbe('MODEL_VOLUME_CHANGED')


def require_dedicated_services(report):
    from manual_processing import PROJECT
    from run_s4_pilot import docker_engine_status, storage_status
    from s4_series_rehearsal import LocalBackend

    if docker_engine_status() != 'READY':
        raise StopProbe('LIVE_DOCKER_UNREACHABLE')
    # A listener alone cannot distinguish the active project from a rehearsal.
    backend = LocalBackend(ROOT, PROJECT)
    report['active_backend_bindings'], _ = backend.start()
    stores = storage_status()
    report['services_before_coexistence'] = stores
    if 'UNREACHABLE' in stores.values():
        raise StopProbe('LIVE_STORES_UNREACHABLE')


def live_checks(report, app, profile, paths, *, full_suite):
    from run_s4_pilot import storage_status
    from s4_index_comparison import run as index_comparison
    from s4_live_checks import oracle, retrieval, worker_recovery
    from s4_storage import snapshot
    from maintidoc.config import get_runtime_settings

    require_ready_storage(report, 'storage_after_coexistence', snapshot(get_runtime_settings().model_root))

    stores = storage_status()
    report['services_after_coexistence'] = stores
    if 'UNREACHABLE' in stores.values():
        raise StopProbe('LIVE_STORES_UNREACHABLE')

    if full_suite:
        print('[P6-S4] Verified-PDF Qwen oracle', flush=True)
        report['oracle'] = oracle(ROOT, EVIDENCE)
        if report['oracle']['status'] != 'COMPLETE':
            raise StopProbe('ORACLE_GATE_FAILED')
    pair = report['application_pair'] = pilot('--live', '--application-repetitions', '1',
                                             '--application-case', 'text-searchline')
    pair['verified'] = verify_pair(pair)
    if not pair['verified']:
        raise StopProbe('SEARCHLINE_PAIR_FAILED')
    if not full_suite:
        report['full_suite']['status'] = 'NOT_REQUESTED'
        return True

    try:
        report['qdrant_comparison'] = retrieval(app, EVIDENCE)
    except IngestionError as error:
        report['qdrant_comparison'] = {'status': 'FAILED', 'failure': failure(error)}
    report['multimodal_pair'] = pilot('--live', '--multimodal-pair')
    report['indexing_comparison'] = index_comparison(app, profile, EVIDENCE)
    image_rows = report['multimodal_pair'].get('trials', [])
    if (report['multimodal_pair']['status'] != 'PILOT_COMPLETE'
            or {row.get('mode') for row in image_rows} != {'image', 'text_only'}
            or any(not row.get('expected_decision_met') for row in image_rows)
            or not all(all(row.get('fact_anchors_found', [])) and row.get('expected_visual_page_in_evidence')
                       for row in image_rows if row['mode'] == 'image')):
        report['full_suite']['status'] = 'MULTIMODAL_GATE_FAILED'
        return False

    candidate = report['full_suite'] = pilot('--live', '--application-repetitions', '1')
    if candidate['status'] != 'BENCHMARK_COMPLETE' or candidate['exit_code'] != 0:
        return False
    baseline = report['baseline_full_suite'] = pilot('--live', '--application-repetitions', '1', candidate=False)
    report['source_coverage_after_comparison'] = verify_source_coverage()
    if not (report['qdrant_comparison']['status'] == 'COMPLETE'
            and report['indexing_comparison']['status'] == 'COMPLETE'
            and baseline['status'] == 'BENCHMARK_COMPLETE' and baseline['exit_code'] == 0
            and baseline['fixture_sha256'] == candidate['fixture_sha256']
            and baseline['controls_sha256'] == candidate['controls_sha256']
            and report['source_coverage_after_comparison']['registered_index_state_sha256']
            == report['source_coverage']['registered_index_state_sha256']):
        return False
    require_ready_storage(report, 'storage_before_worker_recovery', snapshot(get_runtime_settings().model_root))
    try:
        report['worker_recovery'] = worker_recovery(app, profile, paths)
    except (IngestionError, OSError, subprocess.TimeoutExpired) as error:
        report['worker_recovery'] = dict(status='FAILED', failure=failure(error))
        return False
    return report['worker_recovery']['status'] == 'COMPLETE'


def reference_regression(output):
    from xml.etree import ElementTree

    manifest = Path(__file__).with_name('reference-regression-tests.txt')
    files = [line.strip() for line in manifest.read_text(encoding='utf-8').splitlines() if line.strip()]
    junit = output.with_suffix('.reference.xml')
    environment = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
    for key in ('MAINTIDOC_NETWORK_PROFILE', 'MAINTIDOC_OBSERVABILITY_MODE',
                'MAINTIDOC_CANDIDATE_RETRIEVAL', 'MAINTIDOC_QWEN_FIRST'):
        environment.pop(key, None)
    print('[P6-S4] Final reference regression', flush=True)
    try:
        completed = subprocess.run(
            [sys.executable, '-B', '-X', 'utf8', '-m', 'pytest', *files, '-q', '-p', 'no:cacheprovider',
             '--junitxml', str(junit)], cwd=ROOT, env=environment, timeout=900,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return {'status': 'FAILED', 'failure': failure(error), 'junit': str(junit)}
    result = {'status': 'FAILED', 'exit_code': completed.returncode, 'junit': str(junit)}
    if not junit.is_file():
        return result
    try:
        suites = ElementTree.parse(junit).findall('.//testsuite')
    except ElementTree.ParseError:
        return result
    result.update({key: sum(int(suite.get(key, 0)) for suite in suites)
                   for key in ('tests', 'failures', 'errors', 'skipped')})
    if completed.returncode == 0 and result['tests'] and not (result['failures'] or result['errors'] or result['skipped']):
        result['status'] = 'PASS'
    return result


def main():
    started = perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--full-suite', action='store_true')
    mode.add_argument('--coexistence-only', action='store_true')
    mode.add_argument('--prepare-dependencies', action='store_true')
    mode.add_argument('--series-rehearsal', action='store_true')
    mode.add_argument('--series-benchmark', action='store_true')
    mode.add_argument('--resume-validation', action='store_true')
    parser.add_argument('--compare-reranking', action='store_true')
    args = parser.parse_args()
    if args.compare_reranking and not args.resume_validation:
        parser.error('--compare-reranking requires --resume-validation')
    full_suite = args.full_suite or args.resume_validation
    os.environ.update(MAINTIDOC_NETWORK_PROFILE='local-v1', MAINTIDOC_OBSERVABILITY_MODE='off',
                      LANGSMITH_TRACING='false', LANGCHAIN_TRACING_V2='false',
                      MAINTIDOC_CANDIDATE_RETRIEVAL='1', MAINTIDOC_QWEN_FIRST='1')
    sys.path.insert(0, str(ROOT / 'scripts/phase1'))
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    prefix = 'coexistence-isolated' if args.coexistence_only else 'rt08-asset-recovery'
    output = EVIDENCE / f'{prefix}-{stamp}.json'
    report = dict(schema_revision=3, status='BLOCKED', preflight={}, experiments=[],
                  mode='COEXISTENCE_ONLY' if args.coexistence_only else 'PREPARATION' if args.prepare_dependencies else
                  'SERIES_BENCHMARK' if args.series_benchmark else 'SERIES_REHEARSAL' if args.series_rehearsal else
                  'RESUME_VALIDATION' if args.resume_validation else 'FULL_SUITE' if full_suite else 'PILOT')
    if not args.coexistence_only:
        for check in ('application_pair', 'full_suite', 'oracle', 'qdrant_comparison', 'multimodal_pair',
                      'indexing_comparison', 'worker_recovery', 'reference_regression'):
            report[check] = {'status': 'BLOCKED'}
    try:
        import assistant_service as app
        from maintidoc.config import get_runtime_settings
        from run_s4_pilot import docker_engine_status, storage_status
        from s4_asset_inventory import AssetMismatch
        from s4_dependency_review import review_series
        from s4_recovery_evidence import replay_archives
        from s4_resource_samples import MIN_COMMIT, MIN_PHYSICAL, Sampler, insufficient, memory
        from s4_storage import snapshot

        settings = get_runtime_settings()
        if args.coexistence_only:
            print('[P6-S4] Isolated coexistence: storage and approved CPU/GPU assets', flush=True)
        report['configured_assets'] = dict(app.PATHS, qwen_model=app.MODEL,
                                           ollama_store=str(MODEL_ROOT / "vlm_ollama"),
                                           ocr=str(settings.model_root / 'ocr' / 'doctr'))
        report['storage'] = snapshot(settings.model_root)
        if not args.coexistence_only:
            report['services_initial'] = dict(docker=docker_engine_status(), stores=storage_status())
            report['series_source_review'] = review_series(ROOT, EVIDENCE)
            report['source_coverage'] = verify_source_coverage()
        if args.prepare_dependencies:
            print('[P6-S4] Storage gate ' + report['storage']['status']
                  + '. Series 3000 ' + report['series_source_review']['state'] + '.', flush=True)
            report['status'] = 'DEPENDENCY_REVIEW_READY'
            return 0
        require_ready_storage(report, 'storage', report['storage'])
        series = report.get('series_source_review', {})
        state = series.get('state')
        publish_pending = args.resume_validation and state == 'SOURCE_REGISTRATION_OR_INDEX_PENDING'
        if publish_pending and (series['local_catalogue_entries'] or series['local_job_status']):
            raise StopProbe('SERIES_ACTIVE_PARTIAL_STATE_REVIEW_REQUIRED')
        rehearse = args.series_rehearsal or args.series_benchmark or publish_pending
        if rehearse:
            if state not in ('SOURCE_REGISTRATION_OR_INDEX_PENDING', 'LOCAL_SOURCE_READY_LIVE_ACL_PENDING'):
                raise StopProbe(state)
            if not (report['storage'].get('windows', {}).get('volume') or {}).get('unique_id'):
                raise StopProbe('MODEL_VOLUME_IDENTITY_UNAVAILABLE')
            if report['services_initial']['docker'] != 'READY':
                raise StopProbe('REHEARSAL_DOCKER_UNAVAILABLE')
        elif not args.coexistence_only:
            report['offline_retrieval'] = replay_archives(EVIDENCE)
        if full_suite and not publish_pending:
            if state != 'LOCAL_SOURCE_READY_LIVE_ACL_PENDING':
                raise StopProbe(state)
            if report['source_coverage']['cases_missing_from_indexed_catalogue']:
                raise StopProbe('SOURCE_COVERAGE_BLOCKED')
        initial = memory()
        report['preflight'].update(initial, physical_floor_bytes=MIN_PHYSICAL, commit_floor_bytes=MIN_COMMIT)
        if insufficient(initial):
            raise StopProbe('resource_floor_reached')
        try:
            paths = assets(report, app, coexistence_only=True) if args.coexistence_only else assets(report, app)
        except (AssetMismatch, json.JSONDecodeError) as error:
            raise StopProbe(error.args[0] if isinstance(error, AssetMismatch) else 'invalid_asset_json') from error
        profile = worker_profile()
        report['preflight'].update(status='READY', worker_versions=dict(profile[2]),
                                   worker_python=profile[0], library_paths=app.worker_paths(profile[1], profile[2]))
        require_ready_storage(report, 'storage_after_assets', snapshot(settings.model_root))
        if rehearse:
            from s4_series_rehearsal import publish, run as rehearse_series

            rehearsal = report['series_rehearsal'] = {'status': 'STARTED', 'storage_checks': []}

            def check_rehearsal_storage():
                current = snapshot(settings.model_root)
                rehearsal['storage_checks'].append(current['status'])
                require_ready_storage(report, 'storage_series_rehearsal_latest', current)

            rehearse_series(ROOT, EVIDENCE, series, rehearsal, check_rehearsal_storage,
                            output.with_suffix('.series'), benchmark=args.series_benchmark,
                            compare_reranking=args.compare_reranking)
            if args.series_rehearsal or args.series_benchmark:
                report['status'] = 'SERIES_BENCHMARK_REVIEW_PENDING' if args.series_benchmark else 'SERIES_REHEARSAL_COMPLETE'
                return 0
            publication = report['series_publication'] = {'status': 'STARTED'}
            report['series_source_review'] = publish(ROOT, EVIDENCE, series, rehearsal, publication,
                                                     check_rehearsal_storage)
            report['source_coverage'] = verify_source_coverage()
            if report['source_coverage']['cases_missing_from_indexed_catalogue']:
                raise StopProbe('SOURCE_COVERAGE_BLOCKED')
        if not args.coexistence_only:
            require_dedicated_services(report)
        if full_suite:
            from s4_live_checks import verify_series_authority

            report['series_live_authority'] = verify_series_authority(app, report['series_source_review'])
        Experiments(app, report, paths, profile, Sampler).execute()
        if (report.get('qwen_cleanup') != 'PASS' or tuple(row['stage'] for row in report['experiments']) != STAGES
                or any(row['status'] != 'PASS' for row in report['experiments'])):
            return 1
        if args.coexistence_only:
            require_ready_storage(report, 'storage_after_coexistence', snapshot(settings.model_root))
            report['status'] = 'COEXISTENCE_COMPLETE'
            return 0
        if not live_checks(report, app, profile, paths, full_suite=full_suite):
            return 1
        if full_suite:
            report['reference_regression'] = reference_regression(output)
            if report['reference_regression']['status'] != 'PASS':
                raise StopProbe('FINAL_REFERENCE_REGRESSION_FAILED')
        report['status'] = 'PILOT_COMPLETE_REVIEW_PENDING'
        return 0
    except KeyboardInterrupt:
        report['status'] = 'INTERRUPTED'
        return 130
    except Exception as error:
        if report.get('series_rehearsal', {}).get('status') == 'STARTED':
            report['series_rehearsal']['status'] = 'FAILED'
        if report.get('series_publication', {}).get('status') == 'STARTED':
            report['series_publication']['status'] = 'FAILED'
        report['failure'] = failure(error, 'asset_preflight' if report['preflight'].get('asset') else 'worker_setup')
        reason = report['failure'].get('category') or report['failure'].get('code')
        print(f'[P6-S4] Stopped at {reason}.', flush=True)
        return 1
    finally:
        report['wall_seconds'] = perf_counter() - started
        with output.open('x', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2, allow_nan=False)
            stream.write('\n')
        print(f'[P6-S4] Consolidated asset recovery diagnostics: {output}', flush=True)


if __name__ == '__main__':
    sys.exit(main())
