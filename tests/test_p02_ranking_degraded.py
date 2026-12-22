"""P7-S2 P02 (CHG-0414): the reranker never disappears silently.

Scored paths (CUDA fp16 or the commit-aware CPU fallback) report
``ranking_mode='cross_encoder'``. When no cross-encoder can run (memory), the
ranking reports ``unscored_degraded``; the public result carries
``retrieval_degraded`` and a claim-less non-answer becomes
``ranking_insufficient`` (shown in the UI, scored RANKING_DEGRADED by the
evaluator), never a documentary abstention and never an answer labelled ranked.
"""
from types import SimpleNamespace

import pytest

from maintidoc.assistant import worker
from maintidoc.assistant.corpus import rank_candidate_corpus
from maintidoc.security.documents import public_result
from test_generic_ranking import corpus_fixture


def _scoring_worker(device, fallback):
    def run(*args, texts, **kwargs):
        return dict(scores=[1.0 / (1 + i) for i, _ in enumerate(texts)],
                    execution=dict(rerank_device=device, rerank_fallback_cpu=fallback))
    return run


def _refusing_worker(*args, **kwargs):
    raise worker.RerankerMemoryLimit()


@pytest.mark.parametrize('device,fallback', [('cuda_fp16', False), ('cpu_fp32', True)])
def test_generic_route_scored_on_cuda_or_cpu_fallback(tmp_path, device, fallback):
    candidates, retrieved, owners = corpus_fixture([
        [('Item pressure limit 8 bar.', 0.93)], [('Item pressure limit 9 bar.', 0.91)]])
    app = SimpleNamespace(CANDIDATE_GENERIC_RANKING=True, worker=_scoring_worker(device, fallback))
    execution = {}
    result = rank_candidate_corpus(app, None, tmp_path, 'Compare item pressure limits', candidates, [],
                                   retrieved, owners, execution)
    assert execution['candidate_rerank_depth'] > 0
    assert execution['ranking_mode'] == 'cross_encoder'
    assert execution['rerank_placement'] == device
    assert execution['rerank']['rerank_fallback_cpu'] is fallback
    assert any(score is not None for _, score in result)


def test_generic_route_refused_is_marked_unscored(tmp_path):
    candidates, retrieved, owners = corpus_fixture([
        [('Item pressure limit 8 bar.', 0.93)], [('Item pressure limit 9 bar.', 0.91)]])
    app = SimpleNamespace(CANDIDATE_GENERIC_RANKING=True, worker=_refusing_worker)
    execution = {}
    result = rank_candidate_corpus(app, None, tmp_path, 'Compare item pressure limits', candidates, [],
                                   retrieved, owners, execution)
    assert execution['ranking_mode'] == 'unscored_degraded'
    assert execution['candidate_generic_route'] == 'degraded'
    assert all(score is None for _, score in result)


def test_interactive_route_scored_and_refused(tmp_path):
    records = [SimpleNamespace(id=f"{i:02d}", payload={"text": f"voltage row {i}"}) for i in range(12)]
    source = {"job": {"index_id": "i"}}
    texts = [r.payload["text"] for r in records]
    question = "What is the operating voltage?"

    def scored(*args, texts, **kwargs):
        return dict(scores=[float(len(texts) - i) for i, _ in enumerate(texts)], execution={})
    execution = {}
    ranked = rank_candidate_corpus(SimpleNamespace(worker=scored), None, tmp_path, question, records, texts,
                                   [(source, {"candidates": records})], {}, execution)
    assert execution['ranking_mode'] == 'cross_encoder'
    assert ranked[0][1] is not None

    execution = {}
    rank_candidate_corpus(SimpleNamespace(worker=_refusing_worker), None, tmp_path, question, records, texts,
                          [(source, {"candidates": records})], {}, execution)
    assert execution['ranking_mode'] == 'unscored_degraded'

    execution = {'query': {'reranker_evicted_for_memory': True}}
    rank_candidate_corpus(SimpleNamespace(worker=_refusing_worker), None, tmp_path, question, records, texts,
                          [(source, {"candidates": records})], {}, execution)
    assert execution['ranking_mode'] == 'unscored_degraded'


def _result(answer, retrieval):
    return dict(orchestration=dict(session_id='s'), answer=answer, evidence=[],
                execution=dict(budget=dict(model=1, mcp=0), retrieval=retrieval, review={}))


ABSTAIN = dict(decision='abstain', claims=[], observations=[], hypotheses=[],
               clarification='Les documents autorisés ne permettent pas de répondre.', photo_status='not_provided')
ANSWER = dict(decision='answer', claims=[dict(statement='18 à 32 V', source_id='S1', quote='18 to 32 V')],
              observations=[], hypotheses=[], clarification='', photo_status='not_provided')


def test_degraded_abstention_is_insufficient_ranking_not_documentary():
    out = public_result(_result(ABSTAIN, dict(ranking_mode='unscored_degraded')))
    assert out['retrieval_degraded'] is True
    assert out['decision_category'] == 'ranking_insufficient'


def test_degraded_answer_is_marked_unranked():
    out = public_result(_result(ANSWER, dict(ranking_mode='unscored_degraded')))
    assert out['retrieval_degraded'] is True
    assert out['decision_category'] != 'ranking_insufficient'


def test_ranked_results_carry_no_degraded_marker():
    out = public_result(_result(ABSTAIN, dict(ranking_mode='cross_encoder')))
    assert 'retrieval_degraded' not in out
    assert out['decision_category'] != 'ranking_insufficient'


def test_evaluator_counts_degraded_turn_separately():
    from eval_protocol import evaluate_turn
    case = dict(id='c', expected_decision='answer', required_facts=[])
    turn = dict(case_id='c', state='complete', accepted_status=202, decision='abstain', claims=[],
                evidence=[], clarification='x')
    plain = evaluate_turn(turn, case)
    degraded = evaluate_turn(dict(turn, retrieval_degraded=True), case)
    assert 'UNEXPECTED_ABSTENTION' in plain['failures']
    assert 'RANKING_DEGRADED' in degraded['failures']
    assert 'UNEXPECTED_ABSTENTION' not in degraded['failures']
