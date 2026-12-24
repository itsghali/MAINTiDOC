"""Shared, portable runtime configuration."""

import os

from dataclasses import dataclass
from pathlib import Path
from typing import Mapping


MODEL_ROOT_VARIABLE = "MAINTIDOC_MODEL_ROOT"

# Local model root default (C:/models). Override with MAINTIDOC_MODEL_ROOT.
DEFAULT_MODEL_ROOT = Path("C:/models")


@dataclass(frozen=True)
class RuntimeSettings:
    model_root: Path

    def __post_init__(self):
        root = Path(self.model_root).expanduser()

        if not root.is_absolute():
            raise ValueError(
                "Model root must be an absolute path."
            )

        object.__setattr__(
            self,
            "model_root",
            root.resolve(),
        )

    @classmethod
    def from_environment(
        cls,
        environ: Mapping[str, str] | None = None,
    ):
        env = os.environ if environ is None else environ

        value = env.get(MODEL_ROOT_VARIABLE)

        if value is None:
            return cls(DEFAULT_MODEL_ROOT)

        if not isinstance(value, str) or not value.strip():
            raise ValueError("Invalid model root.")

        return cls(Path(value))

    def model_path(self, *parts):
        candidate = self.model_root.joinpath(*parts).resolve()

        if not candidate.is_relative_to(self.model_root):
            raise ValueError(
                "Path outside authorized model root."
            )

        return candidate

    def validate_model_path(self, value):
        candidate = Path(value).expanduser()

        if not candidate.is_absolute():
            raise ValueError(
                "Model path must be absolute."
            )

        candidate = candidate.resolve()

        if not candidate.is_relative_to(self.model_root):
            raise ValueError(
                "Path outside authorized model root."
            )

        return candidate

    @property
    def gpu_lock(self):
        return self.model_path(
            "locks",
            "maintidoc-gpu.lock",
        )

    @property
    def runtime_audit(self):
        return self.model_path(
            "runtimes",
            "maintidoc-ml-candidate",
            "dependency-audit.json",
        )

    def offline_environment(self):
        return {
            "HF_HOME": self.model_path(
                "huggingface"
            ).as_posix(),

            "HF_HUB_CACHE": self.model_path(
                "huggingface", "hub"
            ).as_posix(),

            "TORCH_HOME": self.model_path(
                "torch"
            ).as_posix(),

            "SENTENCE_TRANSFORMERS_HOME": self.model_path(
                "sentence-transformers"
            ).as_posix(),

            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
        }


def get_runtime_settings():
    """Read deployment configuration without import-time mutation."""
    return RuntimeSettings.from_environment()


CPU_THREADS_VARIABLE = "MAINTIDOC_CPU_THREADS"
CPU_INTEROP_THREADS_VARIABLE = "MAINTIDOC_CPU_INTEROP_THREADS"
RERANK_BATCH_VARIABLE = "MAINTIDOC_RERANK_BATCH_SIZE"
RERANK_BATCH_SIZES = (2, 4, 8)


def get_rerank_batch_size(environ=None):
    """Bounded, opt-in CPU inference scheduling; default remains four."""
    env = os.environ if environ is None else environ
    value = env.get(RERANK_BATCH_VARIABLE, "4")
    if not isinstance(value, str) or value not in {str(n) for n in RERANK_BATCH_SIZES}:
        raise ValueError("Invalid CPU reranker batch size.")
    return int(value)

RERANK_DEVICE_VARIABLE = "MAINTIDOC_RERANK_DEVICE"
RERANK_DEVICES = ("cpu_fp32", "cuda_fp16")
# Minimum free VRAM before the fp16 reranker is placed beside the resident VLM.
RERANK_CUDA_MIN_FREE_BYTES = 1536 * 1024 * 1024


def get_rerank_device(environ=None):
    """Reranker placement inside the persistent text worker; default CPU FP32.

    ``cuda_fp16`` keeps the query encoder on CPU FP32 and only places the
    cross-encoder on the GPU in half precision (R9: identical ranking, x21-35).
    """
    env = os.environ if environ is None else environ
    value = env.get(RERANK_DEVICE_VARIABLE, "cpu_fp32")
    if not isinstance(value, str) or value not in RERANK_DEVICES:
        raise ValueError("Invalid reranker device.")
    return value

DEFAULT_CPU_THREAD_CAP = 8
DEFAULT_CPU_INTEROP_THREADS = 1


@dataclass(frozen=True)
class CpuSettings:
    threads: int
    interop_threads: int

    def __post_init__(self):
        available = os.cpu_count() or 1

        for value in (self.threads, self.interop_threads):
            if (
                type(value) is not int
                or not 1 <= value <= available
            ):
                raise ValueError("Invalid CPU thread configuration.")

    @classmethod
    def from_environment(cls, environ=None):
        env = os.environ if environ is None else environ

        available = os.cpu_count() or 1

        def read_positive_integer(name, default):
            value = env.get(name)

            if value is None:
                return default

            if (
                not isinstance(value, str)
                or not value.isascii()
                or not value.isdecimal()
            ):
                raise ValueError("Invalid CPU thread configuration.")

            return int(value)

        return cls(
            threads=read_positive_integer(
                CPU_THREADS_VARIABLE,
                min(available, DEFAULT_CPU_THREAD_CAP),
            ),
            interop_threads=read_positive_integer(
                CPU_INTEROP_THREADS_VARIABLE,
                DEFAULT_CPU_INTEROP_THREADS,
            ),
        )


def get_cpu_settings():
    return CpuSettings.from_environment()


def subprocess_configuration(environ=None):
    """Return only validated deployment configuration."""
    env = os.environ if environ is None else environ

    runtime = RuntimeSettings.from_environment(env)
    cpu = CpuSettings.from_environment(env)
    scheduling = env.get("MAINTIDOC_CPU_SCHEDULING", "default")
    if scheduling not in ("default", "performance"):
        raise ValueError("Invalid CPU scheduling policy.")

    rerank_device = get_rerank_device(env)

    return {
        **({"MAINTIDOC_CPU_SCHEDULING": scheduling} if scheduling != "default" else {}),
        **({RERANK_DEVICE_VARIABLE: rerank_device} if rerank_device != "cpu_fp32" else {}),
        MODEL_ROOT_VARIABLE: runtime.model_root.as_posix(),
        CPU_THREADS_VARIABLE: str(cpu.threads),
        CPU_INTEROP_THREADS_VARIABLE: str(cpu.interop_threads),
        RERANK_BATCH_VARIABLE: str(get_rerank_batch_size(env)),
    }


def subprocess_configuration_stamp(environ=None):
    """Immutable identity of effective worker configuration."""
    return tuple(
        sorted(subprocess_configuration(environ).items())
    )
