"""P02c (CHG-0472): opt-in rerank depth of the generic 'bounded_neural_ranking' route.

Cause table CHG-0470: 3 gold passages fused at ranks 7, 12 and 128 were cut by the
6-slot normal route. ``MAINTIDOC_GENERIC_NORMAL_DEPTH`` (6 default, 12 or 24) widens
that route only; fast, narrow and deep routes keep their bounds.
"""
import pytest

from maintidoc.assistant import documentary_profile as dp
from maintidoc.assistant import generic_ranking
from maintidoc.assistant.generic_ranking import plan
from maintidoc.ingestion.model import IngestionError
from test_generic_ranking import corpus_fixture

ROWS = ([('Filter cartridge reference list.', 0.95),
         ('Cartridge filter replacement interval six months.', 0.60)]
        + [(f'Unrelated paragraph number {i} about cartridge storage.', 0.5 - i * 0.01) for i in range(30)])
QUESTION = 'cartridge replacement interval'


def test_normal_route_depth_default_is_unchanged(monkeypatch):
    monkeypatch.delenv(generic_ranking.NORMAL_DEPTH_VARIABLE, raising=False)
    ordered, depth, reason = plan(QUESTION, *corpus_fixture([ROWS]))
    assert (depth, reason) == (6, 'bounded_neural_ranking')
    assert len(ordered) == len(ROWS)


@pytest.mark.parametrize('value', ['12', '24'])
def test_normal_route_depth_flag_widens_only_that_route(monkeypatch, value):
    monkeypatch.setenv(generic_ranking.NORMAL_DEPTH_VARIABLE, value)
    ordered, depth, reason = plan(QUESTION, *corpus_fixture([ROWS]))
    assert (depth, reason) == (int(value), 'bounded_neural_ranking')
    # Same full ranking: the flag changes the neural prefix only.
    monkeypatch.delenv(generic_ranking.NORMAL_DEPTH_VARIABLE)
    assert plan(QUESTION, *corpus_fixture([ROWS]))[0] == ordered


def test_normal_route_depth_bounded_by_pool(monkeypatch):
    monkeypatch.setenv(generic_ranking.NORMAL_DEPTH_VARIABLE, '24')
    rows = ROWS[:9]
    assert plan(QUESTION, *corpus_fixture([rows]))[1] <= len(rows)


def test_other_routes_ignore_the_flag(monkeypatch):
    args = corpus_fixture([
        [('Equipment identification GX-42.', 0.71), ('Service schedule every month.', 0.35)],
        [('GX-42 operating pressure limit: 12 bar.', 0.89), ('Warranty is one year.', 0.20)],
    ])
    monkeypatch.setenv(generic_ranking.NORMAL_DEPTH_VARIABLE, '24')
    assert plan('GX-42 operating pressure limit', *args)[1:] == (0, 'independent_heads_full_coverage')


@pytest.mark.parametrize('value', ['0', '5', '7', '40', 'x'])
def test_invalid_normal_depth_refused(value):
    with pytest.raises(IngestionError):
        generic_ranking.normal_depth({generic_ranking.NORMAL_DEPTH_VARIABLE: value})


def test_profile_fingerprints_the_flag_only_when_set(tmp_path):
    base = {"MAINTIDOC_MODEL_ROOT": str(tmp_path), "MAINTIDOC_DOCUMENTARY_PROFILE": "generic-comparison"}
    off = dp.resolve_documentary_profile(dict(base))
    on = dp.resolve_documentary_profile(dict(base, MAINTIDOC_GENERIC_NORMAL_DEPTH="24"))
    assert "MAINTIDOC_GENERIC_NORMAL_DEPTH" not in dict(off.values)
    assert dict(on.values)["MAINTIDOC_GENERIC_NORMAL_DEPTH"] == "24"
    assert on.fingerprint != off.fingerprint
    with pytest.raises(ValueError):
        dp.resolve_documentary_profile(dict(base, MAINTIDOC_GENERIC_NORMAL_DEPTH="7"))
    env = {"MAINTIDOC_GENERIC_NORMAL_DEPTH": "24"}
    off.apply(env)
    assert "MAINTIDOC_GENERIC_NORMAL_DEPTH" not in env
