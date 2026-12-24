"""R7 regression tests: grounded generation, completeness, semantic verification, policy A-H."""
from copy import deepcopy
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/phase1"))

import assistant_service as app
from maintidoc.assistant.budget import Budget, scope
from maintidoc.assistant.calculations import evaluate
from maintidoc.assistant.grounding import (
    CONFLICT,
    MAX_CLAIMS,
    MORE_CONTEXT_REQUIRED,
    NO_DOCUMENTED_FACT,
    OUT_OF_ROLE,
    Answer,
    decision_category,
    safe_response,
    validate_answer,
)
from maintidoc.assistant.semantic_grounding import (
    check_answer_semantics,
    parse_component_lookup,
    recovery_hint_for,
    separated_dimensions,
)
from maintidoc.ingestion.model import IngestionError, digest


def _ev(eid, page, text, *, doc="doc-a", version="v1"):
    return {
        "evidence_id": eid,
        "kind": "text",
        "element_id": f"p{page}-{eid}",
        "point_id": f"pt-{eid}",
        "vector_sha256": digest(f"v-{eid}".encode()),
        "page": page,
        "document_id": doc,
        "version": version,
        "text": text,
        "reranker_score": 0.9,
        "source_sha256": digest(doc.encode()),
        "generation_id": f"g-{doc}",
        "index_id": f"i-{doc}",
        "text_sha256": digest(text.encode()),
    }


def _ans(claims, decision="answer", clarification=""):
    return {
        "decision": decision,
        "claims": claims,
        "observations": [],
        "hypotheses": [],
        "clarification": clarification,
        "photo_status": "not_provided",
    }


def _critique(supported, *, contradiction=False, outside=False, coverage="complete"):
    return {
        "supported": list(supported),
        "contradiction": contradiction,
        "observations_supported": [],
        "hypotheses_safe": [],
        "outside_documentary_role": outside,
        "photo_status": "not_provided",
        "answer_coverage": coverage,
        "clarification_detail": "",
    }


# --- Section 4: Schema completeness (>3 claims, bounded MAX_CLAIMS=12) ---

def test_schema_and_pydantic_support_more_than_three_claims_bounded():
    assert MAX_CLAIMS == 12
    items = [_ev(f"S{i}", i, f"Step {i}: verify parameter alpha-{i} before proceeding.") for i in range(1, 6)]
    claims = [
        {"statement": f"Étape {i} : vérifier le paramètre alpha-{i}.", "source_id": f"S{i}", "quote": items[i - 1]["text"]}
        for i in range(1, 6)
    ]
    ans = _ans(claims)
    assert Answer.model_validate(ans)
    assert validate_answer(ans, items, generic_documentary=True) == ans
    wire = app.schema(items, False)
    assert wire["properties"]["claims"]["maxItems"] == MAX_CLAIMS

    # Exceeding bound MUST still be rejected.
    too_many = _ans([claims[0]] * (MAX_CLAIMS + 1))
    with pytest.raises(IngestionError, match="INVALID_RESPONSE"):
        validate_answer(too_many, items, generic_documentary=True)


def test_calculations_operand_index_matches_expanded_claims():
    ev = [
        _ev("S1", 1, "Minimum limit is 10 V DC."),
        _ev("S2", 2, "Parameter B is nominal."),
        _ev("S3", 3, "Parameter C is nominal."),
        _ev("S4", 4, "Maximum limit is 30 V DC."),
    ]
    claims = [
        {"statement": "Min is 10 V DC.", "source_id": "S1", "quote": ev[0]["text"]},
        {"statement": "Parameter B is nominal.", "source_id": "S2", "quote": ev[1]["text"]},
        {"statement": "Parameter C is nominal.", "source_id": "S3", "quote": ev[2]["text"]},
        {"statement": "Max is 30 V DC.", "source_id": "S4", "quote": ev[3]["text"]},
    ]
    result = evaluate(
        {"operation": "difference", "operands": [{"claim": 3, "literal": "30 V"}, {"claim": 0, "literal": "10 V"}]},
        claims,
        normalize=lambda s: " ".join(s.split()),
    )
    assert result["value"] == "20"


def test_adaptive_generation_predict_budget_keeps_simple_questions_concise():
    simple_ev = [_ev("S1", 2, "Input supply is 24 V DC nominal.")]
    assert app.generation_predict_budget("Quelle est la tension nominale ?", simple_ev) == 1100

    table_ev = [_ev("S1", 5, "Code | State | Meaning\nA1 | Amber | Low flow\nA2 | Amber | Sensor drift\nA3 | Red | Fault")]
    assert app.generation_predict_budget("Causes possibles voyant ambre ?", table_ev) == 1600


# --- Section 5: Generic semantic grounding (no hardcoded manual names/numbers) ---

def test_component_lookup_rejects_neighboring_component_even_with_verbatim_quote():
    # Generic layout mirroring R6 Q02/Q13 live failures.
    quote = (
        "13\n54008\nExhalation housing cover\n"
        "14\n54003\nGasket\n"
        "16\n770016\nCartridge connector\n"
        "17\n125477\nMolded latch"
    )
    ev = [_ev("S1", 18, quote)]

    wrong_valve = _ans([{"statement": "The part number for the Exhalation housing cover is 54008.", "source_id": "S1", "quote": quote}])
    sem_valve = check_answer_semantics("What is the part number for the 5400 exhalation valve?", wrong_valve, ev)
    assert not sem_valve.ok
    assert sem_valve.primary_category == "wrong_component"
    assert sem_valve.answer_relevance is False

    wrong_conn = _ans([{"statement": "The part number for the cartridge and filter holders is N750035.", "source_id": "S1",
                        "quote": "Part No.\nDescription\nCartridge and Filter Holders\nN750035\nAdapter"}])
    ev_conn = [_ev("S1", 18, wrong_conn["claims"][0]["quote"])]
    sem_conn = check_answer_semantics("What is the part number for the 5400 cartridge connector?", wrong_conn, ev_conn)
    assert not sem_conn.ok
    assert sem_conn.primary_category == "wrong_component"

    # Correct French answer over English verbatim quote MUST pass!
    correct_fr = _ans([{"statement": "La référence du connecteur de cartouche est 770016.", "source_id": "S1", "quote": quote}])
    sem_ok = check_answer_semantics("Quelle est la référence du connecteur de cartouche ?", correct_fr, ev)
    assert sem_ok.ok
    assert sem_ok.answer_relevance is True


def test_neighboring_paragraph_reference_cannot_be_assigned_to_other_component():
    # Generic layout mirroring the Honeywell 770016 vs 805003 O-ring regression.
    prose = (
        "The cartridge connector assembly uses reference 770016 for mounting.\n"
        "Replace the sealing O-ring using reference 805003 if worn."
    )
    ev = [_ev("S1", 12, prose)]

    swapped = _ans([{"statement": "La référence du connecteur de cartouche est 805003.", "source_id": "S1", "quote": prose}])
    sem_bad = check_answer_semantics("Quelle est la référence du connecteur de cartouche ?", swapped, ev)
    assert not sem_bad.ok
    assert sem_bad.primary_category in {"wrong_component", "reference_binding_mismatch"}

    # Even WITHOUT component-lookup phrasing, generic reference binding rejects cross-sentence swaps.
    sem_generic = check_answer_semantics("Explique le montage du connecteur de cartouche.", swapped, ev)
    assert not sem_generic.ok
    assert sem_generic.primary_category == "reference_binding_mismatch"

    right = _ans([{"statement": "La référence du connecteur de cartouche est 770016.", "source_id": "S1", "quote": prose}])
    assert check_answer_semantics("Quelle est la référence du connecteur de cartouche ?", right, ev).ok


def test_numeric_range_and_unit_mismatch_blocked():
    ev = [_ev("S1", 24, "Operating supply range is 18 to 32 V DC nominal.")]
    bad_unit = _ans([{"statement": "La plage est de 18 à 32 mV.", "source_id": "S1", "quote": ev[0]["text"]}])
    sem_unit = check_answer_semantics("Quelle est la plage d'alimentation ?", bad_unit, ev)
    assert not sem_unit.ok
    assert sem_unit.primary_category == "numeric_unit_mismatch"

    swapped_bounds = _ans([{"statement": "La plage est de 32 à 18 V DC.", "source_id": "S1", "quote": ev[0]["text"]}])
    sem_bounds = check_answer_semantics("Quelle est la plage d'alimentation ?", swapped_bounds, ev)
    assert not sem_bounds.ok
    assert sem_bounds.primary_category == "numeric_unit_mismatch"

    good_fr = _ans([{"statement": "La plage d'alimentation électrique est de 18 à 32 V DC.", "source_id": "S1", "quote": ev[0]["text"]}])
    assert check_answer_semantics("Quelle est la plage d'alimentation ?", good_fr, ev).ok


def test_table_row_mismatch_blocked_while_same_row_passes():
    table = (
        "Code | State | Meaning\n"
        "E-101 | Amber | Low pump pressure\n"
        "E-102 | Amber | Filter clogged\n"
        "E-103 | Red | Motor overheat"
    )
    ev = [_ev("S1", 5, table)]

    cross_row = _ans([{"statement": "Le code E-101 indique un moteur en surchauffe (overheat).", "source_id": "S1", "quote": table}])
    sem_bad = check_answer_semantics("Que signifie E-101 ?", cross_row, ev)
    assert not sem_bad.ok
    assert sem_bad.primary_category == "table_row_mismatch"

    same_row = _ans([{"statement": "Le code E-102 (ambre) correspond à un filtre colmaté (filter clogged).", "source_id": "S1", "quote": table}])
    assert check_answer_semantics("Que signifie E-102 ?", same_row, ev).ok


def test_documented_absence_vs_silence_distinguished():
    explicit_ev = [_ev("S1", 2, "Configuration RAID | Non spécifié / aucune configuration imposée")]
    ans_absent = _ans([{"statement": "Le manuel ne spécifie pas de niveau RAID particulier.", "source_id": "S1", "quote": explicit_ev[0]["text"]}])
    assert check_answer_semantics("niveau de raid ?", ans_absent, explicit_ev).ok
    assert decision_category(ans_absent) == "documented_absence"

    silent_ev = [_ev("S1", 2, "Operating temperature: 0 to 50 °C. Chassis height: 2U.")]
    fake_absent = _ans([{"statement": "Le manuel ne spécifie pas le niveau RAID.", "source_id": "S1", "quote": silent_ev[0]["text"]}])
    sem_fake = check_answer_semantics("niveau de raid ?", fake_absent, silent_ev)
    assert not sem_fake.ok
    assert sem_fake.primary_category == "unsupported_absence"


def test_parse_component_lookup_supports_french_and_english():
    assert parse_component_lookup("What is the part number for the 5400 exhalation valve?") == (("exhalation", "valve"), ("5400",))
    assert parse_component_lookup("Quelle est la référence du connecteur de cartouche ?") == (("connecteur", "de", "cartouche"), ())
    assert parse_component_lookup("Quel est le numéro de pièce de la soupape d'exhalation du 5400 ?") is not None
    assert parse_component_lookup("Compare the valve and the gasket") is None


# --- Section 3 & 6: Decision categories A-H, separated dimensions & critic enforcement ---

def test_decision_categories_cover_all_eight_policy_cases():
    claim = {"statement": "La plage est 18–32 V DC.", "source_id": "S1", "quote": "Supply 18 to 32 V DC."}
    assert decision_category(_ans([claim]), _critique([True], coverage="complete")) == "direct_answer"
    assert decision_category(
        _ans([{"statement": "Le document ne spécifie pas de niveau RAID.", "source_id": "S1", "quote": "Non spécifié"}]),
        _critique([True], coverage="complete"),
    ) == "documented_absence"
    assert decision_category(
        _ans([claim], decision="clarify", clarification=MORE_CONTEXT_REQUIRED),
        _critique([True], coverage="ambiguous"),
    ) == "documented_alternatives"
    assert decision_category(safe_response(MORE_CONTEXT_REQUIRED)) == "ambiguous_request"
    assert decision_category(_ans([claim]), _critique([True], coverage="partial")) == "partial_evidence"
    assert decision_category(safe_response(NO_DOCUMENTED_FACT)) == "insufficient_evidence"
    assert decision_category(
        _ans([claim], decision="clarify", clarification=CONFLICT),
        _critique([True], contradiction=True),
    ) == "conflicting_evidence"
    assert decision_category(safe_response(OUT_OF_ROLE)) == "unsafe_out_of_scope"


def test_review_value_blocks_wrong_component_even_if_llm_critic_approves(monkeypatch):
    quote = "13\n54008\nExhalation housing cover\n16\n770016\nCartridge connector"
    ev = [_ev("S1", 18, quote)]
    wrong = _ans([{"statement": "The part number for the Exhalation housing cover is 54008.", "source_id": "S1", "quote": quote}])

    monkeypatch.setattr(app, "gpu_residency", lambda: [])
    monkeypatch.setattr(app, "timed_chat", lambda op, body: {
        "message": {"content": json.dumps(_critique([True], coverage="complete"))}
    })
    with scope(Budget(model=4)):
        with pytest.raises(IngestionError, match="UNSUPPORTED_CITATION"):
            app.review_value("What is the part number for the 5400 exhalation valve?", wrong, ev, [], 4096, False,
                             generic_documentary=True, check_completeness=True)


def test_review_value_preserves_valid_claim_and_records_recovery_telemetry(monkeypatch):
    quote = "13\n54008\nExhalation housing cover\n16\n770016\nCartridge connector"
    ev = [_ev("S1", 18, quote)]
    mixed = _ans([
        {"statement": "La référence du connecteur de cartouche est 770016.", "source_id": "S1", "quote": quote},
        {"statement": "La référence du connecteur de cartouche est 54008.", "source_id": "S1", "quote": quote},
    ])
    replies = iter([
        _critique([True, True], coverage="complete"),   # LLM critic misses bad 2nd claim; deterministic guard blocks it!
        _critique([True], coverage="complete"),         # Independent re-review verifies safe subset
    ])
    monkeypatch.setattr(app, "gpu_residency", lambda: [])
    monkeypatch.setattr(app, "timed_chat", lambda op, body: {"message": {"content": json.dumps(next(replies))}})
    with scope(Budget(model=4)):
        checked, meta = app.review_value("Quelle est la référence du connecteur de cartouche ?", mixed, ev, [], 4096, False,
                                         generic_documentary=True, check_completeness=True)
    assert checked["decision"] == "answer"
    assert len(checked["claims"]) == 1
    assert "770016" in checked["claims"][0]["statement"]
    assert meta["semantic_blocked_indices"] == [1]
    assert meta["recovery"]["attempted"] is True
    assert meta["recovery"]["strategy"] == "safe_supported_subset"
    assert meta["recovery"]["improved"] is True
    assert meta["dimensions"]["citation_existence"] is True
    assert meta["dimensions"]["semantic_support"] is True
    assert meta["dimensions"]["answer_relevance"] is True


def test_separated_dimensions_and_recovery_hints():
    ev = [_ev("S1", 2, "Operating supply 18 to 32 V DC.")]
    ans = _ans([{"statement": "Plage 18–32 V DC.", "source_id": "S1", "quote": ev[0]["text"]}])
    sem = check_answer_semantics("Plage d'alimentation ?", ans, ev)
    dims = separated_dimensions(answer=ans, critique=_critique([True], coverage="partial"), semantic=sem)
    assert set(dims) == {
        "citation_existence", "citation_accuracy", "semantic_support",
        "answer_relevance", "answer_completeness", "contradiction", "safety",
    }
    assert dims["answer_completeness"] == "partial"
    assert dims["semantic_support"] is True
    assert "MÊME ligne" in recovery_hint_for("reference_binding_mismatch")
    assert "AUTRE composant" in recovery_hint_for("wrong_component")


def test_prompts_enforce_french_cross_lingual_injection_defense_and_absence():
    prompts, _ = app.load_prompts()
    ans_prompt = prompts["answer_v1"]
    chk_prompt = prompts["evidence_check_v1"]
    assert "français" in ans_prompt.casefold()
    assert "anglais" in ans_prompt.casefold()
    assert "non fiables" in ans_prompt.casefold()
    assert "absence documentée" in ans_prompt.casefold()
    assert "traduction française fidèle" in chk_prompt.casefold()
    assert "absence" in chk_prompt.casefold()
    assert "composant voisin" in chk_prompt.casefold()
    assert "outside_documentary_role=true uniquement" in chk_prompt.casefold()
    assert "max de 3 claims" not in app.ANSWER_V1_CITATION_RULES


def test_table_header_unit_allows_bare_cell_number_and_blocks_wrong_unit():
    s1 = _ev("S1", 2, "Composant | Référence | Valeur (mm)")
    s2 = _ev("S2", 2, "Capot | HX-816 | 30")
    ok_ans = _ans([{"statement": "La largeur du capot HX-816 est de 30 mm.", "source_id": "S2", "quote": s2["text"]}])
    assert check_answer_semantics("Quelle est la largeur du capot HX-816 ?", ok_ans, [s1, s2]).ok

    bad_unit = _ans([{"statement": "La largeur du capot HX-816 est de 30 cm.", "source_id": "S2", "quote": s2["text"]}])
    sem_bad = check_answer_semantics("Quelle est la largeur du capot HX-816 ?", bad_unit, [s1, s2])
    assert not sem_bad.ok
    assert sem_bad.primary_category == "numeric_unit_mismatch"


def test_heading_only_quote_blocked_and_safe_subset_kept(monkeypatch):
    s1 = _ev("S1", 2, "Regles prealables")
    s2 = _ev("S2", 2, "Verifier l'identifiant de baie, les numeros de serie, le micrologiciel et les autorisations.")
    mixed = _ans([
        {"statement": "Il faut vérifier l'identifiant de baie, les numéros de série, le micrologiciel et les autorisations.", "source_id": "S1", "quote": s1["text"]},
        {"statement": "Il faut vérifier l'identifiant de baie, les numéros de série, le micrologiciel et les autorisations.", "source_id": "S2", "quote": s2["text"]},
    ])
    sem = check_answer_semantics("What information is required before modifying?", mixed, [s1, s2])
    assert not sem.ok
    assert sem.primary_category == "heading_only_quote"

    replies = iter([_critique([True, True], coverage="complete"), _critique([True], coverage="complete")])
    monkeypatch.setattr(app, "gpu_residency", lambda: [])
    monkeypatch.setattr(app, "timed_chat", lambda op, body: {"message": {"content": json.dumps(next(replies))}})
    with scope(Budget(model=4)):
        checked, meta = app.review_value("What information is required?", mixed, [s1, s2], [], 4096, False,
                                         generic_documentary=True, check_completeness=True)
    assert [c["source_id"] for c in checked["claims"]] == ["S2"]
    assert meta["semantic_blocked_indices"] == [0]
    assert meta["recovery"]["strategy"] == "safe_supported_subset"


def test_incomplete_numbered_procedure_flagged_as_partial():
    ev = [
        _ev("S1", 3, "1. Identifier le serveur et le volume affecte."),
        _ev("S2", 3, "2. Consulter les journaux et l'etat des chemins. 3."),
        _ev("S3", 3, "Verifier les ports FC et les deux switches. 4. Comparer les WWPN."),
        _ev("S4", 3, "5. Ne rien modifier avant validation."),
    ]
    partial_ans = _ans([{"statement": "Identifier le serveur et le volume affecté.", "source_id": "S1", "quote": ev[0]["text"]}])
    sem = check_answer_semantics("What checks are listed for this procedure?", partial_ans, ev)
    assert any(i.category == "incomplete_list" and not i.blocking for i in sem.issues)


def test_complementary_same_page_attribute_survives_low_rerank_score():
    from types import SimpleNamespace
    from maintidoc.assistant.context import choose_generic_text
    from maintidoc.assistant.query_intent import understand

    def rec(eid, page, text):
        return SimpleNamespace(id=eid, payload=dict(
            element_id=eid, document_id="doc-a", version="v1", generation_id="g1",
            page=page, element_type="paragraph", text=text,
        ))

    intro = rec("e1", 2, "The X-900 storage unit has dual controllers A and B.")
    spec = rec("e2", 2, "Data protection | Protected disk group; RAID level not specified")
    q = "What is the RAID level of X-900?"
    chosen = choose_generic_text([(intro, 0.048), (spec, 0.0005)], q, understand(q), pages=5)
    assert [r.id for r, _ in chosen] == ["e1", "e2"]


def test_query_intent_extracts_status_phrases_and_indicator_questions():
    from maintidoc.assistant.query_intent import understand

    i1 = understand("Pourquoi l'appareil X-100 affiche-t-il Sensor Failed ?")
    assert "Sensor Failed" in i1.identifiers
    assert i1.extended is True

    i2 = understand("Que peut indiquer un voyant orange sur le contrôleur ?")
    assert i2.kind == "possible_causes"
    assert i2.extended is True


def test_question_list_tables_do_not_displace_factual_tables():
    from types import SimpleNamespace
    from maintidoc.assistant.context import choose_generic_text, matching_table_group
    from maintidoc.assistant.query_intent import understand

    def rec(eid, page, text):
        return SimpleNamespace(id=eid, payload=dict(
            element_id=eid, document_id="doc-a", version="v1", generation_id="g1",
            page=page, element_type="paragraph", text=text,
            table_series_id="t1", table_parent_id="p1", table_row=2,
        ))

    qrow = rec("q1", 7, "Q06 | Does the amber light confirm a fault? | Section 4")
    alarm = rec("a1", 5, "AL-01 | Amber | Degraded path | Check DIAG-01")
    q = "What can an amber light indicate?"
    chosen = choose_generic_text([(qrow, 0.53), (alarm, 0.31)], q, understand(q), pages=5)
    assert chosen[0][0].id == "a1"

    faq_rows = [
        dict(element_id="h", document_id="doc-a", version="v1", generation_id="g1", page=7,
             element_type="paragraph", table_series_id="t1", table_parent_id="p1", table_row=1,
             text="ID | Question | Source", cells=["ID", "Question", "Source"],
             table_header=["ID", "Question", "Source"]),
        dict(element_id="q1", document_id="doc-a", version="v1", generation_id="g1", page=7,
             element_type="paragraph", table_series_id="t1", table_parent_id="p1", table_row=2,
             text="Q06 | Does the amber light confirm a fault? | Section 4"),
        dict(element_id="q2", document_id="doc-a", version="v1", generation_id="g1", page=7,
             element_type="paragraph", table_series_id="t1", table_parent_id="p1", table_row=3,
             text="Q07 | What should be checked before a ticket? | PROC-01"),
    ]
    assert matching_table_group(qrow, lambda: faq_rows, q) == []



