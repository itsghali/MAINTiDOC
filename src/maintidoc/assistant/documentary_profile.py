"""Shared documentary inference defaults; never applies auth or storage settings."""
from dataclasses import dataclass
from hashlib import sha256
import json
import os

from maintidoc.assistant.worker_manager import cpu_idle_seconds
from maintidoc.config import subprocess_configuration

PROFILE = "MAINTIDOC_DOCUMENTARY_PROFILE"
_PREFIX = "MAINTIDOC_"
_FLAGS = (
    "CANDIDATE_RETRIEVAL", "GENERIC_PREVIEW", "TEXT_FIRST", "QWEN_FIRST",
    "REQUEST_SERVICE_REUSE", "REQUEST_ADAPTER_REUSE",
    "CANDIDATE_PARALLEL_SOURCE_READS", "STARTUP_PREWARM",
)
_DEFAULT = dict.fromkeys(_FLAGS, "0") | {
    "QWEN_FIRST": "1", "ASSISTANT_RUNTIME": "original", "CPU_IDLE_SECONDS": str(cpu_idle_seconds()),
    "OLLAMA_KEEP_ALIVE": "5m", "RERANK_BATCH_SIZE": "4",
    "VLM_MODEL": "qwen3.5:4b-q8_0",
}
_INTERACTIVE = _DEFAULT | dict.fromkeys((
    "CANDIDATE_RETRIEVAL", "TEXT_FIRST", "REQUEST_SERVICE_REUSE", "REQUEST_ADAPTER_REUSE",
    "CANDIDATE_PARALLEL_SOURCE_READS",
), "1") | {"ASSISTANT_RUNTIME": "optimized", "CPU_IDLE_SECONDS": "1800", "OLLAMA_KEEP_ALIVE": "30m"}
# R10 (owner decision 2026-12-21): CUDA fp16 reranker beside the resident VLM
# and a 40-slot rerank window, affordable once reranking leaves the CPU.
_R10 = {"RERANK_DEVICE": "cuda_fp16", "R2_RERANK_DEPTH": "40"}
_PROFILES = {
    "legacy": _DEFAULT,
    "interactive": _INTERACTIVE | _R10,
    "generic-comparison": _INTERACTIVE | {"GENERIC_PREVIEW": "1", "RERANK_DEVICE": "cuda_fp16",
                                          "GENERIC_RERANK_DEPTH": "40"},
}
_OPTIONAL = ("VLM_DIGEST", "OLLAMA_STORE", "MEMORY_HEADROOM_GB", "MEMORY_COSTS_FILE")
_OPTIONAL_ENUMS = {
    "CPU_SCHEDULING": {"default", "performance"},
    "CPU_FIRST_PREWARM": {"0", "1"},
    "MEMORY_ADMISSION": {"legacy", "measured"},
    "CANDIDATE_CHANNEL_SHORTLIST": {"0", "1"},
    "DECISION_RECOVERY": {"0", "1"},
    "RECOVERY_SCOPED_ROWS": {"0", "1"},
    # P02c (CHG-0472..0474): retrieval/packing experiments, fingerprinted only when set.
    "GENERIC_NORMAL_DEPTH": {"6", "12", "24"},
    "P02C_EQUIPMENT_PACKING": {"0", "1"},
    "P02C_ROW_PACKING": {"0", "1"},
}
# R2 retrieval experiments: fingerprinted only when set, so the default
# fingerprint (and existing sessions) stay unchanged while they are off.
_R2_EXPERIMENTS = {"R2_PAGE_DEDUPE": {"0", "1"}, "R2_RERANK_DEPTH": {"20", "40"},
                   "R2_PAGE_EVIDENCE": {"0", "1"}, "R2_EVIDENCE_DECISIONS": {"0", "1"},
                   "R2_CLAIM_VERIFICATION": {"0", "1"}, "R2_CAPTION_COMPANION": {"0", "1"},
                   "R2_EVIDENCE_CONTRACT": {"0", "1"}}


@dataclass(frozen=True)
class DocumentaryProfile:
    name: str
    values: tuple[tuple[str, str], ...]

    @property
    def fingerprint(self):
        return sha256(json.dumps(dict(self.values), sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def apply(self, environ=None):
        env = os.environ if environ is None else environ
        effective = dict(self.values)
        for key in (*_OPTIONAL, *_OPTIONAL_ENUMS, *_R2_EXPERIMENTS, "RERANK_DEVICE", "GENERIC_RERANK_DEPTH"):
            setting = _PREFIX + key
            if setting not in effective:
                env.pop(setting, None)
        env.update(effective)
        env[PROFILE] = self.name

    def audit(self):
        return {"profile": self.name, "fingerprint": self.fingerprint, "effective": dict(self.values)}


def resolve_documentary_profile(environ=None, *, default="legacy"):
    env = os.environ if environ is None else environ
    name = env.get(PROFILE, default)
    if name not in _PROFILES:
        raise ValueError("Invalid documentary profile")
    values = {key: env.get(_PREFIX + key, value) for key, value in _PROFILES[name].items()}
    for key, allowed in _OPTIONAL_ENUMS.items():
        if _PREFIX + key in env:
            values[key] = env[_PREFIX + key]
            if values[key] not in allowed:
                raise ValueError(f"Invalid documentary setting: {_PREFIX}{key}")
    for key in _OPTIONAL:
        if env.get(_PREFIX + key):
            values[key] = env[_PREFIX + key]
    for key, allowed in _R2_EXPERIMENTS.items():
        if env.get(_PREFIX + key):
            if env[_PREFIX + key] not in allowed:
                raise ValueError(f"Invalid documentary setting: {_PREFIX}{key}")
            values[key] = env[_PREFIX + key]
    for key in _FLAGS:
        if values[key] not in {"0", "1"}:
            raise ValueError(f"Invalid documentary setting: {_PREFIX}{key}")
    if values["ASSISTANT_RUNTIME"] not in {"original", "optimized", "local"}:
        raise ValueError("Invalid assistant runtime")
    if values["OLLAMA_KEEP_ALIVE"] not in {"5m", "12m", "15m", "30m"}:
        raise ValueError("Invalid Ollama residency")
    if "RERANK_DEVICE" in values and values["RERANK_DEVICE"] not in {"cpu_fp32", "cuda_fp16"}:
        raise ValueError("Invalid reranker device")
    if values.get("GENERIC_RERANK_DEPTH") not in {None, "12", "24", "40"}:
        raise ValueError(f"Invalid documentary setting: {_PREFIX}GENERIC_RERANK_DEPTH")
    if values.get("R2_RERANK_DEPTH") not in {None, "20", "40"}:
        raise ValueError(f"Invalid documentary setting: {_PREFIX}R2_RERANK_DEPTH")
    if values["RERANK_BATCH_SIZE"] not in {"2", "4", "8"}:
        raise ValueError("Invalid CPU reranker batch size")
    values["CPU_IDLE_SECONDS"] = str(cpu_idle_seconds(values["CPU_IDLE_SECONDS"]))
    model = values["VLM_MODEL"]
    if not isinstance(model, str) or not model.strip() or any(ch.isspace() for ch in model):
        raise ValueError("Invalid VLM model")
    if values["GENERIC_PREVIEW"] == "1":
        if values["CANDIDATE_RETRIEVAL"] != "1":
            raise ValueError("Generic documentary ranking requires candidate retrieval")
        if (env.get(_PREFIX + "CANDIDATE_PARALLEL_SOURCE_READS") == "0"
                or env.get(_PREFIX + "REQUEST_ADAPTER_REUSE") == "0"):
            raise ValueError("Generic documentary ranking requires parallel source reads and adapter reuse")
        values["CANDIDATE_PARALLEL_SOURCE_READS"] = "1"
        values["REQUEST_ADAPTER_REUSE"] = "1"
    if any(values.get(key) == "1" for key in _R2_EXPERIMENTS if key != "R2_RERANK_DEPTH") and (
        values["CANDIDATE_RETRIEVAL"] != "1" or values["GENERIC_PREVIEW"] == "1"
    ):
        raise ValueError("R2 evidence experiments require non-generic candidate retrieval")
    if values.get("R2_EVIDENCE_CONTRACT") == "1" and values.get("R2_CLAIM_VERIFICATION") != "1":
        raise ValueError("R2 evidence contract requires strict claim verification")
    if "R2_RERANK_DEPTH" in values and (values["CANDIDATE_RETRIEVAL"] != "1"
                                      or values["GENERIC_PREVIEW"] == "1"):
        raise ValueError("R2 rerank depth requires non-generic candidate retrieval")
    if values.get("R2_PAGE_EVIDENCE") == "1" and (
        values.get("R2_PAGE_DEDUPE") != "1" or values["CANDIDATE_RETRIEVAL"] != "1"
        or values["GENERIC_PREVIEW"] == "1"
    ):
        raise ValueError("R2 page evidence requires non-generic per-manual page dedupe")
    effective = {_PREFIX + key: value for key, value in values.items()}
    effective.update(subprocess_configuration({**env, **effective}))
    return DocumentaryProfile(name, tuple(sorted(effective.items())))


def require_documentary_profile(adapter, profile):
    """Reject importing a previously initialized adapter under different flags."""
    if getattr(adapter, "DOCUMENTARY_PROFILE_FINGERPRINT", None) != profile.fingerprint:
        raise RuntimeError("Documentary profile changed; start a fresh process")
