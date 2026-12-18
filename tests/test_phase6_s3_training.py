import json
from pathlib import Path
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "phase6"))


@pytest.mark.requires_local_assets(kind="phase6_data")
def test_authorization_is_bound_to_honeywell_pdf():
    authorization = json.loads((ROOT / "data/phase6/s3/training-authorization.json").read_text(encoding="utf-8"))
    opening = json.loads((ROOT / "data/phase6/s3/opening-approval.json").read_text(encoding="utf-8"))

    assert authorization["status"] == "CONFIRMED"
    assert authorization["authorized_use"] == "TRAINING"
    assert authorization["authorized_source"]["source_id"] == "honeywell_rev_a"
    assert authorization["authorized_source"]["sha256"] == "eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391"
    assert opening["adaptation_source_use_confirmed"] is True


@pytest.mark.requires_local_assets(kind="phase6_data")
def test_frozen_dataset_assignments_keep_series_3000_out_of_training():
    manifest = json.loads((ROOT / "data/phase6/s2/dataset-v2/manifest.json").read_text(encoding="utf-8"))

    assert manifest["split_by_source"]["honeywell_rev_a"] == "train"
    assert manifest["split_by_source"]["searchline_fr"] == "validation"
    assert manifest["split_by_source"]["series_3000"] == "test"
    assert manifest["verified_triplets"] == 800
    assert manifest["target_triplets"]["min"] == 800


@pytest.mark.requires_local_assets(kind="phase6_data")
def test_archived_candidate_ceiling_and_honeywell_labels():
    from s3_data import audit

    result = audit()
    assert result["candidate_recall"]["test"]["recall"]["union_of_top10"] == pytest.approx(36 / 71)
    assert len(result["candidate_recall"]["test"]["no_relevant_in_union"]) == 35
    assert result["training"]["exact_duplicates"] == 0
    assert result["training"]["catalogue_label_mismatches"] == []
    assert result["training"]["archived_score_gap"]["covered"] == 122


def test_mining_selects_highest_scoring_judged_negative_per_question(monkeypatch):
    import train_s3_reranker as train

    qrels = {"positive": 2, "easy": 0, "hard": 0}
    cases = [{"id": "example", "inputs": {"question": "q"}, "outputs": {"relevance": qrels}}]
    rows = [{"id": negative, "question": "q", "positive_id": "positive", "negative_id": negative}
            for negative in ("easy", "hard")]

    def score(_model, _tokenizer, inputs, _length, _batch, _device):
        assert set(inputs[0]["ids"]) == set(qrels)
        return {"example": {"scores": {"positive": 2.0, "easy": -4.0, "hard": 1.5}}}

    monkeypatch.setattr(train, "score_rows", score)
    selection = train.mine(rows, cases, {"positive": "P", "easy": "E", "hard": "H", "other": "unjudged"},
                           None, None, {"max_length": 512, "negatives_per_question": 1}, None)
    assert selection == [{"id": "hard", "question": "q", "positive": "P", "negative": "H", "base_margin": 0.5}]


def test_ranking_diagnostics_distinguish_score_shift_from_relevant_rank_change():
    from evaluate_s3_reranker import rank_comparison

    cases = [{"id": "q", "outputs": {"relevance": {"positive": 2, "negative": 0}}}]
    original = {"q": {"ranking": ["positive", "negative"], "scores": {"positive": 3.0, "negative": 0.0}}}
    adapted = {"q": {"ranking": ["positive", "negative"], "scores": {"positive": 4.0, "negative": 1.0}}}
    result = rank_comparison(cases, original, adapted)
    assert result["mean_absolute_score_change"] == 1.0
    assert result["queries_with_changed_ranking"] == 0
    adapted["q"] = {"ranking": ["negative", "positive"], "scores": {"positive": 1.0, "negative": 4.0}}
    assert rank_comparison(cases, original, adapted)["queries_with_changed_relevant_rank"] == 1
    adapted["q"]["scores"]["unpaired"] = 0.0
    with pytest.raises(ValueError, match="Non-identical candidate lists"):
        rank_comparison(cases, original, adapted)


def test_mrr_at_10_excludes_relevant_candidate_at_rank_eleven():
    from s3_data import mrr_at_10

    cases = [{"id": "q", "outputs": {"relevance": {"11": 2}}}]
    predictions = {"q": {"ranking": [str(rank) for rank in range(1, 12)]}}
    assert mrr_at_10(cases, predictions) == 0.0
