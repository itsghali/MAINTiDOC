"""Independent checks of parity verifier sensitivity and equal-score handling."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/phase2'))
from verify_retrieval import check_rrf


def test_unambiguous_rrf_requires_actual_zero_based_score():
    branches=[[dict(id='a',score=3),dict(id='b',score=2)]]
    good=[dict(id='a',score=1/60),dict(id='b',score=1/61)]
    assert check_rrf(branches,good,60,2)['exact_score_checks']==2
    with pytest.raises(AssertionError):
        check_rrf(branches,[dict(id='a',score=1/61),dict(id='b',score=1/62)],60,2)


def test_equal_source_scores_allow_either_order_but_reject_wrong_fused_scores():
    branches=[[dict(id='a',score=2),dict(id='b',score=2)]]
    actual=[dict(id='b',score=1/60),dict(id='a',score=1/61)]
    assert check_rrf(branches,actual,60,2)['tie_bounded_score_checks']==2
    actual[0]['score']=.5
    with pytest.raises(AssertionError):check_rrf(branches,actual,60,2)


def test_tied_cutoff_does_not_allow_omitting_a_strictly_better_result():
    branches=[[dict(id='a',score=3),dict(id='b',score=2),dict(id='c',score=2),dict(id='d',score=1)]]
    assert check_rrf(branches,[dict(id='a',score=1/60),dict(id='c',score=1/61)],60,2)
    with pytest.raises(AssertionError):
        check_rrf(branches,[dict(id='b',score=1/61),dict(id='c',score=1/61)],60,2)
