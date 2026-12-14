import pytest

from maintidoc.config import (
    RuntimeSettings,
    MODEL_ROOT_VARIABLE,
    get_runtime_settings,
)


def test_explicit_root(tmp_path):
    settings = RuntimeSettings(tmp_path)

    assert settings.model_root == tmp_path.resolve()


def test_environment_root(tmp_path):
    settings = RuntimeSettings.from_environment({
        MODEL_ROOT_VARIABLE: str(tmp_path)
    })

    assert settings.model_root == tmp_path.resolve()


def test_environment_is_read_dynamically(
    tmp_path, monkeypatch
):
    first = tmp_path / "first"
    second = tmp_path / "second"

    monkeypatch.setenv(
        MODEL_ROOT_VARIABLE, str(first)
    )

    assert (
        get_runtime_settings().model_root
        == first.resolve()
    )

    monkeypatch.setenv(
        MODEL_ROOT_VARIABLE, str(second)
    )

    assert (
        get_runtime_settings().model_root
        == second.resolve()
    )


@pytest.mark.parametrize(
    "value",
    ["", " ", "relative/models"],
)
def test_invalid_root(value):
    with pytest.raises(ValueError):
        RuntimeSettings.from_environment({
            MODEL_ROOT_VARIABLE: value
        })


def test_derived_model_path(tmp_path):
    settings = RuntimeSettings(tmp_path)

    assert settings.model_path(
        "embeddings", "example-model"
    ) == (
        tmp_path / "embeddings" / "example-model"
    ).resolve()


def test_gpu_lock_is_derived(tmp_path):
    settings = RuntimeSettings(tmp_path)

    assert settings.gpu_lock == (
        tmp_path / "locks" / "maintidoc-gpu.lock"
    ).resolve()


def test_runtime_audit_is_derived(tmp_path):
    settings = RuntimeSettings(tmp_path)

    assert settings.runtime_audit.is_relative_to(
        tmp_path
    )


def test_reject_path_traversal(tmp_path):
    settings = RuntimeSettings(tmp_path / "models")

    with pytest.raises(ValueError):
        settings.model_path("..", "outside")


def test_reject_absolute_external_path(tmp_path):
    settings = RuntimeSettings(tmp_path / "models")

    with pytest.raises(ValueError):
        settings.validate_model_path(
            tmp_path / "outside"
        )


def test_accept_authorized_path(tmp_path):
    settings = RuntimeSettings(tmp_path)

    model = tmp_path / "embeddings" / "example"

    assert (
        settings.validate_model_path(model)
        == model.resolve()
    )


def test_offline_environment(tmp_path):
    settings = RuntimeSettings(tmp_path)

    env = settings.offline_environment()

    assert env["HF_HUB_OFFLINE"] == "1"
    assert env["TRANSFORMERS_OFFLINE"] == "1"

    assert env["HF_HOME"] == (
        tmp_path / "huggingface"
    ).as_posix()

    assert env["TORCH_HOME"] == (
        tmp_path / "torch"
    ).as_posix()


def test_configuration_does_not_create_directories(
    tmp_path
):
    root = tmp_path / "not-created"

    settings = RuntimeSettings(root)

    settings.offline_environment()
    settings.gpu_lock
    settings.runtime_audit

    assert not root.exists()


def test_independent_installations(tmp_path):
    first = RuntimeSettings(tmp_path / "installation-a")
    second = RuntimeSettings(tmp_path / "installation-b")

    assert first.gpu_lock != second.gpu_lock

    assert (
        first.offline_environment()["HF_HOME"]
        != second.offline_environment()["HF_HOME"]
    )
