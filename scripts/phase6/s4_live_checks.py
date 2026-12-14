"""Bounded supplementary checks using the existing authorized live adapters."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
from types import SimpleNamespace

from maintidoc.ingestion.model import IngestionError, canonical, digest


def worker_recovery(app, profile, paths):
    """Fault and expire a child owned by this check, with production retention."""
    from maintidoc.assistant.model_lifecycle import IDLE_SECONDS
    from maintidoc.assistant.worker_manager import WorkerManager
    from s4_resource_samples import insufficient, memory

    manager = WorkerManager(lambda selected: app.WorkerClient(selected, asset_probe=True))
    request = dict(phase='rerank', paths=paths, versions=dict(profile[2]),
                   model_stamp='p6-s4-worker-recovery', load_only=False,
                   question='Which color is named?', texts=['The sample names the color blue.'])

    def check_resources():
        if insufficient(memory()):
            raise IngestionError('RESOURCE_LIMIT')

    def check_result(client):
        result = client.call(request, wait_check=check_resources)
        if result.get('execution', {}).get('verified_score_count') != 1:
            raise IngestionError('WORKER_RECOVERY_INFERENCE_FAILED')

    try:
        check_resources()
        stopped_process = None
        try:
            with manager.session(profile) as worker:
                check_result(worker)
                stopped_process = worker.process
                stopped_process.terminate()
                stopped_process.wait(timeout=15)
                worker.call(request, wait_check=check_resources)
        except IngestionError as error:
            if stopped_process is None or error.code != 'ENCODING_FAILED' or manager.lifecycle.state != 'STOPPED':
                raise
        else:
            raise IngestionError('WORKER_EXIT_NOT_DETECTED')

        check_resources()
        with manager.session(profile) as replacement:
            if stopped_process is replacement.process or stopped_process.poll() is None:
                raise IngestionError('WORKER_REPLACEMENT_NOT_VERIFIED')
            check_result(replacement)
        idle_start = perf_counter()
        print(f'[P6-S4] Checking actual CPU worker expiry after {IDLE_SECONDS} idle seconds', flush=True)
        while manager.lifecycle.state == 'IDLE' and perf_counter() - idle_start < IDLE_SECONDS + 15:
            sleep(1)
        if manager.lifecycle.state != 'STOPPED' or replacement.process.poll() is None:
            raise IngestionError('WORKER_IDLE_EXPIRY_NOT_VERIFIED')
        return dict(status='COMPLETE', worker_failure='ENCODING_FAILED', replacement_inference=True,
                    configured_idle_seconds=IDLE_SECONDS, observed_idle_seconds=perf_counter() - idle_start,
                    scope='Probe-owned production CPU worker protocol and manager. Qwen is outside this probe.')
    finally:
        manager.lifecycle.close()


def verify_series_authority(app, review):
    """Check the approved source in the dedicated stores before model work."""
    from manual_processing import GROUP, SUBJECT, documents

    source = next(entry for entry in documents() if entry['sha256'] == review['source']['sha256'])
    index = app.service(source)
    row, _ = index._active(SUBJECT, review['index_id'])
    if (row['source_sha256'] != source['sha256'] or str(row['extraction_generation']) != review['generation_id']
            or row['authorized_groups'] != [GROUP] or row['document_id'] != 'ui-' + source['sha256']):
        raise IngestionError('CONSISTENCY_FAILED')
    if digest(index.ingestion.source(SUBJECT, review['generation_id'])) != source['sha256']:
        raise IngestionError('CONSISTENCY_FAILED')
    try:
        index._active('denied', review['index_id'])
    except IngestionError as error:
        if error.code != 'ACCESS_DENIED':
            raise
    else:
        raise IngestionError('CONSISTENCY_FAILED')
    return {'status': 'VERIFIED', 'authorized_groups': [GROUP], 'other_group_refused': True,
            'index_id': review['index_id'], 'generation_id': review['generation_id']}


def oracle(root, evidence):
    script = Path(__file__).with_name('rt08_oracle.py')
    completed = subprocess.run([sys.executable, '-B', '-u', str(script), '--live'],
                               cwd=root, capture_output=True, text=True, encoding='utf-8', timeout=1800)
    for line in reversed(completed.stdout.splitlines()):
        _, _, directory = line.partition(' ')
        if not directory:
            continue
        path = Path(directory).resolve()
        if path.parent != evidence or not path.name.startswith('rt08-f8-oracle-'):
            continue
        result = json.loads((path / 'summary.json').read_bytes())
        return {**{key: result[key] for key in ('status', 'proxy_passed', 'semantic_review', 'error', 'stage')
                   if key in result}, 'cases': len(result['results']), 'exit_code': completed.returncode,
                'evidence': str(path / 'summary.json')}
    return {'status': 'FAILED', 'exit_code': completed.returncode}


def retrieval(app, output):
    """Compare native per-index search on the same vector, filters and current ACL."""
    from cryptography.fernet import Fernet
    from maintidoc.assistant.budget import Budget, scope
    from maintidoc.assistant.corpus import open_sources
    from maintidoc.assistant.retrieval import RetrievalSettings, search
    from maintidoc.assistant.runtime_manifest import request_models
    from maintidoc.security.documents import Photos, ScopedApp
    from maintidoc.security.governance import Governance
    from run_s4_pilot import matches_facts, verified_cases

    fixtures = {'text-searchline', 'text-honeywell', 'control-lens-tools',
                'control-searchline-clearance', 'control-outer-nut', 'text-series', 'control-series-icon'}
    cases = [case for case in verified_cases(application_controls=True)[0] if case['id'] in fixtures]
    report = dict(status='COMPLETE', trials=[], case_count=len(cases), scope='Native Qdrant per source. No reranking or generation.')
    identity = SimpleNamespace(subject='p6-s4-retrieval-assessor', groups=frozenset({'local_owner_demo'}))
    denied = SimpleNamespace(subject='p6-s4-retrieval-denied', groups=frozenset())
    try:
        with TemporaryDirectory(prefix='rt08-retrieval-private-', dir=output) as folder:
            private = Path(folder).resolve()
            key = Fernet.generate_key().decode()
            governance = Governance(private, key)
            photos = Photos(private, key)
            scoped = ScopedApp(app, identity, lambda: None, private, photos, governance)
            outsider = ScopedApp(app, denied, lambda: None, private, photos, governance)
            by_source = {item['document']['sha256']: item for item in open_sources(scoped)[0]}
            for case in cases:
                row = dict(case=case['id'], status='BLOCKED')
                report['trials'].append(row)
                source = by_source.get(case['source_sha256'])
                if not source:
                    row['reason'] = 'SOURCE_UNAVAILABLE'
                    continue
                index = source['index']
                iid = source['job']['index_id']
                forbidden_index = outsider.service(source['document'])
                try:
                    forbidden_index._active(denied.subject, iid)
                except IngestionError as error:
                    if error.code != 'ACCESS_DENIED':
                        raise
                    row['unauthorized_index_access_refused'] = True
                else:
                    raise IngestionError('CONSISTENCY_FAILED')
                budget = Budget(on_charge=lambda model, mcp, kind, count:
                                governance.reserve(identity.subject, {'model': 'models', 'mcp': 'mcp'}[kind], count))
                with scoped.runtime_request(), governance.question(identity.subject) as execution, scope(budget):
                    with scoped.gpu_session(index):
                        models, enabled, _ = request_models(index.config, source['row']['manifest']['models']['models'])
                        index._assistant_cached_models = models if enabled else None
                        index._assistant_model_stamp = digest(canonical(models).encode())
                        encoded = scoped.worker(index, execution, 'query', question=case['question'],
                                                worker_placement='cpu_fp32')
                        for name, mode in (('baseline', 'hybrid'), ('candidate', 'candidate')):
                            started = perf_counter()
                            found = search(index, scoped.SUBJECT, iid, case['question'], encoded,
                                           lambda path, body: scoped.api(index.vectors.url, path, body),
                                           RetrievalSettings(text_mode=mode))
                            if found['policy_revision'] != source['row']['policy_revision']:
                                raise IngestionError('ACCESS_DENIED')
                            pages = {'text-searchline': {24, 66}}.get(case['id'], {case['page']})
                            rank = next((rank for rank, result in enumerate(found['candidates'], 1)
                                         if result.payload['page'] in pages and all(matches_facts(
                                             result.payload['text'], case.get('source_anchors', case['facts'])))), None)
                            row[name] = dict(rank=rank, seconds=perf_counter()-started,
                                             candidates=len(found['candidates']))
                    row['status'] = 'COMPLETE'
    finally:
        app.release_worker()
    if any(row['status'] != 'COMPLETE' for row in report['trials']):
        report['status'] = 'INCOMPLETE'
    for mode in ('baseline', 'candidate'):
        ranks = [row.get(mode, {}).get('rank') for row in report['trials']]
        report[mode] = dict(hit_at_5=sum(rank is not None and rank <= 5 for rank in ranks),
                            hit_at_20=sum(rank is not None and rank <= 20 for rank in ranks))
    return report
