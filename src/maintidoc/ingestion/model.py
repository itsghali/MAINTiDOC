from dataclasses import asdict, dataclass, field
from pathlib import Path
import hashlib
import json
import sys

from maintidoc.config import get_runtime_settings


CONSISTENCY_REASONS = frozenset({
    "RUNTIME_REVISION_INCOMPATIBLE",
    "PAYLOAD_DECODE_FAILED",
    "PAYLOAD_CHECKSUM_MISMATCH",
    "CHECKPOINT_INVALID",
    "STORAGE_KEY_MISMATCH",
    "REVISION_MISMATCH",
    "BUDGET_MISMATCH",
    "JOB_BINDING_MISMATCH",
    # R1-B resource admission reasons (sanitized, no memory figures).
    "READINESS_WAIT_EXCEEDED",
    "RUNTIME_UNAVAILABLE",
    "MEMORY_ADMISSION_REFUSED",
})


class IngestionError(Exception):
    """Sanitized public error: no document content, credentials or backend details."""
    def __init__(self, code, *, reason=None):
        self.code = code
        self.reason = reason if (isinstance(reason, str) and reason in CONSISTENCY_REASONS) else None
        super().__init__(code)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


@dataclass(frozen=True)
class Principal:
    groups: frozenset[str]
    ingest: bool = False


@dataclass(frozen=True)
class Request:
    document_id: str
    version: str
    equipment_type: str
    authorized_groups: tuple[str, ...]
    usage_authorization: str

    def validate(self, groups, families):
        fields = (self.document_id, self.version, self.equipment_type, self.usage_authorization)
        if any(not isinstance(v, str) or not v.strip() or len(v) > 512 for v in fields):
            raise IngestionError("INVALID_METADATA")
        if (not isinstance(self.authorized_groups, (tuple, list)) or not self.authorized_groups
            or any(not isinstance(g, str) or g not in groups for g in self.authorized_groups)
            or len(set(self.authorized_groups)) != len(self.authorized_groups)
            or self.equipment_type not in families):
            raise IngestionError("INVALID_METADATA")


DEFAULT_MAX_PAGES = 50


@dataclass(frozen=True)
class Config:
    # Local prototype choices; source PDF imposes no values for these limits.
    # Default per-document page cap is 50 (P7-S4 P05); larger manuals such as
    # Searchline Excel (110 pages) require an explicit max_pages override.
    # Exceeding max_pages raises RESOURCE_LIMIT — never silently truncates.
    max_bytes: int = 50_000_000
    max_pages: int = DEFAULT_MAX_PAGES
    max_pixels: int = 25_000_000
    timeout_seconds: int = 300
    render_dpi: int = 150
    native_min_chars: int = 20
    chunk_chars: int = 2500
    worker_python: str = sys.executable
    worker_pythonpath: str = ""
    model_dir: str = field(
        default_factory=lambda: get_runtime_settings()
        .model_path("ocr", "doctr").as_posix()
    )
    schema_revision: str = "s1-v1"
    structural_catalogue_rows: bool = False
    optimized_extraction: bool = False
    enhanced_layout: bool = False
    max_result_bytes: int = 128 * 1024**2
    job_memory_bytes: int = 8 * 1024**3

    def validate(self):
        from .structure import SCHEMA
        if self.schema_revision == SCHEMA and not self.enhanced_layout:
            raise IngestionError("INVALID_CONFIG")
        if type(self.enhanced_layout) is not bool:
            raise IngestionError("INVALID_CONFIG")
        if type(self.optimized_extraction) is not bool:
            raise IngestionError("INVALID_CONFIG")
        for value in (self.max_result_bytes, self.job_memory_bytes):
            if type(value) is not int or value <= 0:
                raise IngestionError("INVALID_CONFIG")
        if type(self.structural_catalogue_rows) is not bool:
            raise IngestionError("INVALID_CONFIG")
        for k in ("max_bytes", "max_pages", "max_pixels", "timeout_seconds", "render_dpi", "native_min_chars", "chunk_chars"):
            v = getattr(self, k)
            if type(v) is not int or v <= 0:
                raise IngestionError("INVALID_CONFIG")
        if self.render_dpi > 300 or self.chunk_chars < 32:
            raise IngestionError("INVALID_CONFIG")

    def manifest(self):
        # Environment paths are evidence, never persisted credentials.
        return asdict(self)
