from pathlib import Path

import pytest

from maintidoc.config import MODEL_ROOT_VARIABLE
from maintidoc.ingestion.model import Config, IngestionError
from maintidoc.ingestion.service import IngestionService
from maintidoc.ingestion import worker


def test_ocr_default_follows_model_root(tmp_path, monkeypatch):
    monkeypatch.setenv(MODEL_ROOT_VARIABLE, str(tmp_path))

    assert Path(Config().model_dir) == (
        tmp_path / "ocr" / "doctr"
    ).resolve()


def test_config_is_created_dynamically(tmp_path, monkeypatch):
    first = tmp_path / "first"
    second = tmp_path / "second"

    monkeypatch.setenv(MODEL_ROOT_VARIABLE, str(first))
    a = Config()

    monkeypatch.setenv(MODEL_ROOT_VARIABLE, str(second))
    b = Config()

    assert Path(a.model_dir) == first / "ocr" / "doctr"
    assert Path(b.model_dir) == second / "ocr" / "doctr"


def test_explicit_model_directory_preserved(tmp_path):
    config = Config(model_dir=str(tmp_path))

    assert config.model_dir == str(tmp_path)
    assert config.manifest()["model_dir"] == str(tmp_path)


def test_ocr_path_inside_root(tmp_path, monkeypatch):
    monkeypatch.setenv(MODEL_ROOT_VARIABLE, str(tmp_path))

    assert worker.resolve_ocr_model(Config()) == (
        tmp_path / "ocr" / "doctr"
    ).resolve()


def test_ocr_path_outside_root(tmp_path, monkeypatch):
    monkeypatch.setenv(
        MODEL_ROOT_VARIABLE, str(tmp_path / "models")
    )

    config = Config(model_dir=str(tmp_path / "outside"))

    with pytest.raises(IngestionError) as error:
        worker.resolve_ocr_model(config)

    assert error.value.code == "MODEL_UNAVAILABLE"


def test_relative_ocr_path_rejected(tmp_path, monkeypatch):
    monkeypatch.setenv(MODEL_ROOT_VARIABLE, str(tmp_path))

    with pytest.raises(IngestionError) as error:
        worker.resolve_ocr_model(
            Config(model_dir="relative/ocr")
        )

    assert error.value.code == "MODEL_UNAVAILABLE"


def test_ocr_environment(tmp_path, monkeypatch):
    monkeypatch.setenv(MODEL_ROOT_VARIABLE, str(tmp_path))

    captured = {}

    monkeypatch.setattr(
        worker.os.environ,
        "update",
        lambda values: captured.update(values)
    )

    model_dir = worker.resolve_ocr_model(Config())

    worker.configure_ocr_environment(model_dir)

    assert captured["HF_HUB_OFFLINE"] == "1"
    assert captured["TRANSFORMERS_OFFLINE"] == "1"

    assert Path(captured["DOCTR_CACHE_DIR"]) == model_dir
    assert Path(captured["TORCH_HOME"]) == model_dir

    assert Path(captured["HF_HOME"]) == (
        tmp_path / "huggingface"
    )

    assert Path(captured["HF_HUB_CACHE"]) == (
        tmp_path / "huggingface" / "hub"
    )


def test_service_uses_current_configuration(
    tmp_path, monkeypatch
):
    monkeypatch.setenv(MODEL_ROOT_VARIABLE, str(tmp_path))

    service = IngestionService(
        None, None, {}, set(), set()
    )

    assert Path(service.config.model_dir) == (
        tmp_path / "ocr" / "doctr"
    )


def test_service_preserves_explicit_configuration(tmp_path):
    config = Config(model_dir=str(tmp_path))

    service = IngestionService(
        None, None, {}, set(), set(), config=config
    )

    assert service.config is config


@pytest.mark.parametrize(
    "reusable", [False, True]
)
def test_missing_weights_refused(
    tmp_path, monkeypatch, reusable
):
    monkeypatch.setenv(MODEL_ROOT_VARIABLE, str(tmp_path))

    config = Config()

    with pytest.raises(IngestionError) as error:
        if reusable:
            with worker.reusable_ocr(config):
                pass
        else:
            worker.ocr_image(b"test", config)

    assert error.value.code == "MODEL_UNAVAILABLE"
