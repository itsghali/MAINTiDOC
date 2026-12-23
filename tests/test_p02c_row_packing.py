"""P02c (CHG-0474): a restored table-row group never pushes the top scored seed out.

Cause table CHG-0470, q50-Q08: the gold row « 770017 Inhalation Valve » (p.19) was the
reranker's top passage (0.841), selected first; the restored row group of the second
seed's page (p.15, five rows) then filled all five text slots and the gold row was lost.
Flag ``MAINTIDOC_P02C_ROW_PACKING`` (default 0) reserves the top seed's slot.
"""
from types import SimpleNamespace

import pytest

from maintidoc.assistant.context import reserve_top_seed, row_packing_enabled


def rec(name, page):
    return SimpleNamespace(id=name, payload={'page': page})


def test_top_seed_kept_ahead_of_a_full_group():
    top = (rec('gold', 19), 0.84)
    group = [(rec(f'r{i}', 15), None) for i in range(5)]
    out = reserve_top_seed(group + [top], top, limit=5)
    assert out[0] is top and len(out) == 5
    assert [p[0].id for p in out[1:]] == ['r0', 'r1', 'r2', 'r3']


def test_top_seed_already_in_group_changes_nothing():
    group = [(rec(f'r{i}', 15), None) for i in range(5)]
    top = group[2]
    assert reserve_top_seed(group, top, limit=5) == group[:5]


def test_short_list_untouched_order_otherwise():
    top = (rec('gold', 19), 0.84)
    group = [(rec('r0', 15), None), (rec('r1', 15), None)]
    out = reserve_top_seed(group + [top], top, limit=5)
    assert [p[0].id for p in out] == ['r0', 'r1', 'gold']


def test_no_top_seed():
    group = [(rec('r0', 15), None)]
    assert reserve_top_seed(group, None, limit=5) == group


def test_flag(monkeypatch):
    monkeypatch.delenv('MAINTIDOC_P02C_ROW_PACKING', raising=False)
    assert row_packing_enabled() is False
    monkeypatch.setenv('MAINTIDOC_P02C_ROW_PACKING', '1')
    assert row_packing_enabled() is True
    monkeypatch.setenv('MAINTIDOC_P02C_ROW_PACKING', 'on')
    with pytest.raises(ValueError):
        row_packing_enabled()


def test_corpus_applies_it_only_under_the_flag():
    import inspect
    from maintidoc.assistant import corpus
    src = inspect.getsource(corpus)
    block = src[src.index('Restore a bounded header/row group'):src.index('top_chosen_score = max(')]
    assert 'row_packing_enabled()' in block and 'reserve_top_seed(' in block


# CHG-0475 (F3b): measured on corpus B, owner warm-4: the top seed was a weak title line
# (reranker 0.088) that the restored p.5 alarm rows rightly displaced. Only a seed the
# reranker judges relevant (score >= ROW_PACKING_MIN_SCORE) keeps its slot.

def test_weak_top_seed_is_not_reserved():
    from maintidoc.assistant.context import strong_top_seed
    weak = [(rec('title', 1), 0.088), (rec('r', 5), 0.01)]
    assert strong_top_seed(weak) is None


def test_strong_top_seed_is_reserved():
    from maintidoc.assistant.context import ROW_PACKING_MIN_SCORE, strong_top_seed
    strong = [(rec('gold', 19), 0.841), (rec('r', 15), 0.812)]
    assert strong_top_seed(strong) is strong[0]
    assert ROW_PACKING_MIN_SCORE == 0.5
    assert strong_top_seed([(rec('x', 1), None)]) is None
    assert strong_top_seed([]) is None


def test_corpus_uses_the_strong_seed_rule():
    import inspect
    from maintidoc.assistant import corpus
    src = inspect.getsource(corpus)
    block = src[src.index('Restore a bounded header/row group'):src.index('top_chosen_score = max(')]
    assert 'strong_top_seed(chosen)' in block
