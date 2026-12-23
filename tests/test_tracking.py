"""TDD tests for P06 reusable MLflow tracking module (src/maintidoc/tracking.py)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from maintidoc.tracking import (
    DEFAULT_EXPERIMENT_NAME,
    DEFAULT_MLFLOW_STORE_REL,
    collect_run_versions,
    log_mlflow_run,
)


def _write_fake_repo(root: Path) -> None:
    prompts_dir = root / "prompts"
    prompts_dir.mkdir(parents=True)
    (prompts_dir / "answer_v2.yaml").write_text("version: answer_v2\n", encoding="utf-8")
    (prompts_dir / "evidence_check_v2.yaml").write_text("version: check_v2\n", encoding="utf-8")

    corpus_dir = root / "data" / "corpus"
    corpus_dir.mkdir(parents=True)
    manifest = {
        "schema_revision": "corpus-manifest-v1",
        "families": ["SAN_2000", "SEARCHLINE_EXCEL"],
        "visual_encoder": {
            "actual_indexing_encoder": "openai/clip-vit-base-patch32",
            "actual_query_text_encoder": "sentence-transformers/clip-ViT-B-32-multilingual-v1",
        },
        "active_documents": [
            {
                "document_id": "ui-san",
                "family": "SAN_2000",
                "index": {
                    "generation_id": "gen-san-1",
                    "index_id": "idx-san-1",
                    "schema_revision": "r5-structure-v1",
                },
            },
            {
                "document_id": "ui-searchline",
                "family": "SEARCHLINE_EXCEL",
                "index": {
                    "generation_id": "gen-sl-1",
                    "index_id": "idx-sl-1",
                    "schema_revision": "r5-structure-v1",
                },
            },
        ],
    }
    (corpus_dir / "CORPUS_MANIFEST.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def test_default_store_extends_phase6_with_separate_experiment():
    assert DEFAULT_MLFLOW_STORE_REL == Path("data/phase6/mlruns")
    assert DEFAULT_EXPERIMENT_NAME == "MAINTiDOC Phase 7"


def test_collect_run_versions_includes_all_required_fields_and_no_secrets(tmp_path):
    _write_fake_repo(tmp_path)
    env = {
        "MAINTIDOC_MODEL_ROOT": "C:/models",
        "MAINTIDOC_RERANK_DEVICE": "cuda_fp16",
        "MAINTIDOC_CPU_THREADS": "4",
        "MAINTIDOC_VLM_MODEL": "qwen3.5:4b-q8_0",
        "LANGSMITH_API_KEY": "CANARY_SECRET_API_KEY",
        "POSTGRES_PASSWORD": "CANARY_DB_PASSWORD",
    }

    versions = collect_run_versions(repo_root=tmp_path, environ=env)

    manifest_bytes = (tmp_path / "data" / "corpus" / "CORPUS_MANIFEST.json").read_bytes()
    assert versions["corpus_manifest_sha256"] == hashlib.sha256(manifest_bytes).hexdigest()
    assert "gen-san-1" in versions["index_generation"]
    assert "gen-sl-1" in versions["index_generation"]
    assert "answer_v2.yaml" in versions["prompt_versions"]
    assert "evidence_check_v2.yaml" in versions["prompt_versions"]
    assert len(versions["prompts_sha256"]) == 64
    assert versions["vlm_model_id"] == "qwen3.5:4b-q8_0"
    assert versions["vlm_quantization"] == "Q8_0"
    assert versions["text_embedding_model_id"] == "BAAI/bge-m3"
    assert versions["reranker_model_id"] == "BAAI/bge-reranker-v2-m3"
    assert versions["visual_index_model_id"] == "openai/clip-vit-base-patch32"
    assert versions["visual_query_model_id"] == "sentence-transformers/clip-ViT-B-32-multilingual-v1"
    assert versions["reranker_device"] == "cuda_fp16"
    assert len(versions["config_digest"]) == 64

    serialized = json.dumps(versions)
    assert "CANARY_SECRET_API_KEY" not in serialized
    assert "CANARY_DB_PASSWORD" not in serialized


def test_log_mlflow_run_writes_all_version_fields_and_metrics_to_isolated_store(tmp_path):
    _write_fake_repo(tmp_path)
    store_dir = tmp_path / "mlruns"
    artifact_file = tmp_path / "metrics_snapshot.json"
    artifact_file.write_text(json.dumps({"warm_latency_s": 10.5}), encoding="utf-8")

    # Point to the real local mlflow-env if mlflow is not in the active venv.
    repo_root = Path(__file__).resolve().parents[1]
    mlflow_python = repo_root / "data" / "phase6" / ".mlflow-env" / "Scripts" / "python.exe"
    if not mlflow_python.is_file():
        pytest.skip("Local Phase 6 mlflow-env not present")

    result = log_mlflow_run(
        run_name="p06-unit-test-run",
        metrics={"request_duration_seconds": 10.5, "citations_verified_ratio": 1.0, "vlm_calls": 2.0, "mcp_calls": 0.0},
        repo_root=tmp_path,
        store_path=store_dir,
        experiment_name="MAINTiDOC Phase 7 Test",
        artifacts=[artifact_file],
        tags={"run_kind": "unit_test"},
        environ={"MAINTIDOC_MODEL_ROOT": "C:/models", "MAINTIDOC_RERANK_DEVICE": "cuda_fp16"},
        mlflow_python=mlflow_python,
    )

    assert result["status"] == "FINISHED"
    assert result["run_id"]
    assert result["experiment_name"] == "MAINTiDOC Phase 7 Test"
    params = result["params"]
    for required_param in (
        "corpus_manifest_sha256",
        "index_generation",
        "prompts_sha256",
        "vlm_model_id",
        "vlm_quantization",
        "text_embedding_model_id",
        "reranker_model_id",
        "visual_index_model_id",
        "visual_query_model_id",
        "reranker_device",
        "config_digest",
    ):
        assert required_param in params and params[required_param], f"Missing MLflow param {required_param}"

    logged_metrics = result["metrics"]
    assert logged_metrics["request_duration_seconds"] == pytest.approx(10.5)
    assert logged_metrics["citations_verified_ratio"] == pytest.approx(1.0)
    assert logged_metrics["vlm_calls"] == pytest.approx(2.0)

    # Non-finite metrics must be rejected rather than corrupting MLflow.
    with pytest.raises(ValueError, match="non-finite"):
        log_mlflow_run(
            run_name="bad-metric",
            metrics={"bad": float("nan")},
            repo_root=tmp_path,
            store_path=store_dir,
            mlflow_python=mlflow_python,
        )
