"""Model-free regressions for explicit, scoped component lookup and wrong-part citations."""
from types import SimpleNamespace
import pytest
from maintidoc.assistant.candidate_ranking import channel_preserving_order, weighted_rrf
from maintidoc.assistant.component_lookup import (
    explicit_lookup, preferred_lookup, component_citation_supported,
)

QUESTION = 'What is the part number of the duct mounting kit for the Series 3000 MkII gas detector?'


def answer(statement, quote):
    return dict(decision='answer', claims=[dict(statement=statement, quote=quote)])


def test_same_component_not_merely_a_real_reference():
    good = answer('The duct mounting kit has part number S3KDMK.',
                  'The duct mounting kit (part number S3KDMK) can be used in ducts.')
    bad = answer('The pipe mounting bracket (duct mounting kit) has part number SPXCDMTBR.',
                 'An optional pipe mounting bracket (part number SPXCDMTBR) is available.')
    assert component_citation_supported(QUESTION, good)
    assert not component_citation_supported(QUESTION, bad)
    assert not component_citation_supported(QUESTION, answer('The reference is SPXCDMTBR.', bad['claims'][0]['quote']))
    assert component_citation_supported('How is the detector installed?', good)
    assert component_citation_supported(QUESTION, {'decision': 'clarify', 'claims': []})
    assert component_citation_supported(QUESTION, bad, has_photo=True)  # unchanged photo policy


def test_reverse_catalogue_label_is_accepted():
    assert component_citation_supported('What is the part number of the outer nut for the Alpha 700?',
        answer('The outer nut reference is EX70.', 'Nut, outer - reference EX70.'))


@pytest.mark.parametrize('question', [
    'What is the part number of the lens for the Alpha 700?',
    'What is the part number of the duct mounting kit?',
    'What is the part number of the duct mounting kit and pipe bracket for the Alpha 700?',
    'Compare the duct mounting kit for the Alpha 700 with the Beta 900.',
])
def test_other_requests_keep_existing_policy(question):
    assert explicit_lookup(question) is None


def fixture():
    channels = {f'i{i}': [f'{i}-{n:02d}' for n in range(16)] for i in range(4)}
    ids = weighted_rrf(channels, dict.fromkeys(channels, 1))
    records, owners = {}, {}
    for i, group in channels.items():
        for cid in group:
            records[cid] = SimpleNamespace(payload={'text': 'A technical passage about a different component.'})
            owners[cid] = {'job': {'index_id': i}, 'profile': {'title': i, 'description': 'Unrelated equipment'}}
    target = channels['i3'][2]
    for cid in channels['i3']:
        owners[cid]['profile']['description'] = 'Technical Manual Series 3000 MkII Gas Detector Warnings'
    records[target].payload['text'] = 'The duct mounting kit (part number S3KDMK) can be used in ducts.'
    # A confusing identical phrase in another manual must not displace the scoped one.
    records[channels['i0'][0]].payload['text'] = 'The duct mounting kit (part number DIFFERENT) is available.'
    return ids, records, owners, target


def test_four_manuals_preserve_rank_three_from_matching_manual():
    ids, records, owners, target = fixture()
    assert ids.index(target) == 11
    preferred, strong = preferred_lookup(QUESTION, ids, records, owners)
    assert target in strong and preferred[0] == target
    result = channel_preserving_order(ids, [], limit=10, preferred=preferred)
    assert target in result[:10]
    assert len(result) == len(ids) and set(result) == set(ids)
    assert result[:4] == ids[:4]


def test_ambiguous_profile_never_forces_selection():
    ids, records, owners, target = fixture()
    for cid in ids:
        owners[cid]['profile']['description'] = 'Series 3000 MkII Gas Detector'
    assert preferred_lookup(QUESTION, ids, records, owners) == ([], [])


def test_no_new_or_unowned_candidate_can_be_promoted():
    ids, records, owners, target = fixture()
    assert preferred_lookup(QUESTION, [cid for cid in ids if cid != target], records, owners)[1] == []
    assert preferred_lookup(QUESTION, ids, records, {}) == ([], [])
