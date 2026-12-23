"""Reusable local MLflow experiment tracker for MAINTiDOC Phase 7 / P10.

FROM PDF §11 / OPTIONAL-CANDIDATE (traceability via MLflow).
Extends the existing Phase 6 local MLflow store (data/phase6/mlruns) using a
separate Phase 7 experiment without mutating historical Phase 6 runs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any, Mapping, Sequence

from maintidoc.config import get_rerank_device, subprocess_configuration

DEFAULT_MLFLOW_STORE_REL = Path("data/phase6/mlruns")
DEFAULT_MLFLOW_ENV_PYTHON_REL = Path("data/phase6/.mlflow-env/Scripts/python.exe")
DEFAULT_EXPERIMENT_NAME = "MAINTiDOC Phase 7"
DEFAULT_VLM_MODEL_ID = "qwen3.5:4b-q8_0"
DEFAULT_TEXT_EMBEDDING_MODEL_ID = "BAAI/bge-m3"
DEFAULT_RERANKER_MODEL_ID = "BAAI/bge-reranker-v2-m3"
DEFAULT_VISUAL_INDEX_MODEL_ID = "openai/clip-vit-base-patch32"
DEFAULT_VISUAL_QUERY_MODEL_ID = "sentence-transformers/clip-ViT-B-32-multilingual-v1"

_FORBIDDEN_KEY_SUBSTRINGS = ("password", "secret", "token", "api_key", "cookie", "private_key")


def _default_repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _infer_quantization(model_id: str) -> str:
    lower = model_id.lower()
    for tag, label in (
        ("q8_0", "Q8_0"),
        ("q4_k_m", "Q4_K_M"),
        ("q4_0", "Q4_0"),
        ("q5_k_m", "Q5_K_M"),
        ("q6_k", "Q6_K"),
        ("fp16", "FP16"),
        ("bf16", "BF16"),
        ("fp32", "FP32"),
    ):
        if tag in lower:
            return label
    return "unknown"


def _git_revision(repo_root: Path) -> str:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return "unknown"


def _assert_secret_free_keys(mapping: Mapping[str, Any], label: str) -> None:
    for key in mapping:
        lower = str(key).lower()
        if any(bad in lower for bad in _FORBIDDEN_KEY_SUBSTRINGS):
            raise ValueError(f"Forbidden secret-like key in {label}: {key}")


def _sanitize_metric_name(name: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9_. /-]", "_", name)
    if safe != name:
        safe += "_" + hashlib.sha256(name.encode("utf-8")).hexdigest()[:8]
    return safe


def collect_run_versions(
    *,
    repo_root: Path | None = None,
    environ: Mapping[str, str] | None = None,
    index_generation: str | None = None,
    vlm_model_id: str | None = None,
    vlm_quantization: str | None = None,
) -> dict[str, Any]:
    """Collect reproducible, secret-free version fingerprints for a MAINTiDOC run."""
    root = Path(repo_root).resolve() if repo_root is not None else _default_repo_root()
    env = os.environ if environ is None else environ

    manifest_path = root / "data" / "corpus" / "CORPUS_MANIFEST.json"
    corpus_manifest_sha256 = "missing"
    corpus_schema_revision = "unknown"
    corpus_families: list[str] = []
    corpus_active_count = 0
    generations: list[str] = []
    visual_index_model_id = DEFAULT_VISUAL_INDEX_MODEL_ID
    visual_query_model_id = DEFAULT_VISUAL_QUERY_MODEL_ID

    if manifest_path.is_file():
        raw_manifest = manifest_path.read_bytes()
        corpus_manifest_sha256 = hashlib.sha256(raw_manifest).hexdigest()
        manifest_doc = json.loads(raw_manifest.decode("utf-8"))
        corpus_schema_revision = str(manifest_doc.get("schema_revision", "unknown"))
        corpus_families = sorted(str(f) for f in manifest_doc.get("families", []))
        active_docs = manifest_doc.get("active_documents", [])
        corpus_active_count = len(active_docs)
        for doc in active_docs:
            idx = doc.get("index", {}) if isinstance(doc, dict) else {}
            doc_id = str(doc.get("document_id", "unknown"))
            gen_id = str(idx.get("generation_id", "unknown"))
            schema_rev = str(idx.get("schema_revision", "unknown"))
            generations.append(f"{doc_id}:{gen_id}@{schema_rev}")
        ve = manifest_doc.get("visual_encoder", {})
        if isinstance(ve, dict):
            if ve.get("actual_indexing_encoder"):
                visual_index_model_id = str(ve["actual_indexing_encoder"])
            if ve.get("actual_query_text_encoder"):
                visual_query_model_id = str(ve["actual_query_text_encoder"])

    prompts_dir = root / "prompts"
    prompt_versions: dict[str, str] = {}
    if prompts_dir.is_dir():
        for p in sorted(prompts_dir.glob("*.yaml")):
            prompt_versions[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    prompts_sha256 = hashlib.sha256(
        json.dumps(prompt_versions, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    resolved_vlm = vlm_model_id or env.get("MAINTIDOC_VLM_MODEL") or DEFAULT_VLM_MODEL_ID
    resolved_quant = vlm_quantization or _infer_quantization(resolved_vlm)
    reranker_device = get_rerank_device(env)
    sub_cfg = subprocess_configuration(env)

    resolved_index_gen = index_generation if index_generation is not None else (
        ",".join(sorted(generations)) if generations else "unknown"
    )

    config_payload = {
        "subprocess_configuration": sub_cfg,
        "reranker_device": reranker_device,
        "vlm_model_id": resolved_vlm,
        "vlm_quantization": resolved_quant,
        "text_embedding_model_id": DEFAULT_TEXT_EMBEDDING_MODEL_ID,
        "reranker_model_id": DEFAULT_RERANKER_MODEL_ID,
        "visual_index_model_id": visual_index_model_id,
        "visual_query_model_id": visual_query_model_id,
        "prompts_sha256": prompts_sha256,
        "corpus_manifest_sha256": corpus_manifest_sha256,
    }
    config_digest = hashlib.sha256(
        json.dumps(config_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    return {
        "corpus_manifest_sha256": corpus_manifest_sha256,
        "corpus_schema_revision": corpus_schema_revision,
        "corpus_families": ",".join(corpus_families),
        "corpus_active_count": corpus_active_count,
        "index_generation": resolved_index_gen,
        "prompt_versions": prompt_versions,
        "prompts_sha256": prompts_sha256,
        "vlm_model_id": resolved_vlm,
        "vlm_quantization": resolved_quant,
        "text_embedding_model_id": DEFAULT_TEXT_EMBEDDING_MODEL_ID,
        "reranker_model_id": DEFAULT_RERANKER_MODEL_ID,
        "visual_index_model_id": visual_index_model_id,
        "visual_query_model_id": visual_query_model_id,
        "reranker_device": reranker_device,
        "config_digest": config_digest,
        "git_revision": _git_revision(root),
    }


def _validate_metrics(metrics: Mapping[str, int | float]) -> dict[str, float]:
    clean: dict[str, float] = {}
    for key, val in metrics.items():
        if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val):
            raise ValueError(f"Metric {key!r} has non-finite or invalid value: {val!r}")
        clean[_sanitize_metric_name(str(key))] = float(val)
    return clean


def _execute_mlflow_write(payload: dict[str, Any]) -> dict[str, Any]:
    import mlflow
    from mlflow import MlflowClient

    store = Path(payload["store_path"]).resolve()
    store.mkdir(parents=True, exist_ok=True)
    tracking_uri = store.as_uri()
    mlflow.set_tracking_uri(tracking_uri)
    experiment_name = payload["experiment_name"]
    experiment = mlflow.set_experiment(experiment_name)
    client = MlflowClient()

    params: dict[str, str] = payload["params"]
    metrics: dict[str, float] = payload["metrics"]
    tags: dict[str, str] = payload["tags"]
    prompt_versions: dict[str, str] = payload["prompt_versions"]
    artifacts: list[str] = payload["artifacts"]

    with mlflow.start_run(run_name=payload["run_name"]) as active:
        run_id = active.info.run_id
        if tags:
            mlflow.set_tags(tags)
        for k, v in params.items():
            # MLflow file store param value limit is 500 chars.
            mlflow.log_param(k, str(v)[:500])
        if metrics:
            mlflow.log_metrics(metrics)
        mlflow.log_dict(prompt_versions, "versions/prompt_versions.json")
        fingerprints: dict[str, str] = {}
        for idx, art in enumerate(artifacts):
            p = Path(art).resolve()
            fingerprints[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
            mlflow.log_artifact(str(p), f"evidence/{idx:02d}")
        if fingerprints:
            mlflow.log_dict(fingerprints, "evidence/sha256.json")

    saved = client.get_run(run_id)
    return {
        "tracking_uri": tracking_uri,
        "experiment_id": experiment.experiment_id,
        "experiment_name": experiment_name,
        "run_id": run_id,
        "status": saved.info.status,
        "params": dict(saved.data.params),
        "metrics": dict(saved.data.metrics),
        "tags": {k: v for k, v in saved.data.tags.items() if not k.startswith("mlflow.")},
    }


def log_mlflow_run(
    *,
    run_name: str,
    metrics: Mapping[str, int | float],
    repo_root: Path | None = None,
    store_path: Path | None = None,
    experiment_name: str = DEFAULT_EXPERIMENT_NAME,
    extra_params: Mapping[str, str | int | float] | None = None,
    tags: Mapping[str, str] | None = None,
    artifacts: Sequence[Path] = (),
    index_generation: str | None = None,
    vlm_model_id: str | None = None,
    vlm_quantization: str | None = None,
    environ: Mapping[str, str] | None = None,
    mlflow_python: Path | None = None,
) -> dict[str, Any]:
    """Record a versioned, content-free MLflow run in the local tracking store."""
    if not isinstance(run_name, str) or not run_name.strip():
        raise ValueError("run_name must be a non-empty string")
    root = Path(repo_root).resolve() if repo_root is not None else _default_repo_root()
    clean_metrics = _validate_metrics(metrics)
    if extra_params:
        _assert_secret_free_keys(extra_params, "extra_params")
    if tags:
        _assert_secret_free_keys(tags, "tags")

    artifact_paths: list[str] = []
    for item in artifacts:
        p = Path(item).resolve()
        if not p.is_file():
            raise FileNotFoundError(f"Artifact file not found: {p}")
        artifact_paths.append(str(p))

    versions = collect_run_versions(
        repo_root=root,
        environ=environ,
        index_generation=index_generation,
        vlm_model_id=vlm_model_id,
        vlm_quantization=vlm_quantization,
    )
    prompt_versions = versions["prompt_versions"]
    params: dict[str, str] = {
        "corpus_manifest_sha256": str(versions["corpus_manifest_sha256"]),
        "corpus_schema_revision": str(versions["corpus_schema_revision"]),
        "corpus_families": str(versions["corpus_families"]),
        "corpus_active_count": str(versions["corpus_active_count"]),
        "index_generation": str(versions["index_generation"]),
        "prompts_sha256": str(versions["prompts_sha256"]),
        "vlm_model_id": str(versions["vlm_model_id"]),
        "vlm_quantization": str(versions["vlm_quantization"]),
        "text_embedding_model_id": str(versions["text_embedding_model_id"]),
        "reranker_model_id": str(versions["reranker_model_id"]),
        "visual_index_model_id": str(versions["visual_index_model_id"]),
        "visual_query_model_id": str(versions["visual_query_model_id"]),
        "reranker_device": str(versions["reranker_device"]),
        "config_digest": str(versions["config_digest"]),
        "git_revision": str(versions["git_revision"]),
    }
    if extra_params:
        for k, v in extra_params.items():
            params[str(k)] = str(v)

    resolved_store = Path(store_path).resolve() if store_path is not None else (root / DEFAULT_MLFLOW_STORE_REL).resolve()
    resolved_tags = {"provenance": "local_maintidoc_tracking", **{str(k): str(v) for k, v in (tags or {}).items()}}

    payload = {
        "store_path": str(resolved_store),
        "experiment_name": experiment_name,
        "run_name": run_name.strip(),
        "params": params,
        "metrics": clean_metrics,
        "tags": resolved_tags,
        "prompt_versions": prompt_versions,
        "artifacts": artifact_paths,
    }

    try:
        import mlflow  # noqa: F401
        return _execute_mlflow_write(payload)
    except ImportError:
        py = Path(mlflow_python).resolve() if mlflow_python is not None else (root / DEFAULT_MLFLOW_ENV_PYTHON_REL).resolve()
        if not py.is_file():
            fallback = _default_repo_root() / DEFAULT_MLFLOW_ENV_PYTHON_REL
            if fallback.is_file():
                py = fallback.resolve()
            else:
                raise RuntimeError(f"MLflow interpreter not found: {py}") from None
        worker_env = {
            k: v
            for k, v in os.environ.items()
            if k.upper() in {"PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "TEMP", "TMP", "USERPROFILE"}
        }
        worker_env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1])
        worker_env["PYTHONIOENCODING"] = "utf-8"
        worker_env["PYTHONUTF8"] = "1"
        worker_env["MAINTIDOC_METRICS_ENABLED"] = "0"
        worker_env["MAINTIDOC_OBSERVABILITY_MODE"] = "off"
        proc = subprocess.run(
            [str(py), "-m", "maintidoc.tracking", "--worker"],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            env=worker_env,
            timeout=60,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"MLflow worker failed (rc={proc.returncode}): {proc.stderr.strip()[:400]}")
        return json.loads(proc.stdout)


def main() -> None:
    parser = argparse.ArgumentParser(description="MAINTiDOC MLflow tracking helper.")
    parser.add_argument("--worker", action="store_true", help="Internal JSON-stdin worker mode.")
    args = parser.parse_args()
    if args.worker:
        payload = json.loads(sys.stdin.read())
        result = _execute_mlflow_write(payload)
        sys.stdout.write(json.dumps(result))
        return
    parser.print_help()


if __name__ == "__main__":
    main()
