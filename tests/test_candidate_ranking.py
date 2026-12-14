"""Isolated regression for the opt-in retrieval candidate primitives."""

from types import SimpleNamespace

import pytest

from maintidoc.assistant.candidate_ranking import (
    bilingual_expansions, channel_preserving_order, discovery_pool, documentary_focus, focused_candidates,
    lexical_tokens, rerank_prefix, route_question, weighted_rrf,
)


def test_fusion_weights_ties_and_duplicates():
    channels = {"dense": ["z", "z", "x"], "lexical": ["x", "z", "a"]}
    assert weighted_rrf(channels, {"dense": 1, "lexical": 2}) == ["x", "z", "a"]
    assert weighted_rrf({"x": ["z"], "y": ["a"]}, {"x": 1, "y": 1}) == ["a", "z"]


def test_prefix_scores_identical_input_once_retains_candidate_identity_and_tail():
    expected = ["b", "a", "c", "d", "e"]
    ranking = ["a", "b", "c", "d", "e"]
    texts = {"a": "same", "b": "different", "c": "same"}

    def score(batch):
        assert batch == ["same", "different"]
        return [0.0, 1.0]

    assert rerank_prefix(ranking, texts, score, limit=3) == expected
    assert discovery_pool(expected, ["e", "f", "b", "g"]) == expected + ["f", "g"]


@pytest.mark.parametrize("scores", [[], [float("inf")], [float("nan")]])
def test_bad_scores_are_rejected(scores):
    with pytest.raises(ValueError):
        rerank_prefix(["x"], {"x": "text"}, lambda _: scores)


@pytest.mark.parametrize(("question", "expected"), [
    ("Quel composant correspond à la référence XR5-076 ?", "catalogue"),
    ("Which part matches XR5-076 for Unit Eagle?", "catalogue"),
    ("Which part matches XR5-076 for Unit Wolf?", "fallback"),
    ("Which part matches XR5-076 or YM9/23 for Unit Eagle?", "fallback"),
    ("What does part number XR5-077 identify?", "fallback"),
    ("What does part number CT9:401 identify?", "fallback"),
    ("How is Unit Eagle installed?", "general"),
    ("Compare Unit Wolf and Unit Eagle.", "fallback"),
    ("How is this installed?", "fallback"),
])
def test_route_uses_only_authorized_scope(question, expected):
    references = {"xr5-076": {"eagle"}, "ym9/23": {"wolf"}, "ct9:401": {"wolf", "eagle"}}
    aliases = {"Unit Eagle": {"eagle"}, "Unit Wolf": {"wolf"}}
    assert route_question(question, references, aliases) == expected
    assert route_question(question, references, aliases, visual=True) == "visual"


def test_bilingual_full_phrases_and_reference_preservation():
    assert lexical_tokens("Série 3000 : 02104-N-4061, EN50270:2006.") == (
        "serie", "3000", "02104-n-4061", "en50270:2006",
    )
    assert bilingual_expansions("Source de courant et joint torique ?") == ["current source", "o-ring"]
    assert bilingual_expansions("Current sink on the long-range transmitter?") == ["puits de courant"]
    assert bilingual_expansions("Which o-ring and collecting cone?") == ["joint torique", "cone collecteur"]
    assert bilingual_expansions("Un courant électrique") == []
    assert bilingual_expansions("Norme et garantie", limit=1) == ["standard"]


def test_bilingual_parts_list_and_lens_expand_for_catalogue_queries():
    question = 'Quelle est la référence de la lentille dans la nomenclature du masque 5400 Honeywell ?'
    assert bilingual_expansions(question) == ['lens', 'parts list']
    assert bilingual_expansions(question, expanded=False) == []
    assert bilingual_expansions('Which lens is in the parts list?') == ['lentille', 'nomenclature']


def test_reference_focus_uses_the_question_scope_and_keeps_global_leaders():
    question = 'Quelle référence de la lentille pour le masque 5400 ?'
    focus = documentary_focus(question)
    assert focus == ('lens',)
    records = {'first': SimpleNamespace(payload={'text': 'Lens', 'page': 2,
                                                 'section_anchor': {'text': '7600'}}),
               'correct': SimpleNamespace(payload={'text': 'Lens', 'page': 4,
                                                   'section_anchor': {'text': 'Model 5400'}})}
    preferred = focused_candidates(question, focus, [['first', 'correct']], records)
    assert preferred == ['correct', 'first']
    assert channel_preserving_order(['best', 'first', 'correct'], [], limit=2, preferred=preferred) == [
        'best', 'correct', 'first']
    assert documentary_focus('Quelle est la référence de la lentille ?') == ()


def test_bilingual_device_state_and_display_words_keep_their_meanings():
    question = "Le voyant clignote en mode de veille"
    assert bilingual_expansions(question, expanded=False) == []
    assert bilingual_expansions(question) == [
        "indicator", "flashes", "standby mode"
    ]
    assert bilingual_expansions("Acknowledgement in monitoring mode") == [
        "acquittement", "mode de surveillance"
    ]


def test_channel_shortlist_preserves_recall_and_global_tail():
    from maintidoc.assistant.candidate_ranking import channel_preserving_order

    ordered = [f"c{i}" for i in range(60)]
    channels = [[f"c{i}" for i in (1, 4, 39)],
                ["c0", "c12", "c35"],
                ["c2", "c15", "c36"],
                ["c3", "c17", "c37"]]
    result = channel_preserving_order(ordered, channels, limit=20)
    assert result[:8] == ordered[:8]
    assert "c39" in result[:20]
    assert len(result) == len(ordered) and set(result) == set(ordered)
    assert result[20:] == [cid for cid in ordered if cid not in result[:20]]
    assert channel_preserving_order(ordered, [], limit=20) == ordered
    assert channel_preserving_order(ordered, channels[::-1], limit=20) == result


def test_channel_shortlist_rejects_unverified_ids():
    from maintidoc.assistant.candidate_ranking import channel_preserving_order

    with pytest.raises(ValueError, match="unknown candidate"):
        channel_preserving_order(["a", "b"], [["unverified"]])
