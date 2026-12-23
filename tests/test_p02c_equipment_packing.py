"""P02c (CHG-0473): named-equipment scoping of the context packet (opt-in).

Cause table CHG-0470 (class c): for « SAN-LAB 2000 » questions (q50-Q18, owner warm-4)
compressor CB-200 and pump PA-100 passages took packet slots and the gold SAN p.5 rows,
reranked 5-6, were left out; the answer was then clarified by the equipment gate.
Owner decision CHG-0471: keep each named manual's passages (two or more named
equipment => all of them); nothing named => packing unchanged. The equipment gate
on the answer is untouched; scoping only removes passages of other equipment.
"""
from types import SimpleNamespace

import pytest

from maintidoc.assistant import equipment_consistency as ec
from test_p02b_equipment_consistency import CB200, CB200_SCHEMA, PA100, PA100_TABLE, SAN, SEARCHLINE, snapshot

SNAPS = [snapshot(s) for s in (SAN, CB200, CB200_SCHEMA, PA100, PA100_TABLE, SEARCHLINE)]


def ranked(*shas):
    return [(SimpleNamespace(id=f'{i}-{sha[:4]}', payload={'text': f'passage {i}', 'sha': sha}), 1.0 - i / 10)
            for i, sha in enumerate(shas)]


def sha_of(record):
    return record.payload['sha']


def shas(pairs):
    return [sha_of(r) for r, _ in pairs]


def test_single_named_equipment_keeps_only_its_unit():
    pairs = ranked(CB200, PA100, SAN, SAN, CB200_SCHEMA, SAN)
    out, diag = ec.scope_ranked('Quelles alarmes correspondent à un voyant orange sur le SAN-LAB 2000 ?',
                                pairs, SNAPS, sha_of)
    assert shas(out) == [SAN, SAN, SAN]
    assert diag['outcome'] == 'scoped' and diag['removed'] == 3
    # Order and scores of kept passages unchanged.
    assert [s for _, s in out] == [s for r, s in pairs if sha_of(r) == SAN]


def test_unit_includes_every_manual_of_the_equipment():
    pairs = ranked(SAN, PA100_TABLE, CB200, PA100)
    out, _ = ec.scope_ranked('What range does the PA-100 pressure row show?', pairs, SNAPS, sha_of)
    assert set(shas(out)) == {PA100, PA100_TABLE}


def test_two_named_equipment_keep_both_and_lead_each():
    pairs = ranked(PA100, PA100, PA100, SAN, CB200, PA100, CB200)
    out, diag = ec.scope_ranked('Compare le voyant orange du CB-200 et de la PA-100', pairs, SNAPS, sha_of)
    assert set(shas(out)) == {PA100, CB200}
    # The best passage of each named equipment leads the list.
    assert set(shas(out[:2])) == {PA100, CB200}
    assert diag['named_units'] == 2


def test_nothing_named_leaves_ranking_unchanged():
    pairs = ranked(CB200, SAN, PA100)
    out, diag = ec.scope_ranked('Quelle est la plage de pression ?', pairs, SNAPS, sha_of)
    assert out == pairs and diag['outcome'] == 'unnamed'


def test_named_equipment_without_candidates_leaves_ranking_unchanged():
    pairs = ranked(CB200, PA100)
    out, diag = ec.scope_ranked('SAN-LAB 2000 MPIO ?', pairs, SNAPS, sha_of)
    assert out == pairs and diag['outcome'] == 'no_named_candidate'


def test_unknown_source_is_removed_when_scoping():
    pairs = ranked(SAN, 'f' * 64, SAN)
    out, _ = ec.scope_ranked('SAN-LAB 2000 MPIO ?', pairs, SNAPS, sha_of)
    assert shas(out) == [SAN, SAN]


def test_single_source_corpus_is_untouched():
    pairs = ranked(SAN, SAN)
    out, diag = ec.scope_ranked('SAN-LAB 2000 ?', pairs, [snapshot(SAN)], sha_of)
    assert out == pairs and diag['outcome'] == 'not_corpus'


def test_flag_reader(monkeypatch):
    monkeypatch.delenv('MAINTIDOC_P02C_EQUIPMENT_PACKING', raising=False)
    assert ec.equipment_packing_enabled() is False
    monkeypatch.setenv('MAINTIDOC_P02C_EQUIPMENT_PACKING', '1')
    assert ec.equipment_packing_enabled() is True
    monkeypatch.setenv('MAINTIDOC_P02C_EQUIPMENT_PACKING', 'yes')
    with pytest.raises(ValueError):
        ec.equipment_packing_enabled()


def test_profile_fingerprints_packing_flags_only_when_set(tmp_path):
    from maintidoc.assistant import documentary_profile as dp
    base = {"MAINTIDOC_MODEL_ROOT": str(tmp_path), "MAINTIDOC_DOCUMENTARY_PROFILE": "generic-comparison"}
    off = dp.resolve_documentary_profile(dict(base))
    for key in ("MAINTIDOC_P02C_EQUIPMENT_PACKING", "MAINTIDOC_P02C_ROW_PACKING"):
        on = dp.resolve_documentary_profile(dict(base, **{key: "1"}))
        assert key not in dict(off.values) and dict(on.values)[key] == "1"
        assert on.fingerprint != off.fingerprint
        with pytest.raises(ValueError):
            dp.resolve_documentary_profile(dict(base, **{key: "2"}))
