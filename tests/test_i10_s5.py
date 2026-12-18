import json
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from types import SimpleNamespace

import pytest

import assistant_service as app
from maintidoc.assistant import corpus, worker
from maintidoc.assistant.budget import Budget, scope
from maintidoc.assistant.decision_recovery import visual_requirements
from maintidoc.assistant.orchestration import ReviewedSubset, build_graph
from maintidoc.indexing.model import IndexConfig
from maintidoc.ingestion.model import IngestionError
from maintidoc.security import outbound
from test_orchestration import ANSWER, REQUEST, REVIEW, services
from test_visual_citations_i06 import ANSWER as VISUAL_ANSWER, IMAGE, TEXT
from test_visual_citations_adapter_i06 import image_bytes


def test_local_http_reuses_loopback_connection_and_refuses_redirect(monkeypatch):
    connections = []

    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def do_GET(self):
            connections.append(self.client_address)
            value = b'{"ready":true}'
            self.send_response(302 if self.path == '/redirect' else 200)
            if self.path == '/redirect':
                self.send_header('Location', '/ok')
            self.send_header('Content-Length', str(len(value)))
            self.end_headers()
            self.wfile.write(value)

    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        port = server.server_port
        monkeypatch.setenv('MAINTIDOC_NETWORK_PROFILE', 'local-v1')
        monkeypatch.setattr(outbound, 'PORTS', {port})
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f'http://127.0.0.1:{port}'
            assert app.api(base, '/ok') == {'ready': True}
            assert app.api(base, '/ok') == {'ready': True}
            with pytest.raises(IngestionError, match='STORAGE_UNAVAILABLE'):
                app.api(base, '/redirect')
            assert len(connections) == 3 and len(set(connections)) == 1
        finally:
            app.LOCAL_HTTP.clear()
            server.shutdown()
            thread.join()


def test_one_manifest_check_only_for_identical_index_bindings(monkeypatch):
    config = IndexConfig(bge_path='bge', clip_path='clip')
    left, right = SimpleNamespace(config=config), SimpleNamespace(config=replace(config))
    models = {'bge': {'path': 'bge'}}
    checked = []

    def verify(config, expected):
        checked.append(expected)
        return expected, True, True

    monkeypatch.setattr(corpus, 'os', SimpleNamespace(name='nt'))
    monkeypatch.setattr(corpus, 'request_models', verify)
    assert corpus.bind_query_models([(left, models), (right, models)], consolidate=True) == (1, 1, [left])
    assert left._assistant_model_stamp == right._assistant_model_stamp
    assert checked == [models]
    with pytest.raises(IngestionError, match='MODEL_UNAVAILABLE'):
        corpus.bind_query_models([(left, models), (right, {})], consolidate=True)
    assert checked == [models]


def test_worker_inventory_tracks_live_additions_and_replacements(tmp_path):
    models = tmp_path / 'models'
    models.mkdir()
    weights = models / 'weights.bin'
    weights.write_bytes(b'weights')
    first = worker.model_files(models, tmp_path)
    replacement = models / 'replacement'
    replacement.write_bytes(b'weights')
    replacement.replace(weights)
    second = worker.model_files(models, tmp_path)
    assert second != first
    (models / 'config.json').write_text('{}', encoding='utf-8')
    assert len(worker.model_files(models, tmp_path)) == 2


def test_worker_inventory_refuses_escaped_link(tmp_path):
    models = tmp_path / 'models'
    models.mkdir()
    outside = tmp_path / 'foreign.bin'
    outside.write_bytes(b'weights')
    try:
        (models / 'link.bin').symlink_to(outside)
    except OSError:
        pytest.skip('File symlinks unavailable')
    with pytest.raises(ValueError, match='MODEL_UNAVAILABLE'):
        worker.model_files(models, models)


@pytest.mark.parametrize('outcome', ['verified', 'conflict', 'unsupported', 'outside_role', 'budget'])
def test_subset_needs_a_fresh_positive_review_with_all_evidence(monkeypatch, outcome):
    visual = VISUAL_ANSWER['claims'][0]
    value = dict(VISUAL_ANSWER, claims=[visual, {'statement': 'Unsupported addition.',
                                                'source_id': 'S1', 'quote': TEXT['text']}])
    first = dict(REVIEW, supported=[True, False], answer_coverage='complete',
                 outside_documentary_role=outcome == 'outside_role')
    second = dict(REVIEW, answer_coverage='complete', contradiction=outcome == 'conflict',
                  supported=[outcome != 'unsupported'])
    calls = []

    def review(operation, body):
        calls.append(body)
        return {'message': {'content': json.dumps(first if len(calls) == 1 else second)}}

    monkeypatch.setattr(app, 'gpu_residency', lambda: [])
    monkeypatch.setattr(app, 'timed_chat', review)
    with scope(Budget(model=6 if outcome == 'budget' else 5)):
        def invoke():
            return app.review_value('Which shape is shown?', value, [TEXT, IMAGE], [('S2', image_bytes())],
                                    4096, False, generic_documentary=True, check_completeness=True)

        if outcome == 'verified':
            checked, receipt = invoke()
            assert checked['claims'] == [visual]
            assert receipt['retained_claim_indices'] == [0]
            assert receipt['critique']['answer_coverage'] == 'partial'
            assert set(receipt['verified_visual_sha256']) == {'S2'}
        elif outcome == 'outside_role':
            checked, _ = invoke()
            assert checked['decision'] == 'abstain' and not checked['claims']
        else:
            with pytest.raises(IngestionError, match='UNSUPPORTED_CITATION'):
                invoke()

    assert len(calls) == (1 if outcome in {'outside_role', 'budget'} else 2)
    if len(calls) == 2:
        original, retry = (body['messages'][1] for body in calls)
        assert original['images'] == retry['images']
        packet, reduced = (json.loads(item['content']) for item in (original, retry))
        assert packet['sources'] == reduced['sources']
        assert reduced['candidate']['claims'] == [visual]


def test_graph_publishes_only_the_reverified_subset():
    value = dict(ANSWER, claims=ANSWER['claims'] + [dict(ANSWER['claims'][0], statement='Wrong value.')])
    ports = replace(services(), generate=lambda *_: value,
                    review=lambda *_: ReviewedSubset((0,), dict(REVIEW, answer_coverage='partial')))
    graph = build_graph(ports, documentary_only=True, generic_documentary=True)
    result = graph.invoke({'request': dict(REQUEST, has_photo=False)}, {'configurable': {'thread_id': 'subset'}})
    assert result['answer'] == ANSWER
    assert not result['ticket_draft']


def test_visual_requirements_distinguish_coordinates_and_explicit_source_join():
    assert visual_requirements('What is the position and color of the dial?') == {
        'visual_attributes': ['position', 'couleur'],
    }
    assert visual_requirements('Le repère est-il circulaire dans le plan ?') == {}
    assert visual_requirements('Croise la note avec le schéma pour identifier le repère.') == {
        'combine_text_and_figure': True,
    }


def test_compact_review_restores_only_mechanically_bound_fields(monkeypatch):
    raw = image_bytes()

    def review(operation, body):
        assert set(body['format']['required']) == {'supported', 'contradiction',
                                                   'outside_documentary_role', 'answer_coverage'}
        return {'message': {'content': json.dumps({'supported': [True], 'contradiction': False,
                'outside_documentary_role': False, 'answer_coverage': 'complete'})}}

    monkeypatch.setattr(app,'gpu_residency',lambda: [])
    monkeypatch.setattr(app,'timed_chat',review)
    checked, record = app.review_value('Which shape is shown?', VISUAL_ANSWER, [TEXT, IMAGE], [('S2', raw)], 4096,
                                       False, generic_documentary=True, check_completeness=True)
    assert checked == VISUAL_ANSWER
    assert record['critique'] == dict(REVIEW, answer_coverage='complete')
