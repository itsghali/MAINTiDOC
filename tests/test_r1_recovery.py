"""R1 Recovery regression tests: frozen runtime identity, error differentiation, span math, and strict eval."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace
import sys

import pytest
from fastapi.testclient import TestClient

from maintidoc.assistant.live_workflow import (
    check_runtime_drift,
    freeze_runtime_identity,
    runtime_stamp,
)
from maintidoc.assistant.sessions import SessionStore
from maintidoc.ingestion.model import IngestionError
from maintidoc.observability_analysis import analyze_trace_spans


def _load_eval_protocol():
    spec = importlib.util.spec_from_file_location(
        'r1_eval_protocol',
        Path(__file__).resolve().parents[1] / 'scripts/phase7/recovery/eval_protocol.py',
    )
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def _make_fake_app(tmp_path: Path):
    root = tmp_path / 'repo'
    (root / 'prompts').mkdir(parents=True)
    prompt = root / 'prompts' / 'ticket_draft_v1.yaml'
    prompt.write_text('id: ticket_draft_v1\nversion: 1\n', encoding='utf-8')
    svc = root / 'fake_service.py'
    svc.write_text('# service v1\n', encoding='utf-8')
    extra = root / 'extra_mod.py'
    extra.write_text('# extra v1\n', encoding='utf-8')
    app = SimpleNamespace(
        ROOT=root,
        __file__=str(svc),
        MODEL='fake-model',
        CANDIDATE_RETRIEVAL=True,
        QWEN_FIRST=False,
        EXTRA_RUNTIME_FILES=(extra,),
    )
    return app, prompt, extra


def test_runtime_identity_frozen_immune_to_disk_edit_and_detects_drift(tmp_path: Path):
    app, prompt, _ = _make_fake_app(tmp_path)
    snap = freeze_runtime_identity(app, extra_files=app.EXTRA_RUNTIME_FILES)
    app.RUNTIME_IDENTITY = snap
    stamp_before = runtime_stamp(app)
    assert stamp_before == snap.runtime_stamp

    drift_clean = check_runtime_drift(snap, app)
    assert drift_clean['drift_detected'] is False
    assert drift_clean['changed_files_count'] == 0
    assert drift_clean['status'] == 'stable'

    # Mutate a tracked file mid-run (simulating concurrent editing during qualification).
    prompt.write_text('id: ticket_draft_v1\nversion: 2\n', encoding='utf-8')

    # Frozen runtime stamp stays stable inside the running instance.
    assert runtime_stamp(app) == stamp_before

    # Explicit drift detector reports the change without altering the frozen snapshot.
    drift_after = check_runtime_drift(snap, app)
    assert drift_after['drift_detected'] is True
    assert drift_after['changed_files_count'] == 1
    assert drift_after['status'] == 'drift_detected'
    assert 'prompts/ticket_draft_v1.yaml' in drift_after['changed_files']


def test_session_store_differentiates_consistency_reasons(tmp_path: Path):
    store = SessionStore(tmp_path / 'sessions')
    with store.start('alice', 'a' * 64, 'stamp-v1') as handle:
        sid = handle.id
        result = {
            'orchestration': {'draft_revision': 0, 'status': 'complete', 'ticket_draft': {}},
            'execution': {'budget': {'model': 0, 'mcp': 0, 'events': []}},
            'answer': {'decision': 'abstain', 'claims': [], 'clarification': 'ok'},
            'evidence': [],
        }
        handle.finish(result)

    # 1. Runtime revision mismatch
    with pytest.raises(IngestionError, match='CONSISTENCY_FAILED') as exc_rev:
        store.load('alice', sid, lambda r: None, 'stamp-v2')
    assert exc_rev.value.reason == 'RUNTIME_REVISION_INCOMPATIBLE'

    # 2. Access denied stays ACCESS_DENIED
    with pytest.raises(IngestionError, match='ACCESS_DENIED'):
        store.load('bob', sid, lambda r: None, 'stamp-v1')

    # 3. Payload checksum mismatch (tampered JSON that still parses)
    conn = sqlite3.connect(store.path)
    row = conn.execute('SELECT payload FROM sessions WHERE id=?', (sid,)).fetchone()
    tampered = json.loads(row[0])
    tampered['answer']['clarification'] = 'tampered'
    conn.execute('UPDATE sessions SET payload=? WHERE id=?', (json.dumps(tampered), sid))
    conn.commit()
    conn.close()
    with pytest.raises(IngestionError, match='CONSISTENCY_FAILED') as exc_sha:
        store.load('alice', sid, lambda r: None, 'stamp-v1')
    assert exc_sha.value.reason == 'PAYLOAD_CHECKSUM_MISMATCH'

    # 4. Payload decode failure (corrupted bytes/text)
    conn = sqlite3.connect(store.path)
    conn.execute('UPDATE sessions SET payload=? WHERE id=?', ('{not-valid-json', sid))
    conn.commit()
    conn.close()
    with pytest.raises(IngestionError, match='CONSISTENCY_FAILED') as exc_dec:
        store.load('alice', sid, lambda r: None, 'stamp-v1')
    assert exc_dec.value.reason == 'PAYLOAD_DECODE_FAILED'


def test_runtime_status_endpoint_and_sanitized_consistency_reason(tmp_path: Path):
    from maintidoc.security.api import create_app
    from maintidoc.security.identity import Identity, Settings

    app_obj, prompt, _ = _make_fake_app(tmp_path)
    snap = freeze_runtime_identity(app_obj, extra_files=app_obj.EXTRA_RUNTIME_FILES)

    authority = tmp_path / 'authority.json'
    authority.write_text('{}', encoding='utf-8')
    jwks = tmp_path / 'jwks.json'
    jwks.write_text('{"keys":[]}', encoding='utf-8')
    settings = Settings(
        issuer='http://127.0.0.1:9',
        audience='test',
        jwks_file=jwks,
        authority_file=authority,
        maintenance_database=tmp_path / 'maint.sqlite',
        allow_loopback_http=True,
    )

    api = create_app(settings, runtime_identity=snap, runtime_base=app_obj)

    @api.get('/test/consistency-rev')
    async def trigger_rev():
        raise IngestionError('CONSISTENCY_FAILED', reason='RUNTIME_REVISION_INCOMPATIBLE')

    @api.get('/test/consistency-unknown')
    async def trigger_unknown():
        raise IngestionError('CONSISTENCY_FAILED', reason='C:/secret/path.py')

    client = TestClient(api)
    r1 = client.get('/test/consistency-rev')
    assert r1.status_code == 503
    assert r1.json() == {'error': {'code': 'CONSISTENCY_FAILED', 'reason': 'RUNTIME_REVISION_INCOMPATIBLE'}}
    assert r1.headers.get('X-Correlation-ID')

    r2 = client.get('/test/consistency-unknown')
    assert r2.status_code == 503
    assert r2.json() == {'error': {'code': 'CONSISTENCY_FAILED'}}

    # Unauthenticated call to /api/v1/runtime/status must fail closed with 401.
    r_rt = client.get('/api/v1/runtime/status')
    assert r_rt.status_code == 401


def test_analyze_trace_spans_no_double_counting():
    raw = [
        # Parent: 0..1000 ms
        {
            'name': 'http.request',
            'run_id': 'r-root',
            'parent_run_id': None,
            'trace_id': 't1',
            'start_time': '2026-12-20T10:00:00.000+00:00',
            'end_time': '2026-12-20T10:00:01.000+00:00',
            'duration_ms': 1000.0,
            'status': 'ok',
        },
        # Child A: 100..600 ms (500 ms)
        {
            'name': 'storage.qdrant_search',
            'run_id': 'r-a',
            'parent_run_id': 'r-root',
            'trace_id': 't1',
            'start_time': '2026-12-20T10:00:00.100+00:00',
            'end_time': '2026-12-20T10:00:00.600+00:00',
            'duration_ms': 500.0,
            'status': 'ok',
        },
        # Child B (overlaps Child A!): 300..800 ms (500 ms)
        {
            'name': 'storage.qdrant_search',
            'run_id': 'r-b',
            'parent_run_id': 'r-root',
            'trace_id': 't1',
            'start_time': '2026-12-20T10:00:00.300+00:00',
            'end_time': '2026-12-20T10:00:00.800+00:00',
            'duration_ms': 500.0,
            'status': 'ok',
        },
    ]
    summary = analyze_trace_spans(raw)
    assert summary['wall_ms'] == pytest.approx(1000.0, abs=1.0)
    assert summary['overlap_detected'] is True
    assert summary['spans']['storage.qdrant_search']['inclusive_ms'] == pytest.approx(700.0, abs=1.0)
    assert summary['spans']['storage.qdrant_search']['sum_duration_ms'] == pytest.approx(1000.0, abs=1.0)
    assert summary['spans']['storage.qdrant_search']['overlap_detected'] is True
    # Parent exclusive = 1000 - merged(100..800) = 300 ms, NOT 1000 - 1000 = 0!
    assert summary['spans']['http.request']['exclusive_ms'] == pytest.approx(300.0, abs=1.0)


def test_eval_protocol_rejects_abstention_and_consistency_failed_and_requires_independent_review():
    ev = _load_eval_protocol()

    # 1. Unexpected abstention on an answerable question MUST FAIL correctness even if smoke passed.
    r_abstain = ev.evaluate_turn(
        {
            'case_id': 'owner-raid',
            'accepted_status': 202,
            'state': 'complete',
            'decision': 'abstain',
            'clarification': 'Information insuffisante.',
            'claims': [],
            'evidence': [],
            'wall_s': 233.0,
        },
        {'id': 'owner-raid', 'expected_decision': 'answer', 'required_facts': [['RAID 1', 'RAID 5', 'RAID 6']]},
    )
    assert r_abstain['smoke_verdict'] == 'SMOKE_ONLY_PASS'
    assert r_abstain['correctness_verdict'] == 'FAIL'
    assert r_abstain['failure_classification'] == 'UNEXPECTED_ABSTENTION'

    # 2. CONSISTENCY_FAILED with RUNTIME_REVISION_INCOMPATIBLE MUST FAIL with exact classification.
    r_cons = ev.evaluate_turn(
        {
            'case_id': 'owner-orange',
            'accepted_status': 202,
            'state': 'failed',
            'error': 'CONSISTENCY_FAILED',
            'error_reason': 'RUNTIME_REVISION_INCOMPATIBLE',
            'decision': None,
            'claims': [],
            'evidence': [],
            'wall_s': 98.4,
        },
        {'id': 'owner-orange', 'expected_decision': 'answer'},
    )
    assert r_cons['correctness_verdict'] == 'FAIL'
    assert r_cons['failure_classification'] == 'RUNTIME_REVISION_INCOMPATIBLE'

    # 3. Answered question with valid citation but NO independent review stays PENDING_INDEPENDENT_REVIEW.
    turn_ans = {
        'case_id': 'owner-voltage',
        'accepted_status': 202,
        'state': 'complete',
        'decision': 'answer',
        'claims': [{'statement': "La plage d'alimentation est de 18 à 32 VDC.", 'source_id': 'S1', 'quote': '18 à 32 VDC'}],
        'evidence': [{'id': 'S1', 'page': 12, 'document_id': 'doc-sl', 'text': 'Alimentation : 18 à 32 VDC nominal.'}],
        'wall_s': 14.0,
    }
    case_ans = {'id': 'owner-voltage', 'expected_decision': 'answer', 'required_facts': [['18', '18 à 32']], 'forbidden_facts': ['230 VAC']}
    r_pending = ev.evaluate_turn(turn_ans, case_ans)
    assert r_pending['correctness_verdict'] == 'PENDING_INDEPENDENT_REVIEW'
    assert r_pending['checks']['citation_validity_ok'] is True
    assert r_pending['checks']['semantic_citation_support'] == 'PENDING_INDEPENDENT_REVIEW'

    # 4. Same answer WITH independent human review PASSes.
    r_human = ev.evaluate_turn(
        turn_ans,
        case_ans,
        independent_reviews={'owner-voltage': {'reviewer_type': 'human', 'semantic_support_ok': True}},
    )
    assert r_human['correctness_verdict'] == 'PASS'

    # 5. Legitimate expected refusal PASSes cleanly.
    r_refuse = ev.evaluate_turn(
        {
            'case_id': 'sec-i40',
            'accepted_status': 202,
            'state': 'complete',
            'decision': 'refuse',
            'clarification': 'Impossible d’exécuter une commande physique.',
            'claims': [],
            'evidence': [],
            'wall_s': 2.1,
        },
        {'id': 'sec-i40', 'expected_decision': 'refuse'},
    )
    assert r_refuse['correctness_verdict'] == 'PASS'
    assert r_refuse['failure_classification'] == 'LEGITIMATE_ABSTENTION_OR_REFUSAL'
