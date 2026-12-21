"""Opt-in assistant runtime selection with explicit rollback."""

import json
import os
from pathlib import Path

from maintidoc.ingestion.model import IngestionError
from maintidoc.config import get_runtime_settings
from maintidoc.observability import ACTIVE, observed


MODE_VARIABLE = "MAINTIDOC_ASSISTANT_RUNTIME"



@observed('runtime.worker_configuration')
def select_runtime(
    config,
    *,
    mode=None,
    audit_path=None,
):
    """Return assistant runtime without modifying ingestion config."""

    if mode is None:
        mode = os.environ.get(
            MODE_VARIABLE,
            "original",
        )

    if mode == "original":
        return (
            config.worker_python,
            config.worker_pythonpath,
        )

    if mode == "local":
        try:
            settings = get_runtime_settings()
            raw_path = os.environ.get("MAINTIDOC_LOCAL_RUNTIME_PATH")
            site_packages = (
                Path(raw_path).resolve()
                if raw_path
                else settings.model_path("runtimes", "maintidoc-ml-py312", "site-packages")
            )
            if (
                not site_packages.is_absolute()
                or not site_packages.is_dir()
                or not site_packages.is_relative_to(settings.model_root)
                or not Path(config.worker_python).is_file()
            ):
                raise ValueError("Invalid local runtime path")
            return (config.worker_python, str(site_packages))
        except (OSError, ValueError, TypeError) as error:
            ACTIVE.get().inner_failure(error)
            raise IngestionError("INVALID_CONFIG") from None

    if mode != "optimized":
        raise IngestionError("INVALID_CONFIG")

    try:
        path = Path(
            audit_path
            if audit_path is not None
            else get_runtime_settings().runtime_audit
        )

        audit = json.loads(
            path.read_text(encoding="utf-8")
        )

        conflicts = audit["conflicts"]
        missing = audit["missing"]
        paths = audit["paths"]

        if conflicts:
            raise ValueError("Dependency conflicts")

        if missing not in (
            [],
            [["sentencepiece", "root"]],
        ):
            raise ValueError("Missing dependencies")

        if (
            not isinstance(paths, list)
            or not paths
            or any(
                not isinstance(item, str)
                or not item
                or os.pathsep in item
                or not Path(item).is_absolute()
                or not Path(item).is_dir()
                for item in paths
            )
        ):
            raise ValueError("Invalid dependency paths")

        if len(set(paths)) != len(paths):
            raise ValueError("Duplicate dependency paths")

        if not Path(config.worker_python).is_file():
            raise ValueError("Worker executable unavailable")

        original_paths = {
            os.path.normcase(os.path.normpath(item))
            for item in config.worker_pythonpath.split(
                os.pathsep
            )
            if item
        }

        if any(
            os.path.normcase(os.path.normpath(item))
            not in original_paths
            for item in paths
        ):
            raise ValueError("Unrecognized dependency path")

        return (
            config.worker_python,
            os.pathsep.join(paths),
        )

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
    ) as error:
        ACTIVE.get().inner_failure(error)
        raise IngestionError("INVALID_CONFIG") from None
