import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from maintidoc import config
from maintidoc.config import (
    MODEL_ROOT_VARIABLE,
    CPU_THREADS_VARIABLE,
    CPU_INTEROP_THREADS_VARIABLE,
    subprocess_configuration,
    subprocess_configuration_stamp,
)
from maintidoc.observability import worker_environment
from maintidoc.assistant.worker_manager import WorkerManager


def deployment(tmp_path):
    return {
        MODEL_ROOT_VARIABLE: str(tmp_path),
        CPU_THREADS_VARIABLE: "1",
        CPU_INTEROP_THREADS_VARIABLE: "1",
    }


def test_configuration_propagation(tmp_path):
    env = worker_environment(deployment(tmp_path))

    assert Path(env[MODEL_ROOT_VARIABLE]) == tmp_path
    assert env[CPU_THREADS_VARIABLE] == "1"
    assert env[CPU_INTEROP_THREADS_VARIABLE] == "1"


def test_offline_caches(tmp_path):
    env = worker_environment(deployment(tmp_path))

    assert Path(env["HF_HOME"]) == tmp_path / "huggingface"
    assert Path(env["HF_HUB_CACHE"]) == (
        tmp_path / "huggingface" / "hub"
    )
    assert Path(env["TORCH_HOME"]) == tmp_path / "torch"
    assert Path(env["SENTENCE_TRANSFORMERS_HOME"]) == (
        tmp_path / "sentence-transformers"
    )

    assert env["HF_HUB_OFFLINE"] == "1"
    assert env["TRANSFORMERS_OFFLINE"] == "1"
    assert env["MAINTIDOC_NETWORK_PROFILE"] == "offline-v1"


def test_secrets_not_propagated(tmp_path):
    parent = {
        **deployment(tmp_path),
        "OPENAI_API_KEY": "fake-test-secret",
        "LANGSMITH_API_KEY": "fake-test-secret",
        "DATABASE_PASSWORD": "fake-test-secret",
        "AWS_SECRET_ACCESS_KEY": "fake-test-secret",
        "UNRELATED_PRIVATE_VALUE": "fake-test-secret",
    }

    env = worker_environment(parent)

    for name in parent:
        if name not in deployment(tmp_path):
            assert name not in env


def test_offline_overrides_parent(tmp_path):
    parent = {
        **deployment(tmp_path),
        "HF_HUB_OFFLINE": "0",
        "TRANSFORMERS_OFFLINE": "0",
        "LANGSMITH_TRACING": "true",
        "LANGCHAIN_TRACING_V2": "true",
        "HF_HOME": "untrusted-cache",
    }

    env = worker_environment(parent)

    assert env["HF_HUB_OFFLINE"] == "1"
    assert env["TRANSFORMERS_OFFLINE"] == "1"
    assert env["LANGSMITH_TRACING"] == "false"
    assert env["LANGCHAIN_TRACING_V2"] == "false"
    assert Path(env["HF_HOME"]) == tmp_path / "huggingface"


@pytest.mark.parametrize(
    "name,value",
    [
        (MODEL_ROOT_VARIABLE, "relative/path"),
        (MODEL_ROOT_VARIABLE, ""),
        (CPU_THREADS_VARIABLE, "0"),
        (CPU_THREADS_VARIABLE, "invalid"),
        (CPU_INTEROP_THREADS_VARIABLE, "-1"),
    ],
)
def test_invalid_configuration(tmp_path, name, value):
    parent = deployment(tmp_path)
    parent[name] = value

    with pytest.raises(ValueError):
        worker_environment(parent)


def test_stamp_ignores_unrelated_environment(tmp_path):
    parent = deployment(tmp_path)
    first = subprocess_configuration_stamp(parent)

    parent["UNRELATED_SECRET"] = "fake-test-secret"

    assert subprocess_configuration_stamp(parent) == first


def test_stamp_changes_with_model_root(tmp_path):
    first = deployment(tmp_path / "first")
    second = deployment(tmp_path / "second")

    assert (
        subprocess_configuration_stamp(first)
        != subprocess_configuration_stamp(second)
    )


def test_stamp_changes_with_threads(tmp_path, monkeypatch):
    monkeypatch.setattr(config.os, "cpu_count", lambda: 8)

    first = deployment(tmp_path)
    second = dict(first, MAINTIDOC_CPU_THREADS="2")

    assert (
        subprocess_configuration_stamp(first)
        != subprocess_configuration_stamp(second)
    )


def test_worker_reuse_and_replacement(tmp_path):
    created = []

    class Client:
        def __init__(self, profile):
            self.profile = profile
            self.closed = False
            self.process = SimpleNamespace(poll=lambda: None)
            created.append(self)

        def close(self):
            self.closed = True

    manager = WorkerManager(Client)

    first = subprocess_configuration_stamp(
        deployment(tmp_path / "first")
    )
    second = subprocess_configuration_stamp(
        deployment(tmp_path / "second")
    )

    base = ("python", "paths", (), False, "cpu_fp32")

    try:
        with manager.session(base + (first,)) as a:
            pass

        with manager.session(base + (first,)) as b:
            assert a is b

        with manager.session(base + (second,)) as c:
            assert c is not a
            assert a.closed

        assert len(created) == 2

    finally:
        manager.release()


def test_real_python_subprocess(tmp_path):
    parent = {
        **os.environ,
        **deployment(tmp_path),
        "UNRELATED_PRIVATE_VALUE": "fake-test-secret",
    }

    env = worker_environment(parent)
    env["CUDA_VISIBLE_DEVICES"] = "-1"

    code = """
import json
import os
from maintidoc.config import (
    get_runtime_settings,
    get_cpu_settings,
)

runtime = get_runtime_settings()
cpu = get_cpu_settings()

print(json.dumps({
    "root": str(runtime.model_root),
    "threads": cpu.threads,
    "interop": cpu.interop_threads,
    "offline": os.environ["HF_HUB_OFFLINE"],
    "cuda": os.environ["CUDA_VISIBLE_DEVICES"],
    "secret_present": "UNRELATED_PRIVATE_VALUE" in os.environ,
}))
"""

    result = subprocess.run(
        [sys.executable, "-c", code],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )

    observed = json.loads(result.stdout)

    assert Path(observed["root"]) == tmp_path
    assert observed["threads"] == 1
    assert observed["interop"] == 1
    assert observed["offline"] == "1"
    assert observed["cuda"] == "-1"
    assert observed["secret_present"] is False
