from scripts.phase6.score_p6s4_qualification import frozen_set_result


def test_frozen_set_result_counts_failed_and_incomplete_cases():
    cases = [{"id": str(i)} for i in range(4)]
    rows = [dict(case, status="COMPLETE") for case in cases]
    rows[3]["status"] = "FAILED"
    supported = {"correct": True, "complete": True, "hallucinated": False}
    review = {"0": supported, "1": dict(supported, complete=False),
              "2": dict(supported, hallucinated=True)}

    result = frozen_set_result(cases, rows, review)
    assert result["strict_correctness"] == {"numerator": 1, "denominator": 4, "rate": 0.25}


def test_frozen_set_requires_full_single_arm_and_review():
    cases = [{"id": "A"}, {"id": "B"}]
    a = {"id": "A", "status": "COMPLETE"}
    b = {"id": "B", "status": "COMPLETE"}
    review = {"A": {"correct": True, "complete": True, "hallucinated": False}}

    subset = frozen_set_result(cases, [a], review)
    assert subset["missing_case_ids"] == ["B"]
    assert subset["strict_correctness"] is None
    pending = frozen_set_result(cases, [a, b], review)
    assert pending["pending_review_ids"] == ["B"]
    assert pending["strict_correctness"] is None
    repeated = frozen_set_result(cases, [a, b, dict(a, id="A-repeat", case_id="A")], review)
    assert repeated["single_arm"] is False
    assert repeated["strict_correctness"] is None
