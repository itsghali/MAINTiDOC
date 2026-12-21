import json
import os
from types import SimpleNamespace

import pytest

from maintidoc.assistant.runtime_selector import (
    MODE_VARIABLE,
    select_runtime,
)

from maintidoc.ingestion.model import IngestionError


@pytest.fixture
def runtime(tmp_path, monkeypatch):

    monkeypatch.delenv(
        MODE_VARIABLE,
        raising=False,
    )

    python = tmp_path / "python.exe"
    python.touch()

    first = tmp_path / "library-a"
    second = tmp_path / "library-b"
    third = tmp_path / "library-c"

    for path in (first, second, third):
        path.mkdir()

    config = SimpleNamespace(
        worker_python=str(python),
        worker_pythonpath=os.pathsep.join(
            map(str, (first, second, third))
        ),
    )

    audit = {
        "conflicts": [],
        "missing": [],
        "paths": [str(first), str(second)],
    }

    audit_path = tmp_path / "audit.json"

    audit_path.write_text(
        json.dumps(audit),
        encoding="utf-8",
    )

    return config, audit, audit_path


def test_original_default(runtime):

    config, _, _ = runtime

    assert select_runtime(config) == (
        config.worker_python,
        config.worker_pythonpath,
    )


def test_local_mode_uses_model_root_runtime(runtime, tmp_path, monkeypatch):
    config, _, _ = runtime
    model_root = tmp_path / "models"
    site = model_root / "runtimes" / "maintidoc-ml-py312" / "site-packages"
    site.mkdir(parents=True)
    monkeypatch.setenv("MAINTIDOC_MODEL_ROOT", str(model_root))
    assert select_runtime(config, mode="local") == (config.worker_python, str(site.resolve()))

    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.setenv("MAINTIDOC_LOCAL_RUNTIME_PATH", str(outside))
    with pytest.raises(IngestionError):
        select_runtime(config, mode="local")


def test_optimized(runtime):

    config, audit, path = runtime

    assert select_runtime(
        config,
        mode="optimized",
        audit_path=path,
    ) == (
        config.worker_python,
        os.pathsep.join(audit["paths"]),
    )


def test_environment_opt_in(runtime, monkeypatch):

    config, audit, path = runtime

    monkeypatch.setenv(
        MODE_VARIABLE,
        "optimized",
    )

    assert select_runtime(
        config,
        audit_path=path,
    )[1] == os.pathsep.join(audit["paths"])


def test_rollback(runtime, monkeypatch):

    config, _, path = runtime

    monkeypatch.setenv(
        MODE_VARIABLE,
        "optimized",
    )

    optimized = select_runtime(
        config,
        audit_path=path,
    )

    monkeypatch.setenv(
        MODE_VARIABLE,
        "original",
    )

    original = select_runtime(config)

    assert optimized != original
    assert original[1] == config.worker_pythonpath


def test_original_does_not_read_candidate(runtime):

    config, _, path = runtime
    path.unlink()

    assert select_runtime(
        config,
        mode="original",
        audit_path=path,
    )[1] == config.worker_pythonpath


def test_invalid_mode(runtime):

    config, _, _ = runtime

    with pytest.raises(
        IngestionError,
        match="INVALID_CONFIG",
    ):
        select_runtime(config, mode="unknown")


def test_missing_audit(runtime):

    config, _, path = runtime
    path.unlink()

    with pytest.raises(
        IngestionError,
        match="INVALID_CONFIG",
    ):
        select_runtime(
            config,
            mode="optimized",
            audit_path=path,
        )


@pytest.mark.parametrize("field,value", [
    ("conflicts", ["conflict"]),
    ("missing", [["torch", "root"]]),
    ("paths", []),
    ("paths", None),
    ("paths", ["relative/path"]),
    ("paths", ["missing-directory"]),
])
def test_invalid_audit(runtime, field, value):

    config, audit, path = runtime

    audit[field] = value

    path.write_text(
        json.dumps(audit),
        encoding="utf-8",
    )

    with pytest.raises(
        IngestionError,
        match="INVALID_CONFIG",
    ):
        select_runtime(
            config,
            mode="optimized",
            audit_path=path,
        )


def test_duplicate_paths(runtime):

    config, audit, path = runtime

    audit["paths"].append(audit["paths"][0])

    path.write_text(
        json.dumps(audit),
        encoding="utf-8",
    )

    with pytest.raises(
        IngestionError,
        match="INVALID_CONFIG",
    ):
        select_runtime(
            config,
            mode="optimized",
            audit_path=path,
        )


def test_unrecognized_path(runtime, tmp_path):

    config, audit, path = runtime

    external = tmp_path / "unrecognized"
    external.mkdir()

    audit["paths"].append(str(external))

    path.write_text(
        json.dumps(audit),
        encoding="utf-8",
    )

    with pytest.raises(
        IngestionError,
        match="INVALID_CONFIG",
    ):
        select_runtime(
            config,
            mode="optimized",
            audit_path=path,
        )


def test_validated_optional_dependency(runtime):

    config, audit, path = runtime

    audit["missing"] = [
        ["sentencepiece", "root"]
    ]

    path.write_text(
        json.dumps(audit),
        encoding="utf-8",
    )

    assert select_runtime(
        config,
        mode="optimized",
        audit_path=path,
    )[1] == os.pathsep.join(audit["paths"])


def test_missing_executable(runtime):

    config, _, path = runtime

    from pathlib import Path

    Path(config.worker_python).unlink()

    with pytest.raises(
        IngestionError,
        match="INVALID_CONFIG",
    ):
        select_runtime(
            config,
            mode="optimized",
            audit_path=path,
        )


def test_config_unchanged(runtime):

    config, _, path = runtime

    before = vars(config).copy()

    select_runtime(
        config,
        mode="optimized",
        audit_path=path,
    )

    assert vars(config) == before
