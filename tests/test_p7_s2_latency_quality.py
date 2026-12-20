"""P7-S2 unit tests for Lots 1-4 (latency dedup, context packing, critic alignment, multi-turn & UI clarity)."""
from __future__ import annotations

import contextlib
from copy import deepcopy
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/phase1'))

import assistant_service as app_mod
import manual_processing
from maintidoc.assistant import corpus
from maintidoc.assistant.budget import Budget, scope
from maintidoc.assistant.context_packing import document_titles_context, prompt_sources
from maintidoc.assistant.conversations import ConversationStore, SubmitTurnRequest
from maintidoc.assistant.grounding import authorize_packet
from maintidoc.assistant.live_workflow import ask_workflow
from maintidoc.assistant.service_bindings import request_service_bindings
from maintidoc.ingestion.model import IngestionError, digest
from maintidoc.security.api import create_app
from maintidoc.security.conversations import ConversationFacade
from maintidoc.security.documents import Documentary, Photos
from maintidoc.security.governance import Governance, Policy
from maintidoc.security.jobs import Jobs
from test_security_identity import headers, identity


def _ev_record(cid, page, text, doc_id='Searchline', *, element_type='paragraph', bbox=None, anchor=None):
    payload = {
        'element_id': f'p{page}-{cid}',
        'page': page,
        'document_id': doc_id,
        'version': 'v1',
        'generation_id': f'gen-{doc_id}',
        'index_id': f'idx-{doc_id}',
        'source_sha256': digest(doc_id.encode('utf-8')),
        'element_type': element_type,
        'text': text,
        'vector_sha256': 'a' * 64,
    }
    if bbox is not None:
        payload['bbox'] = bbox
    if anchor is not None:
        payload['section_anchor'] = anchor
    return SimpleNamespace(id=cid, payload=payload)


def test_get_conversation_deduplicates_pdf_hash_verification_across_turns(tmp_path, monkeypatch):
    """3-turn conversation re-authorizes every turn while hashing each authorized PDF only once per request."""
    source_bytes = b'%PDF-1.4\nSearchline manual bytes'
    source_sha = digest(source_bytes)
    hash_reads = []
    revoked = {'flag': False}

    record = SimpleNamespace(
        id='pt-1',
        payload={
            'element_id': 'p63-1',
            'page': 63,
            'document_id': 'Searchline',
            'version': 'v1',
            'generation_id': 'g1',
            'index_id': 'i1',
            'source_sha256': source_sha,
            'element_type': 'paragraph',
            'text': 'Installation Failed occurs during AAI check.',
            'vector_sha256': 'b' * 64,
        },
    )
    row = {'policy_revision': 1, 'manifest': {'models': {'models': {}}}}
    principal = SimpleNamespace(groups={'owner'})

    def active(subject, index_id):
        if revoked['flag']:
            raise IngestionError('ACCESS_DENIED')
        return row, principal

    def read(subject, index_id, kind, ids):
        return [record] if kind == 'text' and record.payload['element_id'] in ids else []

    def source(subject, generation_id):
        if revoked['flag']:
            raise IngestionError('ACCESS_DENIED')
        hash_reads.append((subject, generation_id))
        return source_bytes

    def profile_elements(subject, generation_id, *, policy_revision):
        return [deepcopy(record.payload)]

    index = SimpleNamespace(
        _active=active,
        read=read,
        ingestion=SimpleNamespace(
            source=source,
            profile_elements=profile_elements,
            database=SimpleNamespace(read_transaction=contextlib.nullcontext),
        ),
    )
    profile = {
        'title': 'Searchline.pdf',
        'method': 'extractive_pdf_description_v2',
        'source_sha256': source_sha,
        'excerpts': [{'page': 1, 'element_id': 'p1-1', 'text': 'Searchline Excel'}],
        'description': 'Searchline Excel',
        'description_pages': [1],
    }
    doc = {'sha256': source_sha, 'path': 'Searchline.pdf', 'pages': 100}
    monkeypatch.setattr(manual_processing, 'documents', lambda: [doc])
    monkeypatch.setenv('MAINTIDOC_REQUEST_SERVICE_REUSE', '1')

    class ReauthorizingDoc:
        def scoped(self, ident, guard_fn):
            return SimpleNamespace(SUBJECT=ident.subject, identity=ident, check=guard_fn)

        @request_service_bindings
        def _load_inner(self, *, app, session_id):
            if revoked['flag']:
                raise IngestionError('ACCESS_DENIED')
            result = {
                'source_sha256': corpus.CORPUS_SHA,
                'corpus_sources': [{
                    'source_sha256': source_sha,
                    'index_id': 'i1',
                    'generation_id': 'g1',
                    'policy_revision': 1,
                    'groups': ['owner'],
                    'profile': profile,
                }],
                'evidence': [{
                    'evidence_id': 'S1',
                    'kind': 'text',
                    'element_id': 'p63-1',
                    'point_id': 'pt-1',
                    'vector_sha256': 'b' * 64,
                    'page': 63,
                    'document_id': 'Searchline',
                    'version': 'v1',
                    'text': 'Installation Failed occurs during AAI check.',
                    'source_sha256': source_sha,
                    'generation_id': 'g1',
                    'index_id': 'i1',
                    'text_sha256': digest(b'Installation Failed occurs during AAI check.'),
                }],
                'photo_sha256': None,
            }
            # Direct authorize_packet across turns exercises verified_pdf_context dedup.
            authorize_packet(index, app.SUBJECT, 'i1', 1, 'g1', source_sha, result['evidence'])
            return {
                'session_id': session_id,
                'answer': {
                    'decision': 'answer',
                    'claims': [{'statement': 'AAI check failed.', 'source_id': 'S1', 'quote': 'Installation Failed occurs during AAI check.'}],
                    'observations': [],
                    'hypotheses': [],
                    'clarification': '',
                    'photo_status': 'not_provided',
                },
                'evidence': [{
                    'evidence_id': 'S1',
                    'page': 63,
                    'document_id': 'Searchline',
                    'source_sha256': source_sha,
                    'kind': 'text',
                    'text': 'Installation Failed occurs during AAI check.',
                }],
                'budget': {'model': 4, 'mcp': 0},
            }

        def load(self, app, session_id):
            return self._load_inner(app=app, session_id=session_id)

    store = ConversationStore(tmp_path / 'conv')
    facade = ConversationFacade(store, ReauthorizingDoc(), jobs=None, governance=None)
    app = SimpleNamespace(SUBJECT='alice', check=lambda: None)
    summary = facade.create_conversation(app)
    for idx in range(3):
        store.append_turn(
            'alice',
            summary.conversation_id,
            request_id=f'req-dedup-{idx:04d}',
            channel='web',
            question=f'Question {idx}',
            transient_image_refs=[],
            state='complete',
            session_id=f'{idx + 1}' * 32,
        )

    convo = facade.get_conversation(app, summary.conversation_id)
    assert len(convo.turns) == 3
    assert all(t.verified_answer is not None for t in convo.turns)
    # 3 turns verified against the same PDF -> only 1 raw PDF read/hash in this request.
    assert len(hash_reads) == 1

    # Polling with include_completed_answers=False skips Documentary.load for settled turns.
    hash_reads.clear()
    light = facade.get_conversation(app, summary.conversation_id, include_completed_answers=False)
    assert len(light.turns) == 3
    assert all(t.verified_answer is None for t in light.turns)
    assert len(hash_reads) == 0

    # Revocation immediately refuses every turn on full re-authorization.
    revoked['flag'] = True
    revoked_convo = facade.get_conversation(app, summary.conversation_id)
    assert all(t.verified_answer is None and t.error == 'ACCESS_DENIED' for t in revoked_convo.turns)


def test_default_context_preserves_table_row_and_section_anchor():
    """Coherent primary-page passages and section_anchor are kept while weak same-doc tail distractors are deferred."""
    s1 = _ev_record('S1', 63, 'Installation Failed during startup.', anchor={'page': 63, 'text': 'Messages de défaut'})
    s2 = _ev_record('S2', 63, 'AAI check failed acceptable criteria.', anchor={'page': 63, 'text': 'Messages de défaut'})
    s4 = _ev_record('S4', 96, 'Power Failed internal supply drop.', anchor={'page': 96, 'text': 'Alimentation'})
    s5 = _ev_record('S5', 93, 'Ce message s’affiche en appuyant sur Entrée.', anchor={'page': 93, 'text': 'Menu calibration'})
    other_doc = _ev_record('D2', 12, 'Installation checklist for SAN 2000.', doc_id='SAN2000',
                           anchor={'page': 12, 'text': 'Installation SAN'})

    # Same-doc weak tail pages (0.35, 0.33 vs 0.95) do not displace S2 on page 63,
    # while a competing document (SAN2000) is always preserved.
    ranked = [(s1, 0.95), (s2, 0.82), (s4, 0.35), (s5, 0.33), (other_doc, 0.30)]
    chosen = corpus.choose_text(ranked, pages=3, generic=False)
    chosen_ids = [r.id for r, _ in chosen]
    assert 'S1' in chosen_ids
    assert 'S2' in chosen_ids
    assert 'D2' in chosen_ids
    assert 'S5' not in chosen_ids
    assert 'S4' not in chosen_ids

    # prompt_sources preserves section_anchor and attaches document_title across multiple documents.
    ev1 = {
        'evidence_id': 'S1', 'page': 63, 'element_id': 'p63-S1', 'text': s1.payload['text'],
        'document_id': 'Searchline', 'version': 'v1', 'source_sha256': s1.payload['source_sha256'],
        'section_anchor': {'page': 63, 'text': 'Messages de défaut'},
    }
    ev2 = {
        'evidence_id': 'S2', 'page': 12, 'element_id': 'p12-D2', 'text': other_doc.payload['text'],
        'document_id': 'SAN2000', 'version': 'v1', 'source_sha256': other_doc.payload['source_sha256'],
        'section_anchor': {'page': 12, 'text': 'Installation SAN'},
    }
    with document_titles_context({
        s1.payload['source_sha256']: 'Searchline Excel Manual',
        other_doc.payload['source_sha256']: 'SAN 2000 Guide',
    }):
        sources = prompt_sources([ev1, ev2], include_document=True)
    assert sources[0]['section_anchor'] == {'page': 63, 'text': 'Messages de défaut'}
    assert sources[0]['document_title'] == 'Searchline Excel Manual'
    assert sources[1]['document_title'] == 'SAN 2000 Guide'


def test_default_route_runs_split_table_and_continuation_neighbors(tmp_path, monkeypatch):
    """Default documentary_only route restores continuation/table neighbors without generic_mode."""
    raw = b'manual-bytes'
    sha = digest(raw)
    e1 = _ev_record('p3-1', 3, 'Pour corriger le défaut :', doc_id='DocA', bbox=[10, 10, 200, 30])
    e2 = _ev_record('p3-2', 3, 'Couper puis réarmer le capteur.', doc_id='DocA', bbox=[10, 35, 200, 55])
    for rec in (e1, e2):
        rec.payload['index_id'] = 'i1'
        rec.payload['generation_id'] = 'g1'
        rec.payload['source_sha256'] = sha
    row = {'policy_revision': 1, 'manifest': {'models': {'models': {}}}}
    principal = SimpleNamespace(groups={'owner'})
    index = SimpleNamespace(
        _active=lambda *a: (row, principal),
        read=lambda s, i, k, ids: [r for r in (e1, e2) if r.payload['element_id'] in ids],
        config=SimpleNamespace(manifest=lambda: {'models': {}}, runtime_versions=()),
        ingestion=SimpleNamespace(
            report=lambda *a, **kw: {'elements': [deepcopy(e1.payload), deepcopy(e2.payload)]},
            source=lambda *a: raw,
            profile_elements=lambda *a, **kw: [deepcopy(e1.payload)],
            database=SimpleNamespace(read_transaction=contextlib.nullcontext),
        ),
    )
    doc = {'sha256': sha, 'path': 'DocA.pdf', 'pages': 10}
    monkeypatch.setattr(manual_processing, 'documents', lambda: [doc])
    monkeypatch.setattr(app_mod, 'current_document', lambda d: d)
    monkeypatch.setattr(app_mod, 'state', lambda d: {'status': 'INDEXED', 'index_id': 'i1', 'generation_id': 'g1'})
    monkeypatch.setattr(app_mod, 'ready_service', lambda d: index)
    monkeypatch.setattr(app_mod, 'service', lambda d: index)
    monkeypatch.setattr(app_mod, 'gpu_session', lambda *a: contextlib.nullcontext())
    monkeypatch.setattr(app_mod, 'worker', lambda *a, **kw: {'execution': {}, 'scores': [0.9]} if kw else {'execution': {}})
    monkeypatch.setattr(corpus, 'search', lambda *a, **kw: {'candidates': [e1], 'policy_revision': 1, 'trace': {}})

    sources, status = corpus.open_sources(app_mod)
    result = {
        'source_sha256': corpus.CORPUS_SHA,
        'corpus_sources': corpus.manifest(sources),
        'corpus_status': status,
        'evidence': [],
        'photo_sha256': None,
        'index_id': 'i1',
        'policy_revision': 1,
        'request': {'documentary_only': True},
    }
    with scope(Budget()):
        prepared, _ = corpus.prepare(
            app_mod, sources, result, 'Comment corriger ?', '', None, 3, 0, 4096, tmp_path, lambda _: None
        )
    assert [ev['element_id'] for ev in prepared['evidence']] == ['p3-p3-1', 'p3-p3-2']


def test_multiturn_context_resolves_followup_and_respects_revocation(tmp_path):
    """Multi-turn summary is bounded <=600 chars, omits revoked turns, and never acts as evidence."""
    key = Fernet.generate_key().decode()
    gov = Governance(tmp_path / 'gov', key, Policy(), hmac_keys=Fernet.generate_key().decode())
    store = ConversationStore(gov.root / 'conv', codec=gov.codec, retention=3600)

    sid_ok = '1' * 32
    sid_revoked = '2' * 32
    submitted_contexts = []

    class StubDocumentary:
        def load(self, app, sid):
            if sid == sid_revoked:
                raise IngestionError('ACCESS_DENIED')
            return {
                'session_id': sid,
                'answer': {
                    'decision': 'answer',
                    'claims': [{'statement': 'Installation Failed vient du contrôle AAI.', 'source_id': 'S1', 'quote': 'AAI'}],
                    'observations': [],
                    'hypotheses': [],
                    'clarification': '',
                    'photo_status': 'not_provided',
                },
                'evidence': [],
                'budget': {'model': 4, 'mcp': 0},
            }

        def ask(self, app, question, photo_id=None, *, conversation_context=None):
            submitted_contexts.append((question, conversation_context))
            return {
                'session_id': '3' * 32,
                'answer': {
                    'decision': 'answer',
                    'claims': [],
                    'observations': [],
                    'hypotheses': [],
                    'clarification': 'Vérifiez le signal AAI.',
                    'photo_status': 'not_provided',
                },
                'evidence': [],
                'budget': {'model': 4, 'mcp': 0},
            }

    facade = ConversationFacade(store, StubDocumentary(), jobs=None, governance=gov)
    app = SimpleNamespace(SUBJECT='alice', check=lambda: None, registered_images=lambda: [])
    summary = facade.create_conversation(app)
    store.append_turn(
        'alice', summary.conversation_id, request_id='req-turn-0001', channel='web',
        question='Message secret révoqué', transient_image_refs=[], state='complete', session_id=sid_revoked,
    )
    store.append_turn(
        'alice', summary.conversation_id, request_id='req-turn-0002', channel='web',
        question='Que signifie Installation Failed sur Searchline ?', transient_image_refs=[], state='complete', session_id=sid_ok,
    )

    facade.submit_turn(
        app,
        summary.conversation_id,
        SubmitTurnRequest(request_id='req-turn-0003', question='Et comment le corriger ?', channel='web'),
    )
    assert len(submitted_contexts) == 1
    q, ctx = submitted_contexts[0]
    assert q == 'Et comment le corriger ?'
    assert ctx is not None and len(ctx) <= 600
    assert 'Installation Failed' in ctx
    assert 'Message secret révoqué' not in ctx

    # Self-contained follow-up question does NOT get polluted with prior turn's context.
    submitted_contexts.clear()
    facade.submit_turn(
        app,
        summary.conversation_id,
        SubmitTurnRequest(
            request_id='req-turn-0004',
            question='Que signifie le message Installation Failed sur le Searchline Excel ?',
            channel='web',
        ),
    )
    assert len(submitted_contexts) == 1
    assert submitted_contexts[0][1] is None


def test_choose_text_drops_irrelevant_foreign_document_noise():
    s1 = _ev_record('S1', 24, 'Searchline Excel nominal 24 V DC (18-32 V).', doc_id='Searchline')
    s4 = _ev_record('S4', 24, 'Tension dans la salle de contrôle.', doc_id='Searchline')
    noise_a = _ev_record('N1', 34, 'Series 3000 17Vdc to 32Vdc.', doc_id='Series3000')
    noise_b = _ev_record('N2', 40, '50 fois la PEL.', doc_id='Respirateur')
    competing = _ev_record('C1', 12, 'Other valid 24 V doc.', doc_id='OtherManual')

    ranked = [(s1, 0.93), (s4, 0.60), (competing, 0.25), (noise_a, 0.00037), (noise_b, 0.00005)]
    chosen_ids = [r.id for r, _ in corpus.choose_text(ranked, pages=3, generic=False)]
    assert chosen_ids == ['S1', 'C1', 'S4']


def test_critic_prompt_includes_neighbor_and_anaphora_rules():
    prompts, _ = app_mod.load_prompts()
    critic_system = prompts['evidence_check_v1']
    assert 'même document_id' in critic_system
    assert 'anaphorique' in critic_system or 'Ce message' in critic_system


def test_jobs_exposes_encoding_failed_code(tmp_path):
    """ENCODING_FAILED from worker/encoder is preserved by Jobs.run instead of masking as EXECUTION_FAILED."""
    key = Fernet.generate_key().decode()
    gov = Governance(tmp_path / 'gov', key, Policy(), hmac_keys=Fernet.generate_key().decode())

    class FailingDocumentary:
        def ask(self, app, question, photo_id=None, **kwargs):
            raise IngestionError('ENCODING_FAILED')

    jobs = Jobs(gov, FailingDocumentary())
    try:
        app = SimpleNamespace(SUBJECT='alice', check=lambda: None)
        submitted = jobs.submit(app, 'Question test')
        jobs.executor.shutdown(wait=True)
        view = jobs.view(app, submitted['job_id'])
        assert view['status'] == 'FAILED'
        assert view['error'] == 'ENCODING_FAILED'
    finally:
        jobs.close()


def test_health_endpoint_requires_auth_and_reports_state(identity):
    app = create_app(identity['settings'], health_state={'status': 'warming'})
    client = TestClient(app)
    assert client.get('/api/v1/health').status_code == 401
    res = client.get('/api/v1/health', headers=headers(identity))
    assert res.status_code == 200
    assert res.json() == {'status': 'warming'}


# ---------------------------------------------------------------------------
# P7-S2 Lot 6 — resident models, prewarm guard, PDF-hash cache, answer+clarify,
# topic carry-over.
# ---------------------------------------------------------------------------


def test_lot6_ollama_keep_alive_accepts_30m_only_from_allow_list(monkeypatch):
    monkeypatch.setenv('MAINTIDOC_OLLAMA_KEEP_ALIVE', '30m')
    assert app_mod._ollama_keep_alive() == '30m'
    monkeypatch.setenv('MAINTIDOC_OLLAMA_KEEP_ALIVE', '-1')
    assert app_mod._ollama_keep_alive() == '5m'
    assert '30m' in app_mod.OLLAMA_KEEP_ALIVE_VALUES


def test_lot6_serve_defaults_keep_models_resident():
    from maintidoc.assistant.documentary_profile import resolve_documentary_profile
    effective = dict(resolve_documentary_profile({}, default="interactive").values)
    assert effective["MAINTIDOC_CPU_IDLE_SECONDS"] == "1800"
    assert effective["MAINTIDOC_OLLAMA_KEEP_ALIVE"] == "30m"
    from maintidoc.assistant.worker_manager import cpu_idle_seconds
    assert cpu_idle_seconds('1800') == 1800


def test_lot6_prewarm_commit_guard_is_bounded(monkeypatch):
    from maintidoc.security.web import prewarm_min_commit_bytes
    monkeypatch.delenv('MAINTIDOC_PREWARM_MIN_COMMIT_GB', raising=False)
    assert prewarm_min_commit_bytes() == 7 * 1024**3
    monkeypatch.setenv('MAINTIDOC_PREWARM_MIN_COMMIT_GB', '5.5')
    assert prewarm_min_commit_bytes() == int(5.5 * 1024**3)
    for bad in ('1', '64', 'abc'):
        monkeypatch.setenv('MAINTIDOC_PREWARM_MIN_COMMIT_GB', bad)
        assert prewarm_min_commit_bytes() == 7 * 1024**3


def test_lot6_health_poll_triggers_retry_hook(identity):
    calls = []
    state = {'status': 'degraded', 'retry': lambda: calls.append(1)}
    client = TestClient(create_app(identity['settings'], health_state=state))
    assert client.get('/api/v1/health').status_code == 401
    assert calls == []
    res = client.get('/api/v1/health', headers=headers(identity))
    assert res.status_code == 200 and res.json() == {'status': 'degraded'}
    assert calls == [1]


def _packet_index(source_bytes, reads, row):
    record = SimpleNamespace(id='pt-1', payload={
        'element_id': 'p5-1', 'page': 5, 'document_id': 'SAN', 'version': 'v1',
        'generation_id': 'g1', 'index_id': 'i1', 'source_sha256': digest(source_bytes),
        'element_type': 'paragraph', 'text': 'AL-01 Orange Chemin FC degrade', 'vector_sha256': 'c' * 64})
    def source(subject, generation_id):
        reads.append(generation_id)
        return source_bytes
    index = SimpleNamespace(_active=lambda *a: (row, None),
                            read=lambda subject, index_id, kind, ids: [record] if kind == 'text' else [],
                            ingestion=SimpleNamespace(source=source))
    evidence = [{'evidence_id': 'S1', 'kind': 'text', 'element_id': 'p5-1', 'point_id': 'pt-1',
                 'vector_sha256': 'c' * 64, 'page': 5, 'document_id': 'SAN', 'version': 'v1',
                 'text': 'AL-01 Orange Chemin FC degrade', 'source_sha256': digest(source_bytes),
                 'generation_id': 'g1', 'index_id': 'i1',
                 'text_sha256': digest(b'AL-01 Orange Chemin FC degrade')}]
    return index, evidence


def test_lot6_process_pdf_cache_skips_rehash_but_keeps_authority_checks(monkeypatch):
    from maintidoc.assistant.grounding import verified_pdf_context
    blob = b'%PDF SAN'
    reads = []
    row = {'policy_revision': 1, 'manifest': {}}
    index, evidence = _packet_index(blob, reads, row)
    sha = digest(blob)
    with verified_pdf_context(set()):
        authorize_packet(index, 'alice', 'i1', 1, 'g1', sha, evidence)
    with verified_pdf_context(set()):  # a new request: process cache hit
        authorize_packet(index, 'alice', 'i1', 1, 'g1', sha, evidence)
    assert reads == ['g1']
    # Revocation still refuses on the cached path (active-row check is live).
    row['policy_revision'] = 2
    with verified_pdf_context(set()), pytest.raises(IngestionError, match='ACCESS_DENIED'):
        authorize_packet(index, 'alice', 'i1', 1, 'g1', sha, evidence)
    # A new policy revision is a different key: full re-read.
    with verified_pdf_context(set()):
        authorize_packet(index, 'alice', 'i1', 2, 'g1', sha, evidence)
    assert reads == ['g1', 'g1']
    # Without a request cache (e.g. corpus.authorize full recheck) nothing is skipped.
    authorize_packet(index, 'alice', 'i1', 2, 'g1', sha, evidence)
    assert reads == ['g1', 'g1', 'g1']


def test_lot6_process_pdf_cache_can_be_disabled(monkeypatch):
    from maintidoc.assistant.grounding import verified_pdf_context
    monkeypatch.setenv('MAINTIDOC_PDF_HASH_CACHE_SECONDS', '0')
    blob = b'%PDF SAN'
    reads = []
    index, evidence = _packet_index(blob, reads, {'policy_revision': 1, 'manifest': {}})
    for _ in range(2):
        with verified_pdf_context(set()):
            authorize_packet(index, 'alice', 'i1', 1, 'g1', digest(blob), evidence)
    assert reads == ['g1', 'g1']


def test_lot6_coverage_only_doubt_keeps_supported_claims_with_clarification():
    from maintidoc.assistant.grounding import MORE_CONTEXT_REQUIRED, apply_review
    value = {'decision': 'answer', 'claims': [
        {'statement': 'AL-01 orange : chemin FC dégradé.', 'source_id': 'S1', 'quote': 'AL-01 Orange Chemin FC degrade'},
        {'statement': 'AL-02 orange : disque en pré-alerte.', 'source_id': 'S1', 'quote': 'AL-02 Orange Disque en pre-alerte'}],
        'observations': [], 'hypotheses': [], 'clarification': '', 'photo_status': 'not_provided'}
    review = dict(supported=[True, True], contradiction=False, observations_supported=[], hypotheses_safe=[],
                  outside_documentary_role=False, photo_status='not_provided',
                  answer_coverage='unrelated', clarification_detail='')
    result = apply_review(value, review)
    assert result['clarification'].startswith(MORE_CONTEXT_REQUIRED)
    assert [c['source_id'] for c in result['claims']] == ['S1', 'S1']
    # One unsupported claim still refuses; contradiction still wins.
    with pytest.raises(IngestionError, match='UNSUPPORTED_CITATION'):
        apply_review(value, dict(review, supported=[True, False]))
    conflict = apply_review(value, dict(review, contradiction=True))
    assert conflict['decision'] != 'answer'
    # Claim-less abstentions keep the existing refusal behaviour.
    empty = dict(value, decision='clarify', claims=[], clarification=MORE_CONTEXT_REQUIRED)
    assert apply_review(empty, dict(review, supported=[]))['claims'] == []


def test_lot6_answer_rules_prefer_documented_possibilities():
    rules = app_mod.ANSWER_V1_CITATION_RULES
    assert 'possibilités documentées' in rules and 'decision=answer' in rules
    assert 'pas une raison de taire' in rules


def test_lot6_topic_hint_gating():
    from maintidoc.security.conversations import _needs_multiturn_context, _needs_topic_hint
    assert _needs_topic_hint('causes possible voyant orange ?')
    assert not _needs_topic_hint('niveau de raid san 2000 ?')
    assert not _needs_topic_hint('quelle est la plage de tension d alimentation du detecteur searchline excel ?')
    assert not _needs_multiturn_context('causes possible voyant orange ?')


def test_lot6_topic_hint_carries_previous_question_only(tmp_path):
    store = ConversationStore(tmp_path / 'conv')
    facade = ConversationFacade(store, documentary=None, jobs=None, governance=None)
    app = SimpleNamespace(SUBJECT='alice', check=lambda: None)
    summary = facade.create_conversation(app)
    assert facade._build_topic_hint(store.get('alice', summary.conversation_id)) is None
    store.append_turn('alice', summary.conversation_id, request_id='req-topic-0001', channel='web',
                      question='niveau de raid san 2000 ?', transient_image_refs=[], state='complete',
                      session_id='1' * 32)
    hint = facade._build_topic_hint(store.get('alice', summary.conversation_id))
    assert hint == 'Q: niveau de raid san 2000 ?'


def test_lot6_idp_recheck_window_is_opt_in(tmp_path, monkeypatch):
    import time as _time
    calls = []
    app = ScopedAppFactory(tmp_path, lambda: calls.append(1))
    monkeypatch.delenv('MAINTIDOC_IDP_RECHECK_SECONDS', raising=False)
    app.check(); app.check()
    assert len(calls) == 2  # default: per-call IdP re-check (P5 behaviour)
    monkeypatch.setenv('MAINTIDOC_IDP_RECHECK_SECONDS', '5')
    app2 = ScopedAppFactory(tmp_path, lambda: calls.append(2))
    app2.check(); app2.check(); app2.check()
    assert calls.count(2) == 1
    app2._guard_ok_at = _time.monotonic() - 6  # window elapsed -> re-check
    app2.check()
    assert calls.count(2) == 2
    monkeypatch.setenv('MAINTIDOC_IDP_RECHECK_SECONDS', '999')  # out of bounds -> per-call
    app3 = ScopedAppFactory(tmp_path, lambda: calls.append(3))
    app3.check(); app3.check()
    assert calls.count(3) == 2


def ScopedAppFactory(tmp_path, guard):
    from maintidoc.security.documents import ScopedApp
    return ScopedApp(SimpleNamespace(ROOT=tmp_path, SUBJECT='local_owner'),
                     SimpleNamespace(subject='alice', groups=frozenset({'a'})), guard, tmp_path, None)


def test_lot6_prewarm_runs_under_private_execution_and_adapter_reuse_default():
    web = (ROOT / 'src/maintidoc/security/web.py').read_text(encoding='utf-8')
    assert 'with private_execution():' in web
    from maintidoc.assistant.documentary_profile import resolve_documentary_profile
    assert dict(resolve_documentary_profile({}, default="interactive").values)["MAINTIDOC_REQUEST_ADAPTER_REUSE"] == "1"
