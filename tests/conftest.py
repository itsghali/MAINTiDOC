"""Pytest configuration for MAINTiDOC: auto-skip local-asset tests only when assets are missing."""
from __future__ import annotations

import os
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def _assets_root() -> Path:
    override = os.environ.get("MAINTIDOC_ASSETS_DIR", "").strip()
    return Path(override) if override else ROOT / "data"


def _models_root() -> Path:
    override = os.environ.get("MAINTIDOC_MODELS_DIR", "").strip()
    return Path(override) if override else Path("D:/models")


def _check_local_assets(kind: str) -> tuple[bool, str]:
    assets = _assets_root()
    models = _models_root()
    if kind == "manuals":
        catalogue = assets / "benchmarks/maintenance/catalogue.json"
        bundle = assets / "presentation/honeywell.json"
        if catalogue.is_file() and bundle.is_file():
            return True, ""
        return (
            False,
            f"requires local manuals, catalogues, and exports (not found under {assets})",
        )
    if kind == "phase6_s1":
        review = assets / "phase6/s1/review.json"
        approval = assets / "phase6/s1/human-approval.json"
        if review.is_file() and approval.is_file():
            return True, ""
        return (
            False,
            f"requires local Phase 6 S1 evidence files (not found under {assets / 'phase6/s1'})",
        )
    if kind == "phase6_data":
        s3_auth = assets / "phase6/s3/training-authorization.json"
        s4_dir = assets / "phase6/s4"
        if s3_auth.is_file() and s4_dir.is_dir():
            return True, ""
        return (
            False,
            f"requires local Phase 6 evidence under {assets / 'phase6'}",
        )
    if kind == "ollama_store":
        store = models / "vlm_ollama"
        if store.is_dir():
            return True, ""
        return (
            False,
            f"requires local Ollama model store (not found at {store})",
        )
    if kind == "live_stack":
        honeywell = assets / "benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf"
        env_s1 = ROOT / ".env.s1"
        if env_s1.is_file() and honeywell.is_file() and models.is_dir():
            return True, ""
        return (
            False,
            f"requires local Docker/.env.s1, Honeywell PDF under {assets}, and models under {models}",
        )
    if (assets / "benchmarks/maintenance/catalogue.json").is_file():
        return True, ""
    return False, f"requires local assets under {assets}"


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    cache: dict[str, tuple[bool, str]] = {}
    for item in items:
        marker = item.get_closest_marker("requires_local_assets")
        if marker is None:
            continue
        kind = str(marker.kwargs.get("kind") or "manuals")
        if kind not in cache:
            cache[kind] = _check_local_assets(kind)
        available, reason = cache[kind]
        if not available:
            explicit = marker.kwargs.get("reason")
            skip_reason = f"{explicit} ({reason})" if explicit else reason
            item.add_marker(pytest.mark.skip(reason=skip_reason))
