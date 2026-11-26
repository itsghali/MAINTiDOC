import math
import pytest
from maintidoc.retrieval_evaluation import ranking_metrics, evaluate, compare


def test_graded_ndcg_and_recall_are_not_hit_rate():
    actual=ranking_metrics(['b','x','a'],{'a':2,'b':1,'c':1})
    assert actual['recall5']==pytest.approx(2/3)
    assert actual['ndcg5']==pytest.approx((1+3/2)/(3+1/math.log2(3)+1/2))
    assert actual['mrr']==1


@pytest.mark.parametrize('rank,expected', [(1,1),(5,.2),(6,1/6),(None,0)])
def test_first_relevant_rank(rank,expected):
    ranked=['x'+str(i) for i in range((rank or 8)-1)]
    if rank:ranked+=['a']
    m=ranking_metrics(ranked,{'a':2})
    assert m['mrr']==expected
    assert m['mrr5']==(expected if rank and rank<=5 else 0)


def test_duplicates_and_empty_qrels():
    assert ranking_metrics(['a','a','b'],{'b':1})['mrr']==.5
    assert ranking_metrics(['a'],{})==dict(recall5=None,ndcg5=None,mrr=None,mrr5=None)


def case():
    return dict(id='q1',inputs=dict(query_language='fr',document_language='en'),
                outputs=dict(relevance={'a':2}),metadata=dict(family='f',split='control'))


def test_failures_count_as_zero_and_latency_not_removed():
    report=evaluate([case()],{'q1':dict(ranking=[],status='timeout',latency_ms=1000)})
    assert report['global_metrics']['errors']==1
    assert report['global_metrics']['metrics']['recall5']==0
    assert report['global_metrics']['latency_ms']['p95']==1000
    assert compare(report,report)==dict(recall5=0,ndcg5=0,mrr=0,mrr5=0)


def test_missing_predictions_split_leak_and_nan_rejected():
    with pytest.raises(ValueError):evaluate([case()],{})
    second=case();second['id']='q2';second['metadata']['split']='dev'
    with pytest.raises(ValueError,match='LEAKAGE'):
        evaluate([case(),second],{x:dict(ranking=['a'],latency_ms=1) for x in ['q1','q2']})
    with pytest.raises(ValueError,match='LATENCY'):
        evaluate([case()],{'q1':dict(ranking=[],latency_ms=math.nan)})
