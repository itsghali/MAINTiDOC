"""Process-local verified model manifest for contextual queries."""

import ctypes
import os
import re
import threading
import time

from copy import deepcopy
from ctypes import wintypes
from dataclasses import asdict
from pathlib import Path

from maintidoc.ingestion.model import IngestionError
from maintidoc.config import get_runtime_settings
from maintidoc.observability import ACTIVE, observed


def _lock_file(path):
    if os.name != "nt":
        raise IngestionError("MODEL_UNAVAILABLE")

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)

    function = kernel.CreateFileW
    function.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE
    ]
    function.restype = wintypes.HANDLE

    handle = function(
        str(path.resolve(strict=True)),
        0x80000000,
        1,
        None,
        3,
        0x80,
        None
    )

    if handle in (None, ctypes.c_void_p(-1).value):
        raise ctypes.WinError(ctypes.get_last_error())

    return handle


def _close_file(handle):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)

    function = kernel.CloseHandle
    function.argtypes = [wintypes.HANDLE]
    function.restype = wintypes.BOOL

    if not function(handle):
        raise ctypes.WinError(ctypes.get_last_error())


def _path_matches_relocated(recorded_path, directory, model_root):
    if recorded_path == str(directory):
        return True
    if not isinstance(recorded_path, str) or not recorded_path:
        return False
    try:
        relative_parts = directory.relative_to(model_root).parts
    except ValueError:
        return False
    if not relative_parts:
        return False
    recorded_parts = Path(recorded_path).parts
    return (
        len(recorded_parts) >= len(relative_parts)
        and tuple(p.lower() for p in recorded_parts[-len(relative_parts):])
        == tuple(p.lower() for p in relative_parts)
    )


def _models_match(verified, expected, model_root=None):
    if verified == expected:
        return True
    if not isinstance(verified, dict) or not isinstance(expected, dict):
        return False
    if not verified or set(verified) != set(expected):
        return False
    if model_root is None:
        model_root = get_runtime_settings().model_root
    for name, actual in verified.items():
        stored = expected[name]
        if (
            not isinstance(actual, dict)
            or not isinstance(stored, dict)
            or set(actual) != {"path", "files"}
            or set(stored) != {"path", "files"}
            or actual["files"] != stored["files"]
        ):
            return False
        if not _path_matches_relocated(stored["path"], Path(actual["path"]), model_root):
            return False
    return True


def _asset_paths(config, manifest):
    paths = set()
    models = manifest["models"]
    if not isinstance(models, dict) or set(models) != {"bge", "clip"}:
        raise IngestionError("MODEL_UNAVAILABLE")
    settings = get_runtime_settings()

    for name, model in models.items():
        try:
            directory = settings.validate_model_path(getattr(config, name + "_path"))
        except (ValueError, TypeError, RuntimeError) as error:
            raise IngestionError("MODEL_UNAVAILABLE") from error
        if not isinstance(model, dict) or not _path_matches_relocated(
            model.get("path"), directory, settings.model_root
        ):
            raise IngestionError("MODEL_UNAVAILABLE")
        files = model.get("files")
        if not isinstance(files, dict) or not 1 <= len(files) <= 32:
            raise IngestionError("MODEL_UNAVAILABLE")

        for filename, checksum in files.items():
            if (not isinstance(filename, str) or not filename or not isinstance(checksum, str)
                    or not re.fullmatch(r"[0-9a-f]{64}", checksum)):
                raise IngestionError("CONSISTENCY_FAILED")
            relative = Path(filename)

            if relative.anchor or not relative.parts or ".." in relative.parts or ":" in filename:
                raise IngestionError("CONSISTENCY_FAILED")

            path = directory / relative
            try:
                settings.validate_model_path(path)
            except (ValueError, TypeError, RuntimeError) as error:
                raise IngestionError("CONSISTENCY_FAILED") from error
            paths.add(path)

    root = Path(__file__).resolve().parents[1]

    paths.update((root / "indexing").glob("*.py"))

    paths.update(
        root / name
        for name in (
            "context_index.py",
            "chunk_representation.py",
            "ingestion/text_normalization.py"
        )
    )

    return sorted(paths)


def _signature(paths):
    result = []

    for path in paths:
        resolved = path.resolve(strict=True)
        stat = resolved.stat()

        result.append((
            str(path),
            str(resolved),
            stat.st_dev,
            stat.st_ino,
            stat.st_size,
            stat.st_mtime_ns,
            stat.st_ctime_ns
        ))

    return tuple(result)


class RuntimeManifestCache:

    def __init__(self):
        self._lock = threading.RLock()
        self._manifest = None
        self._configuration = None
        self._signature = None
        self._handles = []
        self._invalid = False

    @property
    def invalidated(self):
        # The fail-closed flag is monotonic over the lifetime of this cache.
        return self._invalid

    def get(self, config, expected_models):
        with self._lock:

            if self._invalid:
                raise IngestionError("CONSISTENCY_FAILED")

            configuration = (
                type(config),
                asdict(config)
            )

            if self._manifest is not None:

                if configuration != self._configuration:
                    raise IngestionError("INVALID_CONFIG")

                try:
                    current = _signature(
                        _asset_paths(config, self._manifest)
                    )

                    if current != self._signature:
                        raise IngestionError("CONSISTENCY_FAILED")

                except (OSError, IngestionError) as error:
                    if (current_span := ACTIVE.get()) is not None:
                        current_span.inner_failure(error)
                    self._invalid = True
                    from maintidoc.assistant.worker_manager import residency_event
                    residency_event("manifest_invalidated")
                    raise IngestionError(
                        "CONSISTENCY_FAILED"
                    ) from None

                if not _models_match(self._manifest["models"], expected_models):
                    raise IngestionError("MODEL_UNAVAILABLE")

                return deepcopy(self._manifest["models"]), True

            # Retry only a transient cold acquisition failure. A cache hit with
            # a changed identity remains invalidated above, without any retry.
            for attempt in range(2):
                try:
                    return self._initialize(config, expected_models, configuration)
                except OSError as error:
                    transient = (isinstance(error, FileNotFoundError)
                                 or getattr(error, "winerror", None) in (2, 3, 32, 33))
                    if attempt == 0 and transient and not self._invalid:
                        if (current_span := ACTIVE.get()) is not None:
                            current_span.measure(manifest_cold_retry=1)
                        time.sleep(0.25)
                        continue
                    if (current_span := ACTIVE.get()) is not None:
                        current_span.inner_failure(error)
                    raise IngestionError("MODEL_UNAVAILABLE") from None

    def _initialize(self, config, expected_models, configuration):
        handles = []
        stage = 1
        try:
            paths = _asset_paths(config, {"models": expected_models})
            stage = 2
            signature = _signature(paths)

            stage = 3
            for path in paths:
                handles.append(_lock_file(path))

            stage = 4
            if _signature(paths) != signature:
                raise IngestionError("CONSISTENCY_FAILED")

            stage = 5
            verified = config.manifest()
            if not _models_match(verified["models"], expected_models):
                raise IngestionError("MODEL_UNAVAILABLE")

            stage = 6
            if _signature(_asset_paths(config, verified)) != signature:
                raise IngestionError("CONSISTENCY_FAILED")

            self._manifest = deepcopy(verified)
            self._configuration = deepcopy(configuration)
            self._signature = signature
            self._handles = handles
            return deepcopy(verified["models"]), False

        except BaseException as error:
            close_failed = False
            for handle in reversed(handles):
                try:
                    _close_file(handle)
                except OSError:
                    close_failed = True
            if isinstance(error, OSError) and (current_span := ACTIVE.get()) is not None:
                # Only numeric, non-sensitive diagnostics; never paths or error messages.
                current_span.measure(
                    manifest_failure_stage=stage,
                    manifest_os_errno=getattr(error, "errno", None) or 0,
                    manifest_winerror=getattr(error, "winerror", None) or 0,
                )
            if close_failed:
                self._invalid = True
                raise IngestionError("CONSISTENCY_FAILED") from None
            raise

# Keep verified asset handles for the lifetime of the process.
# Invalidated caches refuse further requests until restart.
# Windows releases the handles when the process exits.

CACHE = RuntimeManifestCache()
LEGACY_CACHE = RuntimeManifestCache()


@observed('runtime.manifest_check')
def verified_runtime_models(config, expected_models):
    from maintidoc.context_index import ContextIndexConfig
    from maintidoc.indexing.model import IndexConfig

    if type(config) is IndexConfig:
        return LEGACY_CACHE.get(config, expected_models)

    if type(config) is not ContextIndexConfig:
        raise IngestionError("INVALID_CONFIG")

    return CACHE.get(config, expected_models)


@observed('runtime.manifest')
def request_models(config, expected_models, *, cache=None):
    """Use the locked cache only for the two exact production configurations."""
    from maintidoc.context_index import ContextIndexConfig
    from maintidoc.indexing.model import IndexConfig

    enabled = (type(config) in (IndexConfig, ContextIndexConfig)
               and os.name == "nt") if cache is None else cache
    if enabled:
        models, hit = verified_runtime_models(config, expected_models)
    else:
        models = config.manifest()["models"]
        if not _models_match(models, expected_models):
            raise IngestionError("MODEL_UNAVAILABLE")
        hit = False
    return models, enabled, hit
