from types import SimpleNamespace

import pytest

import assistant_service as assistant

from maintidoc.assistant import cpu_worker
from maintidoc.ingestion.model import IngestionError


def test_text_query_accepted():
    cpu_worker.validate_payload({
        "phase": "query",
        "question": "Find the part number."
    })


def test_text_rerank_accepted():
    cpu_worker.validate_payload({
        "phase": "rerank",
        "question": "Find the part number.",
        "texts": ["manual passage"]
    })


def test_cpu_rerank_batches_similar_lengths_and_restores_input_order():
    texts = ["four", "a", "medium", "bb", "to"]

    def predict(pairs, *, batch_size):
        assert batch_size == 4
        assert pairs == [("question", text) for text in ("a", "bb", "to", "four", "medium")]
        return [1.0, 2.0, 3.0, 4.0, 5.0]

    assert cpu_worker.predict_rerank_scores(SimpleNamespace(predict=predict), "question", texts) == [4, 1, 5, 2, 3]


@pytest.mark.parametrize("field", [
    "visual_query", "photo", "photo_base64"
])
def test_visual_request_refused(field):
    with pytest.raises(ValueError):
        cpu_worker.validate_payload({
            "phase": "query",
            "question": "Find the part.",
            field: "nonempty"
        })


@pytest.mark.parametrize("texts", [
    [], [""], [123], ["x"] * 26
])
def test_invalid_rerank_refused(texts):
    with pytest.raises(ValueError):
        cpu_worker.validate_payload({
            "phase": "rerank",
            "question": "Find the part.",
            "texts": texts
        })


def test_guarded_error_is_sanitized():
    result = cpu_worker.guarded({
        "phase": "query",
        "question": "question",
        "visual_query": "image"
    })

    assert result["error"] == "INVALID_REQUEST"
    assert "question" not in result


def test_unknown_placement_refused(tmp_path):
    with pytest.raises(IngestionError) as error:
        assistant._observed_worker(
            None, tmp_path, "query",
            worker_placement="auto",
            question="test"
        )

    assert error.value.code == "INVALID_REQUEST"


def test_visual_cpu_route_refused(tmp_path):
    with pytest.raises(IngestionError):
        assistant._observed_worker(
            None, tmp_path, "query",
            worker_placement="cpu_fp32",
            question="test",
            photo="image"
        )


@pytest.mark.parametrize("device,dtype", [
    ("cuda", "float32"),
    ("cpu", "float16")
])
def test_wrong_device_or_precision_refused(device, dtype):

    tensor = SimpleNamespace(
        device=SimpleNamespace(type=device),
        dtype=dtype,
        is_floating_point=lambda: True
    )

    model = SimpleNamespace(
        parameters=lambda: [tensor]
    )

    torch = SimpleNamespace(float32="float32")

    with pytest.raises(ValueError):
        cpu_worker.check_model(model, torch)
