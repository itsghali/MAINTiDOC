from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

import pytest

from maintidoc.config import MODEL_ROOT_VARIABLE
from maintidoc.ingestion.model import IngestionError
from maintidoc.indexing.model import IndexConfig
from maintidoc.indexing.service import IndexService
from maintidoc.indexing import worker
from maintidoc.context_index import (
    ContextIndexConfig,
    config_from_record,
)


def test_dynamic_model_paths(tmp_path, monkeypatch):
    monkeypatch.setenv(MODEL_ROOT_VARIABLE, str(tmp_path))

    config = IndexConfig()

    assert Path(config.bge_path) == (
        tmp_path / "embeddings" / "bge-m3"
    )

    assert Path(config.clip_path) == (
        tmp_path / "visual_encoders" /
        "clip-vit-base-patch32"
    )


def test_independent_configurations(tmp_path, monkeypatch):
    first = tmp_path / "first"
    second = tmp_path / "second"

    monkeypatch.setenv(MODEL_ROOT_VARIABLE, str(first))
    a = IndexConfig()

    monkeypatch.setenv(MODEL_ROOT_VARIABLE, str(second))
    b = IndexConfig()

    assert Path(a.bge_path).is_relative_to(first)
    assert Path(b.bge_path).is_relative_to(second)

    assert a.bge_path != b.bge_path
    assert a.clip_path != b.clip_path


def test_contextual_configuration_inherits_paths(
    tmp_path, monkeypatch
):
    monkeypatch.setenv(MODEL_ROOT_VARIABLE, str(tmp_path))

    legacy = IndexConfig()
    contextual = ContextIndexConfig()

    assert contextual.bge_path == legacy.bge_path
    assert contextual.clip_path == legacy.clip_path


@pytest.mark.parametrize(
    "config_type", [IndexConfig, ContextIndexConfig]
)
def test_record_preserves_explicit_paths(
    tmp_path, monkeypatch, config_type
):
    monkeypatch.setenv(
        MODEL_ROOT_VARIABLE, str(tmp_path / "first")
    )

    original = config_type()
    record = asdict(original)
    record["runtime_versions"] = dict(
        original.runtime_versions
    )

    monkeypatch.setenv(
        MODEL_ROOT_VARIABLE, str(tmp_path / "second")
    )

    restored = config_from_record(record)

    assert type(restored) is config_type
    assert restored == original


@pytest.mark.parametrize(
    "field_name", ["bge_path", "clip_path"]
)
def test_worker_rejects_external_path(
    tmp_path, monkeypatch, field_name
):
    monkeypatch.setenv(
        MODEL_ROOT_VARIABLE, str(tmp_path / "models")
    )

    config = asdict(IndexConfig())
    config[field_name] = str(tmp_path / "outside")

    with pytest.raises(IngestionError) as error:
        worker.configure_indexing_environment(config)

    assert error.value.code == "MODEL_UNAVAILABLE"


def test_manifest_rejects_external_path(
    tmp_path, monkeypatch
):
    monkeypatch.setenv(
        MODEL_ROOT_VARIABLE, str(tmp_path / "models")
    )

    config = IndexConfig(
        bge_path=str(tmp_path / "outside")
    )

    with pytest.raises(IngestionError) as error:
        config.manifest()

    assert error.value.code == "MODEL_UNAVAILABLE"


def test_missing_model_weights_refused(
    tmp_path, monkeypatch
):
    monkeypatch.setenv(MODEL_ROOT_VARIABLE, str(tmp_path))

    with pytest.raises(IngestionError) as error:
        IndexConfig().manifest()

    assert error.value.code == "MODEL_UNAVAILABLE"


def test_offline_environment(tmp_path, monkeypatch):
    monkeypatch.setenv(MODEL_ROOT_VARIABLE, str(tmp_path))

    captured = {}

    monkeypatch.setattr(
        worker.os.environ,
        "update",
        lambda values: captured.update(values)
    )

    worker.configure_indexing_environment(
        asdict(IndexConfig())
    )

    assert captured["HF_HUB_OFFLINE"] == "1"
    assert captured["TRANSFORMERS_OFFLINE"] == "1"

    assert Path(captured["HF_HOME"]) == (
        tmp_path / "huggingface"
    )

    assert Path(captured["TORCH_HOME"]) == (
        tmp_path / "torch"
    )

    assert Path(captured["SENTENCE_TRANSFORMERS_HOME"]) == (
        tmp_path / "sentence-transformers"
    )


def test_service_dynamic_configuration(
    tmp_path, monkeypatch
):
    monkeypatch.setenv(MODEL_ROOT_VARIABLE, str(tmp_path))

    ingestion = SimpleNamespace(database=None)

    service = IndexService(
        ingestion, vectors=object()
    )

    assert service.config == IndexConfig()


def test_service_preserves_explicit_configuration(
    tmp_path, monkeypatch
):
    monkeypatch.setenv(MODEL_ROOT_VARIABLE, str(tmp_path))

    config = IndexConfig()
    ingestion = SimpleNamespace(database=None)

    service = IndexService(
        ingestion, vectors=object(), config=config
    )

    assert service.config is config
