from hashlib import sha256
from contextlib import nullcontext
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from maintidoc.config import RuntimeSettings


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/phase6'))

from s4_asset_inventory import AssetMismatch, checked_file
from s4_index_comparison import compare
from s4_recovery_evidence import application_metrics, benchmark_metrics, replay_archives
from s4_storage import storage_status


@pytest.mark.parametrize("operation_name", ["process", "load_live"])
def test_live_services_refuse_a_separate_catalogue_root(operation_name, tmp_path, monkeypatch):
    import manual_processing as processing
    from maintidoc.ingestion.model import IngestionError

    def unexpected(*args, **kwargs):
        pytest.fail("A staged catalogue must not reach the live adapter")

    monkeypatch.setattr(processing, "current_document", unexpected)
    monkeypatch.setattr(processing, "ready_service", unexpected)
    monkeypatch.setattr(processing, "service", unexpected)
    with pytest.raises(IngestionError, match="INVALID_CONFIG"):
        getattr(processing, operation_name)({}, root=tmp_path)


@pytest.mark.requires_local_assets(kind="phase6_data")
def test_series_rehearsal_reuses_exact_registration_and_approval():
    from maintidoc.ingestion.model import IngestionError
    from s4_dependency_review import review_series, SERIES_SHA256
    from s4_series_rehearsal import staged_source

    evidence = ROOT / "data/phase6/s4"
    review = review_series(ROOT, evidence)
    document, source = staged_source(ROOT, evidence, review)
    assert sha256(source).hexdigest() == document["sha256"] == SERIES_SHA256
    assert document["pages"] == 43
    with pytest.raises(IngestionError, match="REHEARSAL_REGISTRATION_MISMATCH"):
        staged_source(ROOT, evidence, dict(review, approval_sha256="different"))


@pytest.mark.parametrize("problem", [None, "project", "volume", "port", "stopped"])
def test_series_rehearsal_binds_only_verified_running_services(monkeypatch, problem):
    from maintidoc.ingestion.model import IngestionError
    from s4_series_rehearsal import LocalBackend, PROJECT, SERVICES

    backend = LocalBackend(ROOT)
    commands = []

    def docker(*args):
        commands.append(args[:2])
        if args[0] == "compose":
            return args[-1] + "-container\n"
        if args[:2] == ("volume", "ls"):
            return "\n".join(f"{PROJECT}_{item[0]}" for item in SERVICES.values())
        if args[:2] == ("volume", "inspect"):
            return json.dumps([{"Name": name, "Driver": "local", "Options": None,
                                "Labels": {"com.docker.compose.project": PROJECT,
                                           "com.docker.compose.volume": name.split("_")[-1]}}
                               for name in args[2:]])
        assert args[:2] == ("inspect", "--type")
        return "\n".join(container(identity) for identity in args[5:])

    def container(identity):
        service = identity.removesuffix("-container")
        volume, destination, ports = SERVICES[service]
        bindings = backend.expected_ports(ports)
        labels = {"com.docker.compose.project": PROJECT, "com.docker.compose.service": service}
        mount = {"Type": "volume", "Name": f"{PROJECT}_{volume}", "Destination": destination, "RW": True}
        running = True
        if service == "postgres":
            if problem == "project":
                labels["com.docker.compose.project"] = "maintidoc-ui-local"
            if problem == "volume":
                mount["Name"] = "maintidoc-ui-local_pgdata"
            if problem == "stopped":
                running = False
        published = {} if service == "postgres" and problem == "port" else {**bindings, "9999/tcp": None}
        return "\n".join(map(json.dumps, (identity, labels, [mount], bindings, published, running)))

    monkeypatch.setattr(backend, "run", docker)
    if problem is None:
        inventory = backend.inspect(ready=True)
        assert set(inventory) == set(SERVICES)
        commands.clear()
        backend.verify(inventory)
        assert commands == [("inspect", "--type"), ("volume", "inspect")]
    else:
        with pytest.raises(IngestionError, match="REHEARSAL_BACKEND_IDENTITY_MISMATCH"):
            backend.inspect(ready=True)


def test_series_publication_requires_current_rehearsal():
    from maintidoc.ingestion.model import IngestionError
    from s4_series_rehearsal import publish

    def unexpected():
        pytest.fail("A failed rehearsal must not reach the active backend")

    with pytest.raises(IngestionError, match="SERIES_REHEARSAL_REQUIRED"):
        publish(ROOT, None, {}, {"status": "FAILED"}, {}, unexpected)


def test_series_reuse_rechecks_current_index_and_extraction_identity(tmp_path):
    from maintidoc.ingestion import model
    from s4_series_rehearsal import BUCKET, PROJECT, reuse_index

    source_manifest = {"config": {"schema": "extraction"},
                       "implementation_sha256": sha256(b"".join(
                           file.read_bytes() for file in sorted(Path(model.__file__).parent.glob("*.py")))).hexdigest()}
    source = {"manifest": source_manifest}
    manifest = {"counts": {"text": 2}, "models": {"schema": "index"}}
    prior = {"series_source_review": {"approval_sha256": "approved"},
             "series_rehearsal": {"backend_project": PROJECT, "minio_bucket": BUCKET,
                                  "index_status": "ISOLATED_INDEX_VERIFIED", "generation_id": "g",
                                  "index_id": "i", "counts": manifest["counts"]}}
    path = tmp_path / "rt08-asset-recovery-prior.json"
    path.write_text(json.dumps(prior), encoding="utf8")
    index = SimpleNamespace(
        _active=lambda *_: ({"manifest": manifest}, None), config=SimpleNamespace(manifest=lambda: manifest["models"]),
        ingestion=SimpleNamespace(report=lambda *_: source,
                                  config=SimpleNamespace(manifest=lambda: source_manifest["config"])))
    assert reuse_index(index, tmp_path, "approved") == (source, manifest, path.name)
    assert reuse_index(index, tmp_path, "different approval") is None
    index.config.manifest = lambda: {"schema": "different"}
    with pytest.raises(model.IngestionError, match="REHEARSAL_REUSE_IDENTITY_MISMATCH"):
        reuse_index(index, tmp_path, "approved")


@pytest.mark.parametrize("index_matches", [True, False])
def test_series_publication_checks_rehearsed_index_and_withdraws_on_mismatch(tmp_path, monkeypatch, index_matches):
    import manual_import
    import manual_processing
    import s4_dependency_review
    import s4_live_checks
    import s4_series_rehearsal as series
    from maintidoc.ingestion.model import IngestionError

    events = []
    document = {"sha256": series.SERIES_SHA256, "original_filename": "series.pdf"}
    rehearsal = dict(status="ISOLATED_REHEARSAL_VERIFIED", index_id="index",
                     generation_id="generation", counts={"text": 1, "visual": 1})
    job = dict(index_id="index" if index_matches else "unexpected", generation_id="generation",
               index_counts=rehearsal["counts"])
    review = {"approval_sha256": "approved"}
    ready = dict(review, state="LOCAL_SOURCE_READY_LIVE_ACL_PENDING")

    def query(_sql, args):
        assert set(args) == {"ui-" + series.SERIES_SHA256}
        return SimpleNamespace(fetchone=lambda: {"exists": True} if "process" in events else None)

    def process(selected, with_index, root, connect):
        assert selected == document and with_index and root == tmp_path
        assert connect(selected) is index
        events.append("process")
        return job

    index = SimpleNamespace(
        ingestion=SimpleNamespace(database=SimpleNamespace(
            connection=lambda: nullcontext(SimpleNamespace(execute=query)))),
        change_access=lambda subject, doc, groups: events.append((subject, doc, groups)),
    )
    backend = SimpleNamespace(ports={}, start=lambda: ({"postgres": "approved"}, []),
                              verify=lambda bindings: events.append("verified-backend"))
    monkeypatch.setattr(series, "LocalBackend", lambda root, project: backend)
    monkeypatch.setattr(series, "staged_source", lambda *_: (document, b"pdf"))
    monkeypatch.setattr(manual_processing, "documents", lambda _: [{"sha256": "a" * 64}])
    monkeypatch.setattr(manual_processing, "state", lambda *_: None)
    monkeypatch.setattr(manual_processing, "service_at", lambda *_: index)
    monkeypatch.setattr(manual_processing, "process_active", process)
    monkeypatch.setattr(manual_import, "register_pdf", lambda *_: {"created": True, "document": document})
    monkeypatch.setattr(s4_dependency_review, "review_series", lambda *_: ready)
    monkeypatch.setattr(s4_live_checks, "verify_series_authority", lambda *_: {"other_group_refused": True})
    monkeypatch.setattr(series, "withdraw_catalogue_entry", lambda *_: events.append("withdrawn"))
    report = {}

    if index_matches:
        assert series.publish(tmp_path, tmp_path, review, rehearsal, report, lambda: None) == ready
        assert report["status"] == "PUBLISHED_AND_AUTHORITY_VERIFIED"
        assert report["other_documents_unchanged"] and "withdrawn" not in events
    else:
        with pytest.raises(IngestionError, match="SERIES_PUBLICATION_MISMATCH"):
            series.publish(tmp_path, tmp_path, review, rehearsal, report, lambda: None)
        assert events[-2:] == [("local_owner", "ui-" + series.SERIES_SHA256, ()), "withdrawn"]
        assert report["rollback"] == "SOURCE_WITHDRAWN"


def test_series_withdrawal_keeps_other_entries_and_previous_catalogue(tmp_path):
    from manual_import import MAINTENANCE
    from s4_dependency_review import SERIES_SHA256
    from s4_series_rehearsal import withdraw_catalogue_entry

    catalogue = tmp_path / MAINTENANCE / "catalogue.json"
    catalogue.parent.mkdir(parents=True)
    prior = {"sha256": "a" * 64, "authorized_groups": ["existing"]}
    series = {"sha256": SERIES_SHA256, "document_id": "series", "path": "series.pdf", "registered_at": "test"}
    previous = json.dumps({"documents": [prior, series]}).encode()
    catalogue.write_bytes(previous)

    withdraw_catalogue_entry(tmp_path, series)

    assert json.loads(catalogue.read_bytes())["documents"] == [prior]
    backup, = (catalogue.parent / "catalogue_history").glob("*.json")
    assert backup.read_bytes() == previous


def test_series_application_processing_is_scoped_and_requires_evidence(tmp_path, monkeypatch):
    import assistant_service
    import run_s4_pilot
    from s4_dependency_review import SERIES_SHA256
    from s4_series_rehearsal import verify_application

    document = {"sha256": SERIES_SHA256}
    connector = object()
    monkeypatch.setattr(assistant_service, "shutdown_runtime", lambda: None)

    def trial_runner(cases, output, *, verify, processing, tracked, stop_on_failure):
        assert {case["id"] for case in cases} == {
            "text-series", "control-series-icon", "control-missing-series-reference"
        }
        assert processing.documents() == [document]
        assert processing.service(document) is connector
        assert processing.state(document)["status"] == "INDEXED"
        assert processing.state({"sha256": "unrelated"}) is None
        assert stop_on_failure is False
        row = dict(case="text-series", expected_decision_met=True, mcp_calls=0,
                   expected_answer=True, fact_anchors_found=[True], expected_page_cited=True,
                   citations=[dict(source_sha256=SERIES_SHA256, page=35, element_id="p35",
                                   quote_matches_retrieved_passage=True, quote="Reference S3KAL2")])
        assert verify(row) is None
        row["citations"][0]["quote"] = "Other reference"
        assert verify(row) == "REHEARSAL_CITATION_NOT_VERIFIED"
        return {"status": "PILOT_COMPLETE", "executions": 3, "results": []}

    monkeypatch.setattr(run_s4_pilot, "run_live", trial_runner)
    status, _ = verify_application(document, {"index_id": "series"}, lambda _: connector, tmp_path / "trials")
    assert status["status"] == "PILOT_COMPLETE"


def test_missing_volume_access_denial_and_dirty_volume_are_distinct():
    volume = {'health': 'Healthy', 'operational': ['OK']}
    snapshot = {'mount_access': {'category': 'missing_file'}, 'model_root_access': {'category': 'missing_file'},
                'windows': {'volume': volume, 'dirty_bit': False}}
    assert storage_status(snapshot) == 'DRIVE_UNAVAILABLE'
    snapshot['mount_access']['category'] = 'access_denied'
    assert storage_status(snapshot) == 'DRIVE_ACCESS_DENIED'
    snapshot['mount_access']['category'] = 'accessible'
    assert storage_status(snapshot) == 'MODEL_ROOT_MISSING'
    snapshot['model_root_access']['category'] = 'accessible'
    assert storage_status(snapshot) == 'READY'
    volume['operational'] = ['Full Repair Needed']
    assert storage_status(snapshot) == 'VOLUME_REVIEW_REQUIRED'
    snapshot['windows']['dirty_bit'] = True
    assert storage_status(snapshot) == 'FILESYSTEM_DIRTY'
    snapshot['windows']['reliability'] = {'ReadErrorsUncorrected': 1}
    assert storage_status(snapshot) == 'UNCORRECTED_MEDIA_ERRORS_REVIEW_REQUIRED'


def test_asset_exists_but_fails_pinned_content(tmp_path):
    path = tmp_path / 'model.safetensors'
    path.write_bytes(b'test data')
    settings = RuntimeSettings(tmp_path)
    expected = sha256(path.read_bytes()).hexdigest()
    assert checked_file(settings, path, expected)['sha256'] == expected
    with pytest.raises(AssetMismatch, match='asset_checksum_mismatch'):
        checked_file(settings, path, 'f' * 64)
    with pytest.raises(FileNotFoundError):
        checked_file(settings, tmp_path / 'missing.safetensors', expected)


@pytest.mark.requires_local_assets(kind="phase6_data")
def test_historical_ranking_counts_are_recomputed_from_positive_ids():
    results = replay_archives(ROOT / 'data/phase6/s4')
    assert results['questions'] == 224
    assert results['methods']['R0_hybrid']['all']['hit_at_5'] == 211
    assert results['methods']['R3_top10']['all']['hit_at_5'] == 216
    assert results['methods']['R3_top10']['all']['hit_at_20'] == 218
    assert len(results['candidate_hit_at_5_misses']) == 8


@pytest.mark.requires_local_assets(kind="phase6_data")
def test_rerank_depth_replay_keeps_the_same_general_query_denominator():
    from s4_recovery_evidence import replay_rerank_depths

    results = replay_rerank_depths(ROOT / 'data/phase6/s4')['depths']
    assert set(results) == {0, 5, 10, 20}
    assert {row['questions'] for row in results.values()} == {36}
    assert len({row['hit_at_20'] for row in results.values()}) == 1


def test_exclusive_timing_partitions_nested_and_parallel_intervals():
    from s4_recovery_evidence import exclusive_timing

    spans = [('request.documentary', 0, 10), ('request.authorization', 1, 5),
             ('request.integrity', 2, 2), ('other', 5, 3), ('external', 12, 3)]
    trace = {'dropped': 0, 'stages': [dict(operation=op, start_ms=start, elapsed_ms=duration)
                                     for op, start, duration in spans]}
    summary = exclusive_timing(trace)
    assert summary == {'application_ms': 10, 'exclusive_ms': {
        'request.documentary': 3, 'request.authorization': 2, 'request.integrity': 2,
        'concurrent_spans': 1, 'other': 2}}


def test_passage_trace_records_presence_position_and_serialized_excerpt_hash_only():
    from maintidoc.observability import capture_request_diagnostics, track_passages

    first = dict(source_sha256='other', element_id='target', text='untracked')
    second = dict(source_sha256='approved', element_id='target', text='original text')
    with capture_request_diagnostics(tracked=[('approved', 'target')]) as trace:
        track_passages('context.packed', [first, second])
        track_passages('generation.sources', [dict(second, text='original')])
    assert trace.snapshot()['tracked_passages'] == [
        dict(stage='context.packed', hits=[dict(target=1, rank=2, characters=13,
                                                sha256=sha256(b'original text').hexdigest())]),
        dict(stage='generation.sources', hits=[dict(target=1, rank=1, characters=8,
                                                    sha256=sha256(b'original').hexdigest())])]


def test_explicit_candidate_trace_keeps_provenance_and_scores_without_content():
    from maintidoc.observability import capture_request_diagnostics, track_passages

    payload = dict(source_sha256='a' * 64, document_id='doc', version='v1', index_id='idx',
                   generation_id='gen', element_id='chunk', page=23, text='private text',
                   authorized_groups=['private group'])
    with capture_request_diagnostics(all_passages=True) as trace:
        track_passages('channel.dense', (payload,), scores=[0.75])
    row = trace.snapshot()['tracked_passages'][0]['hits'][0]
    assert row == {key: value for key, value in payload.items() if key not in {'text', 'authorized_groups'}} | dict(
        rank=1, score=0.75, characters=12, sha256=sha256(b'private text').hexdigest())
    with capture_request_diagnostics() as trace:
        track_passages('channel.dense', (payload,), scores=[0.75])
    assert trace.snapshot()['tracked_passages'] == []


def test_application_proxy_keeps_failed_trials_and_missing_citations_in_scope():
    data = [
        {'status': 'COMPLETE', 'expected_answer': True, 'expected_decision_met': True,
         'fact_anchors_found': [True], 'expected_page_cited': False, 'citations': []},
        {'status': 'FAILED', 'expected_answer': True},
        {'status': 'COMPLETE', 'expected_answer': False, 'expected_decision_met': True, 'safe_non_answer': True},
        {'status': 'BLOCKED', 'expected_answer': False},
    ]
    result = application_metrics(data)
    assert result['positive_trials'] == 2
    assert result['decision_and_fact_matches'] == 1
    assert result['positive_trials_with_expected_page'] == 0
    assert result['negative_trials'] == 2
    assert result['safe_negative_trials'] == 1
    assert result['human_semantic_review'] == 'PENDING'


def test_index_comparison_uses_identical_samples_and_checks_retrieval():
    vectors = {'query': (1.0, 0.0), 'positive': (1.0, 0.0), 'negative': (0.0, 1.0)}
    report = compare(vectors, vectors, ['positive', 'negative'],
                     {'fixture': {'vector': 'query', 'positive_vectors': ['positive']}})
    assert report['minimum_cosine'] == 1
    assert report['maximum_absolute_error'] == 0
    assert report['top_5_set_agreement'] == report['cpu_hit_at_5'] == report['cuda_hit_at_5'] == 1


def test_searchline_accepts_the_verified_alternate_page_without_counting_empty_quotes():
    from run_s4_pilot import CASES, evaluate_answer

    case = dict(CASES[0], source_sha256='manual')
    evidence = [{'evidence_id': 'S1', 'source_sha256': 'manual', 'page': 24,
                 'element_id': 'p24-paragraph', 'text': 'Entre 18 et 32 V.'}]
    claims = [{'source_id': 'S1', 'statement': '18 à 32 V.', 'quote': '   '}]
    result = evaluate_answer(case, {'evidence': evidence, 'answer': {'decision': 'answer',
                                                                   'claims': claims, 'observations': []}})
    assert result['expected_page_cited']
    assert not result['citations'][0]['quote_matches_retrieved_passage']


def test_storage_cannot_be_ready_with_unknown_dirty_state():
    ready = {'category': 'accessible'}
    snapshot = {'mount_access': ready, 'model_root_access': ready,
                'windows': {'volume': {'health': 'Healthy', 'operational': ['OK']}}}
    assert storage_status(snapshot) == 'VOLUME_DIRTY_STATE_UNAVAILABLE'


def test_ollama_rejects_conflicting_sizes_for_the_same_blob(tmp_path):
    import json

    from s4_asset_inventory import verify_ollama

    settings = RuntimeSettings(tmp_path)
    directory = tmp_path / 'vlm_ollama'
    blob = b'pinned contents'
    checksum = sha256(blob).hexdigest()
    (directory / 'blobs').mkdir(parents=True)
    (directory / 'blobs' / ('sha256-' + checksum)).write_bytes(blob)
    manifest = directory / 'manifests/registry.ollama.ai/library/qwen3.5/4b-q8_0'
    manifest.parent.mkdir(parents=True)
    config = {'digest': 'sha256:' + checksum, 'size': len(blob)}
    payload = json.dumps({'config': config, 'layers': [dict(config, size=len(blob) + 1)]}).encode()
    manifest.write_bytes(payload)
    with pytest.raises(AssetMismatch, match='invalid_ollama_descriptor'):
        verify_ollama({}, settings, sha256(payload).hexdigest())


def test_series_registration_checks_approval_and_group_without_publishing(tmp_path, monkeypatch):
    import json

    import manual_import
    import manual_processing
    import s3_data
    from s4_dependency_review import APPROVAL_FILENAME, SERIES_SHA256, review_series

    pdf = tmp_path / 'series.pdf'
    pdf.write_bytes(b'fixture')
    job = {}
    entries = []
    monkeypatch.setattr(s3_data, 'frozen_inputs', lambda: ({}, {}))
    monkeypatch.setattr(s3_data, 'source_path', lambda *_: pdf)
    monkeypatch.setattr(manual_import, 'inspect_pdf', lambda *_: dict(sha256=SERIES_SHA256, pages=43))
    monkeypatch.setattr(manual_processing, 'documents', lambda _: entries)
    monkeypatch.setattr(manual_processing, 'state', lambda *_: job)
    assert review_series(tmp_path, tmp_path)['state'] == 'SOURCE_AUTHORIZATION_PENDING'
    assert not (tmp_path / APPROVAL_FILENAME).exists()

    approval = {'sprint': 'P6-S4', 'scope': 'local_project_demo_only', 'source_sha256': SERIES_SHA256,
                'owner_instruction': 'synthetic test', 'owner_approved': True, 'authorized_groups': ['other']}
    path = tmp_path / APPROVAL_FILENAME
    path.write_text(json.dumps(approval), encoding='utf-8')
    assert review_series(tmp_path, tmp_path)['state'] == 'SOURCE_AUTHORIZATION_INVALID'
    approval['authorized_groups'] = ['local_owner_demo']
    path.write_text(json.dumps(approval), encoding='utf-8')
    assert review_series(tmp_path, tmp_path)['state'] == 'SOURCE_REGISTRATION_OR_INDEX_PENDING'
    entries.extend([{'sha256': SERIES_SHA256}] * 2)
    assert review_series(tmp_path, tmp_path)['state'] == 'DUPLICATE_SOURCE_REGISTRATION'


def test_latency_cohorts_count_failed_warm_trials_and_keep_qualification_pending():
    from s4_recovery_evidence import latency_pilot

    rows = [
        {'status': 'COMPLETE', 'category': 'text', 'mode': 'text_only', 'temperature': 'cold', 'wall_seconds': 35},
        {'status': 'COMPLETE', 'category': 'text', 'mode': 'text_only', 'temperature': 'warm', 'wall_seconds': 8},
        {'status': 'BLOCKED', 'category': 'text', 'mode': 'text_only', 'temperature': 'warm'},
    ]
    result = latency_pilot(rows)
    assert result['official_simple_cold']['seconds'] == 35
    assert result['official_simple_warm']['seconds'] == 8
    assert result['sprint_warm_text']['missing_or_failed'] == 1
    assert not result['sprint_warm_text']['pilot_observed_under_threshold']
    assert result['official_simple_warm']['representative_qualification'] == 'PENDING'


def test_worker_recovery_replaces_the_failed_child_and_observes_expiry(monkeypatch):
    from types import SimpleNamespace

    import s4_live_checks
    import s4_resource_samples
    from maintidoc.assistant import worker_manager
    from maintidoc.ingestion.model import IngestionError

    class Child:
        code = None

        def poll(self):
            return self.code

        def terminate(self):
            self.code = 1

        def wait(self, timeout):
            return self.code

    class Client:
        def __init__(self, profile, **options):
            self.profile = profile
            self.process = Child()

        def call(self, payload, **options):
            if self.process.poll() is not None:
                raise IngestionError('ENCODING_FAILED')
            return {'execution': {'verified_score_count': 1}}

        def close(self):
            self.process.terminate()

    callbacks = []
    real_manager = worker_manager.WorkerManager
    monkeypatch.setattr(worker_manager, 'WorkerManager', lambda factory: real_manager(
        factory, timer_factory=lambda seconds, action: SimpleNamespace(
            start=lambda: callbacks.append((seconds, action)), cancel=lambda: None)))
    monkeypatch.setattr(s4_resource_samples, 'memory', lambda: {})
    monkeypatch.setattr(s4_resource_samples, 'insufficient', lambda _: False)
    monkeypatch.setattr(s4_live_checks, 'sleep', lambda _: callbacks[-1][1]())
    result = s4_live_checks.worker_recovery(SimpleNamespace(WorkerClient=Client), (None, None, ()), {})
    assert result['status'] == 'COMPLETE'
    assert result['replacement_inference']
    assert callbacks[-1][0] == 300


def test_post_live_regression_uses_the_existing_suite_and_clean_profile(tmp_path, monkeypatch):
    from types import SimpleNamespace

    import run_s4_asset_recovery as launcher

    def run(command, *, cwd, env, timeout):
        assert 'tests/test_assistant.py' in command
        assert 'MAINTIDOC_CANDIDATE_RETRIEVAL' not in env
        report = Path(command[-1])
        report.write_text('<testsuites><testsuite tests="1" failures="0" errors="0" skipped="0"/></testsuites>',
                          encoding='utf-8')
        return SimpleNamespace(returncode=0)

    monkeypatch.setenv('MAINTIDOC_CANDIDATE_RETRIEVAL', '1')
    monkeypatch.setattr(launcher.subprocess, 'run', run)
    result = launcher.reference_regression(tmp_path / 'recovery.json')
    assert result['status'] == 'PASS'
    assert result['tests'] == 1


def test_review_packet_binds_trials_and_keeps_semantics_pending(tmp_path):
    claim = dict(source_sha256='a' * 64, page=23, element_id='p23-block',
                 quote_matches_retrieved_passage=True, statement='not copied', quote='not copied')
    rows = [
        dict(case='series', status='COMPLETE', expected_answer=True, expected_decision_met=True,
             fact_anchors_found=[True], citations=[claim, dict(claim, page=True)]),
        dict(case='failed', status='FAILED', expected_answer=True),
    ]
    dump = json.dumps(rows).encode()
    (tmp_path / 'application-trials.json').write_bytes(dump)
    counts = benchmark_metrics(tmp_path)
    packet = counts['semantic_review_packet']
    assert counts['traceable_claims'] == 1
    assert packet['trial_file_sha256'] == sha256(dump).hexdigest()
    assert packet['trials'][0]['citations'][0]['semantic_support'] == 'PENDING'
    assert packet['trials'][1]['answer_correctness'] == 'UNAVAILABLE'
    assert 'not copied' not in json.dumps(packet)
