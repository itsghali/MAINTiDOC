"""Known rankings and conservative parameter-selection rules."""
from pathlib import Path
from types import SimpleNamespace
import sys
import math
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/phase2'))
from calibrate_retrieval import metrics,decide


def test_partial_anchor_metrics_count_distinct_known_positives():
    records=[SimpleNamespace(payload=dict(element_id=e,page=p)) for e,p in [('a',1),('x',2),('b',1)]]
    actual=metrics(records,dict(positive_element_ids=['a','b'],positive_pages=[1]))
    assert actual['anchor_mrr10']==1 and actual['known_anchor_recall20']==1
    assert actual['partial_anchor_ndcg5']==pytest.approx(1.5/(1+1/math.log2(3)))


def sample(category,base,candidate,hit_base=1,hit_candidate=1):
    return dict(category=category,variants={
        'hybrid-20-60':dict(after=dict(anchor_hit5=hit_base,anchor_hit20=1,anchor_mrr10=base,page_hit5=1)),
        'hybrid-40-61':dict(after=dict(anchor_hit5=hit_candidate,anchor_hit20=1,anchor_mrr10=candidate,page_hit5=1))})


def test_small_or_regressive_gain_keeps_baseline():
    labels=['hybrid-20-60','hybrid-40-61']
    assert decide([sample('table',.5,.51)],labels)=='hybrid-20-60'
    assert decide([sample('table',.5,1,hit_candidate=0)],labels)=='hybrid-20-60'
    assert decide([sample('table',.5,.6)],labels)=='hybrid-40-61'


def test_slice_regression_is_not_hidden_by_global_average():
    cases=[sample('table',.5,.8,1,0),sample('reference',.5,1,0,1)]
    assert decide(cases,['hybrid-20-60','hybrid-40-61'])=='hybrid-20-60'
