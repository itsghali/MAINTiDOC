"""Pytest configuration for MAINTiDOC: auto-skip local-asset tests only when assets are missing."""
from __future__ import annotations

import os
import shutil
import socket
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

import pytest


ROOT = Path(__file__).resolve().parents[1]


def _assets_root() -> Path:
    override = os.environ.get("MAINTIDOC_ASSETS_DIR", "").strip()
    return Path(override) if override else ROOT / "data"


def _models_root() -> Path:
    override = os.environ.get("MAINTIDOC_MODELS_DIR", "").strip()
    if override:
        return Path(override)
    # Same root the workers use: maintidoc.config (MAINTIDOC_MODEL_ROOT or its default).
    try:
        from maintidoc.config import RuntimeSettings
        return RuntimeSettings.from_environment().model_root
    except (ImportError, ValueError):
        return Path(os.environ.get("MAINTIDOC_MODEL_ROOT", "").strip() or ".")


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


def _tcp_open(address: str, timeout: float = 1.5) -> bool:
    host, _, port = address.rpartition(":")
    try:
        with socket.create_connection((host or "127.0.0.1", int(port)), timeout=timeout):
            return True
    except (OSError, ValueError):
        return False


def _phase1_store_addresses() -> dict[str, str]:
    """Same defaults/overrides as tests/test_s1_ingestion.py and tests/test_s2_honeywell.py."""
    qdrant = urlsplit(os.environ.get("MAINTIDOC_PHASE1_QDRANT", "http://127.0.0.1:6337"))
    return {
        "postgres": "127.0.0.1:" + os.environ.get("MAINTIDOC_PHASE1_PG_PORT", "55431"),
        "minio": os.environ.get("MAINTIDOC_PHASE1_MINIO", "127.0.0.1:59001"),
        "qdrant": f"{qdrant.hostname or '127.0.0.1'}:{qdrant.port or 6333}",
    }


def _check_live_service(service: str) -> tuple[bool, str]:
    """Live-stack reachability probe (P7-S2 P01): skip, never ERROR, when stores are down."""
    if service in ("postgres", "minio", "qdrant"):
        address = _phase1_store_addresses()[service]
        if _tcp_open(address):
            return True, ""
        return False, f"live_stack: {service} store unreachable at {address} (Docker stores not running)"
    if service == "docker":
        if shutil.which("docker") is None:
            return False, "live_stack: docker CLI not found"
        try:
            probe = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"],
                                   capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            return False, "live_stack: Docker daemon did not answer within 20 s"
        if probe.returncode == 0 and probe.stdout.strip():
            return True, ""
        return False, "live_stack: Docker daemon unreachable"
    if service == "s4_containers":
        # The S4 recovery suite starts its own dedicated Docker projects (instances 0..8)
        # and writes store backups: never started implicitly by a default regression run.
        if os.environ.get("MAINTIDOC_S4_LIVE", "").strip() == "1":
            return _check_live_service("docker")
        return False, ("live_stack: S4 suite starts dedicated Docker projects; "
                       "set MAINTIDOC_S4_LIVE=1 or MAINTIDOC_REQUIRE_LIVE_STACK=1 to run it")
    if service == "s4_harness":
        if os.environ.get("MAINTIDOC_S4_OUTPUT", "").strip():
            return True, ""
        return False, "live_stack: runs only inside the S4 harness (MAINTIDOC_S4_OUTPUT not set)"
    return False, f"live_stack: unknown service probe {service!r}"


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    cache: dict[str, tuple[bool, str]] = {}
    services_cache: dict[str, tuple[bool, str]] = {}
    # MAINTIDOC_REQUIRE_LIVE_STACK=1: probes never skip; unreachable stores surface as errors.
    strict_live = os.environ.get("MAINTIDOC_REQUIRE_LIVE_STACK", "").strip() == "1"
    for item in items:
        marker = item.get_closest_marker("requires_local_assets")
        if marker is None:
            continue
        kind = str(marker.kwargs.get("kind") or "manuals")
        if kind not in cache:
            cache[kind] = _check_local_assets(kind)
        available, reason = cache[kind]
        if available and kind == "live_stack" and not strict_live:
            for service in marker.kwargs.get("services") or ():
                if service not in services_cache:
                    services_cache[service] = _check_live_service(service)
                available, reason = services_cache[service]
                if not available:
                    break
        if not available:
            explicit = marker.kwargs.get("reason")
            skip_reason = f"{explicit} ({reason})" if explicit else reason
            item.add_marker(pytest.mark.skip(reason=skip_reason))


@pytest.fixture(autouse=True)
def _isolate_process_pdf_hash_cache():
    """P7-S2 Lot 6: the bounded process PDF-hash cache must not leak between tests."""
    try:
        from maintidoc.assistant.grounding import process_pdf_hashes
    except Exception:
        yield
        return
    process_pdf_hashes().clear()
    yield
    process_pdf_hashes().clear()


@pytest.fixture(autouse=True)
def _r1b_host_memory_isolation(monkeypatch):
    """R1-B: unit tests must not depend on the host's live Windows commit.

    Measured admission reads real counters at runtime. In tests the counters are
    neutralized (``unmeasured`` -> previous behaviour) unless a test injects its
    own snapshot; the native reader stays reachable as ``_native_read_system_memory``.
    """
    try:
        from maintidoc.assistant import memory_admission
    except ImportError:
        yield
        return
    if not hasattr(memory_admission, "_native_read_system_memory"):
        memory_admission._native_read_system_memory = memory_admission.read_system_memory
    monkeypatch.setattr(memory_admission, "read_system_memory", lambda: None)
    yield
