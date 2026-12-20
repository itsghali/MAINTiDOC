"""CPU-only guards for generic retrieval context prioritization."""

from types import SimpleNamespace

from maintidoc.assistant.context_packing import identity_only_fragment, prioritize_informative


def _pair(text, *, kind="paragraph", score=1.0):
    return SimpleNamespace(payload={"text": text, "element_type": kind}), score


def test_identity_labels_do_not_fill_all_five_context_slots():
    question = "Which operating pressure applies to RX-42?"
    ranked = [
        _pair("Equipment ID\nRX-42"),
        _pair("RX-42 / Operations Manual"),
        _pair("Equipment\nRX-42"),
        _pair("RX-42 pressure table"),
        _pair("RX-42"),
        _pair("Operating pressure: 8 bar for RX-42."),
    ]
    ordered = prioritize_informative(ranked, question)
    assert [pair[0].payload["text"] for pair in ordered[:2]] == [
        "Operating pressure: 8 bar for RX-42.", "Equipment ID\nRX-42"
    ]
    assert sorted(map(id, ordered)) == sorted(map(id, ranked))


def test_short_facts_negations_tables_and_unrelated_fragments_stay_eligible():
    question = "What pressure applies to RX-42?"
    for text, kind in [
        ("No pressure is prescribed for RX-42", "paragraph"),
        ("RX-42 | pressure | 8 bar", "table"),
        ("RX-42: pressure 8 bar", "paragraph"),
        ("8 bar for RX-42", "paragraph"),
        ("Controller AX-11", "paragraph"),
    ]:
        assert not identity_only_fragment({"text": text, "element_type": kind}, question)


def test_only_sparse_candidates_are_not_discarded_or_reordered():
    question = "Which pressure applies to RX-42?"
    ranked = [_pair("Equipment ID RX-42"), _pair("RX-42")]
    assert prioritize_informative(ranked, question) == ranked


def test_candidate_mode_context_can_reach_a_fact_after_identity_prefix():
    from maintidoc.assistant.corpus import choose_text

    question = "What pressure applies to RX-42?"
    labels = [
        "Equipment ID\nRX-42", "RX-42 / Operations Manual",
        "Equipment\nRX-42", "Document RX-42", "RX-42",
    ]
    ranked = []
    for i, label in enumerate(labels, 1):
        record = SimpleNamespace(
            id=str(i),
            payload={"text": label, "element_type": "paragraph", "document_id": "doc",
                     "version": "v1", "generation_id": "gen", "page": i},
        )
        ranked.append((record, 1.0 - i * .05))
    fact = SimpleNamespace(
        id="fact",
        payload={"text": "RX-42 | operating pressure | 8 bar", "element_type": "table",
                 "document_id": "doc", "version": "v1", "generation_id": "gen", "page": 6},
    )
    ranked.append((fact, .7))
    assert fact not in [record for record, _ in choose_text(ranked, 3)]
    reordered = prioritize_informative(ranked, question)
    assert fact in [record for record, _ in choose_text(reordered, 3)]
