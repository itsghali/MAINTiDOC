"""P7-S2 P02 residual correctness fixes (CHG-0411..0413).

Inputs reproduce the exact passages packed for the failing live turns
(r10-web-b-r1bcases ``owner-raid``; frozen R9 packets ``Q19_proc`` and
``O2p_orange``). Passages are from the fictitious SAN-LAB 2000 manual and the
authorized Searchline Excel manual.
"""
from maintidoc.assistant import semantic_grounding as sg

RAID_EVIDENCE = [
    dict(evidence_id="S1", kind="text", page=2, source_sha256="caec",
         text="Le SAN-LAB 2000 est une baie de stockage fictive a deux controleurs (A et B). Deux fabrics Fibre Channel"),
    dict(evidence_id="S2", kind="text", page=2, source_sha256="caec",
         text="independantes relient les hotes aux ports de la baie. Le stockage est expose sous forme de volumes"),
    dict(evidence_id="S3", kind="text", page=2, source_sha256="caec",
         text="Protection donnees | Groupe de disques protege ; details RAID non specifies"),
    dict(evidence_id="S4", kind="text", page=7, source_sha256="caec",
         text="INC-125 | 2026-10-20 | Volume VOL-DB | Capacite a 88 % ; analyse de tendance"),
]
ABSTAIN = dict(decision="abstain", claims=[], observations=[], hypotheses=[], clarification="",
               photo_status="not_provided")


def test_raid_short_query_rescued_from_explicit_absence_row():
    claims = sg.documented_absence_claims("niveau de raid san 2000 ?", ABSTAIN, RAID_EVIDENCE)
    assert len(claims) == 1
    claim = claims[0]
    assert claim["source_id"] == "S3"
    assert claim["quote"] in RAID_EVIDENCE[2]["text"]
    assert "raid" in sg.fold(claim["quote"])
    # The statement asserts a documented absence, recognized by the grounding checks.
    assert sg._ABSENCE_STATEMENT_RE.search(sg.fold(claim["statement"]))
    assert sg._ABSENCE_QUOTE_RE.search(sg.fold(claim["quote"]))


def test_rescue_value_turns_abstention_into_reviewable_answer():
    value, meta = sg.apply_documented_absence_rescue("niveau de raid san 2000 ?", ABSTAIN, RAID_EVIDENCE)
    assert value["decision"] == "answer" and value["clarification"] == ""
    assert len(value["claims"]) == 1 and meta == dict(applied=True, claims=1, source_ids=["S3"])
    assert ABSTAIN["claims"] == [] and ABSTAIN["decision"] == "abstain"  # input not mutated


def test_silence_is_not_documented_absence():
    silent = [dict(RAID_EVIDENCE[2], text="Protection donnees | Groupe de disques protege")]
    assert sg.documented_absence_claims("niveau de raid san 2000 ?", ABSTAIN, silent) == []


def test_absence_of_another_attribute_near_equipment_name_is_not_rescued():
    other = [dict(RAID_EVIDENCE[2], text="SAN-LAB 2000 : version du firmware non specifiee")]
    assert sg.documented_absence_claims("niveau de raid san 2000 ?", ABSTAIN, other) == []


def test_generic_word_alone_does_not_bind():
    other = [dict(RAID_EVIDENCE[2], text="Niveau sonore | non specifie")]
    assert sg.documented_absence_claims("niveau de raid san 2000 ?", ABSTAIN, other) == []


def test_unmatched_alphanumeric_identifier_blocks_rescue():
    pump = [dict(RAID_EVIDENCE[2], text="Reference de la pompe : non specifiee")]
    question = "Quelle est la référence exacte de la pompe hydraulique Z99-INCONNUE ?"
    assert sg.documented_absence_claims(question, ABSTAIN, pump) == []


Q19_QUESTION = "What checks are listed for a non-intrusive path loss investigation?"
Q19_EVIDENCE = [
    dict(evidence_id="S1", kind="text", page=3, source_sha256="caec",
         text="1. Identifier le serveur et le volume affecte. "),
    dict(evidence_id="S2", kind="text", page=3, source_sha256="caec",
         text="2. Consulter les journaux et l\u2019etat des chemins sur l\u2019hote. 3."),
    dict(evidence_id="S3", kind="text", page=3, source_sha256="caec",
         text="Verifier l\u2019etat des ports FC et des deux switches. 4. Comparer les WWPN et le zoning aux configurations"),
    dict(evidence_id="S4", kind="text", page=3, source_sha256="caec",
         text="approuvees. 5. Ne rien modifier avant validation de l\u2019equipe stockage/reseau."),
]
# Frozen R9 Qwen output for Q19_proc (gen-qwen.json): 1 of 5 steps.
Q19_ANSWER = dict(decision="answer", claims=[dict(
    statement="Identifier le serveur et le volume affect\u00e9.", source_id="S1",
    quote="1. Identifier le serveur et le volume affecte.")],
    observations=[], hypotheses=[], clarification="", photo_status="not_provided")


def test_q19_procedure_split_across_chunks_is_completed_extractively():
    assert sg.detect_incomplete_numbered_steps(Q19_QUESTION, Q19_ANSWER, Q19_EVIDENCE) == (1, 5)
    extra = sg.extractive_step_claims(Q19_QUESTION, Q19_ANSWER, Q19_EVIDENCE)
    by_id = {e["evidence_id"]: e["text"] for e in Q19_EVIDENCE}
    for claim in extra:
        assert claim["quote"] and claim["quote"] in by_id[claim["source_id"]]
        assert claim["quote"].strip() not in {"3.", "4.", "5."}
    joined = " ".join(c["quote"] for c in [*Q19_ANSWER["claims"], *extra])
    for fragment in ("Consulter les journaux", "Verifier l\u2019etat des ports FC", "Comparer les WWPN",
                     "approuvees", "Ne rien modifier avant validation"):
        assert fragment in joined
    labels = [c["statement"].split(":")[0] for c in extra]
    assert labels[0].startswith("Step 2") and any(label.startswith("Step 5") for label in labels)
    completed = dict(Q19_ANSWER, claims=[*Q19_ANSWER["claims"], *extra])
    assert sg.detect_incomplete_numbered_steps(Q19_QUESTION, completed, Q19_EVIDENCE) is None
    assert len(completed["claims"]) <= 12
    # R9 replay (CHG-0412): every completed answer must pass the wire schema and
    # quote validation, including a continuation fragment shorter than 12 characters.
    from maintidoc.assistant.grounding import DocumentaryAnswer
    DocumentaryAnswer.model_validate(completed)


def test_split_procedure_requires_one_contiguous_source_run():
    # A different page breaks the run: nothing is guessed across pages.
    broken = [*Q19_EVIDENCE[:2], dict(Q19_EVIDENCE[2], page=9), Q19_EVIDENCE[3]]
    assert sg.extractive_step_claims(Q19_QUESTION, Q19_ANSWER, broken) == []
    # Duplicate numbering inside the run is ambiguous.
    dup = [*Q19_EVIDENCE, dict(Q19_EVIDENCE[0], evidence_id="S5", text="2. Autre liste. ")]
    assert sg.extractive_step_claims(Q19_QUESTION, Q19_ANSWER, dup) == []


# Frozen R9 flow-qwen.json O2p_orange: retained subset (S2, S5) after the critic
# rejected the S4 claim; the second review's detail re-introduced S4 / TB1/2.
O2P_SUBSET = dict(decision="answer", claims=[
    dict(statement="Le document D1 identifie l'\u00e9quipement concern\u00e9 comme fictif.", source_id="S2",
         quote="Equipement | SAN-LAB 2000 (fictif)"),
    dict(statement="Le document D1 pr\u00e9cise que les significations des voyants dans ce simulateur sont "
                   "uniquement conventionnelles et ne doivent pas \u00eatre extrapol\u00e9es.", source_id="S5",
         quote="FIG-04 : signification uniquement conventionnelle dans le simulateur SAN-LAB 2000 ; ne pas extrapoler a")],
    observations=[], hypotheses=[], clarification="", photo_status="not_provided")
O2P_DETAIL = ("La source S2 et S5 indiquent que le SAN-LAB 2000 est un \u00e9quipement fictif dont les voyants "
              "sont conventionnels (S5), tandis que la source S4 d\u00e9finit une signification orange pour un "
              "autre mod\u00e8le (TB1/2). Le contexte ne permet pas de conclure.")
O2P_REVIEW = dict(supported=[True, True], observations_supported=[], hypotheses_safe=[], contradiction=False,
                  outside_documentary_role=False, photo_status="not_provided", answer_coverage="ambiguous",
                  clarification_detail=O2P_DETAIL)


def test_o2p_clarification_detail_drops_rejected_cross_document_binding():
    from maintidoc.assistant.grounding import apply_review
    checked = apply_review(O2P_SUBSET, O2P_REVIEW)
    assert checked["decision"] == "clarify" and len(checked["claims"]) == 2
    text = checked["clarification"]
    assert "TB1" not in text and "S4" not in text
    assert "conventionnels" in text  # the supported part of the detail is kept


def test_clarification_detail_sanitizer_keeps_supported_references():
    from maintidoc.assistant.grounding import sanitize_clarification_detail
    claims = O2P_SUBSET["claims"]
    assert sanitize_clarification_detail("Les sources S2 et S5 concernent le SAN-LAB 2000.", claims) == \
        "Les sources S2 et S5 concernent le SAN-LAB 2000."
    assert sanitize_clarification_detail("Le document D2 (TB1/2) donne une autre signification.", claims) == ""
    assert sanitize_clarification_detail("Pr\u00e9cise le code d'alarme affich\u00e9.", []) == \
        "Pr\u00e9cise le code d'alarme affich\u00e9."


def test_existing_claims_or_photo_or_two_documents_are_left_alone():
    answered = dict(ABSTAIN, decision="answer", claims=[dict(statement="x", source_id="S3", quote="details RAID")])
    assert sg.documented_absence_claims("niveau de raid san 2000 ?", answered, RAID_EVIDENCE) == []
    two_docs = [RAID_EVIDENCE[2], dict(RAID_EVIDENCE[2], evidence_id="S5", source_sha256="other",
                                         text="Configuration RAID non specifiee")]
    assert sg.documented_absence_claims("niveau de raid san 2000 ?", ABSTAIN, two_docs) == []
    image = [dict(RAID_EVIDENCE[2], kind="image")]
    assert sg.documented_absence_claims("niveau de raid san 2000 ?", ABSTAIN, image) == []
