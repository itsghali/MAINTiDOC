"""Local source registration only; no ingestion, inference, or database authority."""
from contextlib import contextmanager
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import uuid
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
from maintidoc.corpus_manifest import FINAL_FAMILIES  # noqa: E402
DEFAULT_MAINTENANCE = "data/benchmarks/maintenance"


def data_location(variable, default, environ=None):
    """P02b (CHG-0469): opt-in data location for an isolated qualification store.

    A relative POSIX path inside ``data/`` (no ``..``); default unchanged.
    ``manual_processing`` refuses an override with the default owner store project.
    """
    value = (os.environ if environ is None else environ).get(variable, default)
    parts = Path(value).parts
    if (not value or "\\" in value or Path(value).is_absolute() or not parts or parts[0] != "data"
            or ".." in parts or len(value) > 200):
        raise ValueError("INVALID_CONFIG")
    return Path(value)


MAINTENANCE = data_location("MAINTIDOC_UI_CATALOGUE_DIR", DEFAULT_MAINTENANCE)
MAX_BYTES = 50_000_000
# Upload registration ceiling (500 pages). Ingestion enforces Config.max_pages
# (default 50 pages) with an explicit per-document override; no silent truncation.
MAX_PAGES = 500
MAX_RENDER_PIXELS = 25_000_000


class ManualImportError(Exception):
    """Safe public codes, never raw parser/storage exceptions."""


def inspect_pdf(raw, filename):
    if not isinstance(filename, str):
        raise ManualImportError("INVALID_PDF")
    name = filename.replace("\\", "/").rsplit("/", 1)[-1]
    name = "".join(c for c in name if c.isprintable())[:240]
    if not name.lower().endswith(".pdf") or not isinstance(raw, bytes) or not raw:
        raise ManualImportError("INVALID_PDF")
    if len(raw) > MAX_BYTES:
        raise ManualImportError("TOO_LARGE")
    if not raw.startswith(b"%PDF-"):
        raise ManualImportError("INVALID_PDF")
    import pymupdf
    try:
        with pymupdf.open(stream=raw, filetype="pdf") as pdf:
            if not pdf.is_pdf or pdf.needs_pass or pdf.is_repaired or not len(pdf):
                raise ManualImportError("INVALID_PDF")
            if len(pdf) > MAX_PAGES:
                raise ManualImportError("TOO_MANY_PAGES")
            for page in pdf:
                width, height = page.rect.width, page.rect.height
                if width <= 0 or height <= 0 or width * height * 1.4**2 > MAX_RENDER_PIXELS:
                    raise ManualImportError("PAGE_TOO_LARGE")
            return {"original_filename": name, "pages": len(pdf), "bytes": len(raw),
                    "sha256": hashlib.sha256(raw).hexdigest()}
    except ManualImportError:
        raise
    except Exception:
        raise ManualImportError("INVALID_PDF") from None


@contextmanager
def catalogue_lock(directory):
    """OS lock, automatically released on process exit; no extra dependency."""
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".catalogue.lock").open("a+b") as handle:
        if handle.seek(0, os.SEEK_END) == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise ManualImportError("BUSY") from None
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_UN)


def register_pdf(raw, filename, authorized, root=ROOT, *, family=None):
    if authorized is not True:
        raise ManualImportError("AUTHORIZATION_REQUIRED")
    if family is None or (isinstance(family, str) and not family.strip()):
        raise ManualImportError("FAMILY_REQUIRED")
    if not isinstance(family, str) or family not in FINAL_FAMILIES:
        raise ManualImportError("INVALID_FAMILY")
    inspection = inspect_pdf(raw, filename)
    directory = (root / MAINTENANCE).resolve()
    try:
        with catalogue_lock(directory):
            catalogue_path = directory / "catalogue.json"
            previous = catalogue_path.read_bytes() if catalogue_path.exists() else None
            catalogue = json.loads(previous) if previous else {
                "schema_revision": "source-catalogue-v1", "documents": []}
            if not isinstance(catalogue.get("documents"), list):
                raise ManualImportError("INVALID_CATALOGUE")
            for existing in catalogue["documents"]:
                if existing.get("sha256") == inspection["sha256"]:
                    path = (root / existing["path"]).resolve()
                    if not path.is_relative_to(directory) or hashlib.sha256(path.read_bytes()).hexdigest() != inspection["sha256"]:
                        raise ManualImportError("SOURCE_MISMATCH")
                    return {"created": False, "document": existing}
            now = datetime.now(ZoneInfo("Africa/Casablanca")).isoformat()
            target = directory / "imports" / (inspection["sha256"] + ".pdf")
            target.parent.mkdir(exist_ok=True)
            if not target.resolve().is_relative_to(directory):
                raise ManualImportError("SOURCE_MISMATCH")
            if target.exists():
                if hashlib.sha256(target.read_bytes()).hexdigest() != inspection["sha256"]:
                    raise ManualImportError("SOURCE_MISMATCH")
            else:
                with target.open("xb") as output:
                    output.write(raw)
                    output.flush()
                    os.fsync(output.fileno())
            document = dict(inspection, document_id="import-" + inspection["sha256"],
                            path=target.relative_to(root.resolve()).as_posix(),
                            label=inspection["original_filename"], registered_at=now,
                            family=family, equipment_type=family,
                            status="SOURCE_REGISTERED_NOT_INGESTED_NOT_INDEXED",
                            registration_authority="Local owner explicitly submitted the PDF import form.",
                            usage_authorization="Owner confirms authorized local project use; no public redistribution rights asserted.",
                            authorized_groups=None,
                            authorization_status="TBD before service ingestion; no ACL inferred from document.",
                            final_equipment_family_status="Assigned explicitly at import (" + family + ").",
                            streamlit_status="SOURCE_IMPORT_ONLY_NO_INDEX_EXPORT")
            catalogue["documents"].append(document)
            catalogue.update(updated_at=now, timezone="Africa/Casablanca", change="CHG-0085")
            if previous:
                history = directory / "catalogue_history"
                history.mkdir(exist_ok=True)
                if not history.resolve().is_relative_to(directory):
                    raise ManualImportError("SOURCE_MISMATCH")
                with (history / (uuid.uuid4().hex + ".json")).open("xb") as output:
                    output.write(previous)
            # Publish the catalogue last; preserve any source after a failed publication.
            with tempfile.NamedTemporaryFile(mode="wb", dir=directory, prefix=".catalogue-", suffix=".tmp", delete=False) as output:
                temporary = Path(output.name)
                output.write((json.dumps(catalogue, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, catalogue_path)
            return {"created": True, "document": document}
    except ManualImportError:
        raise
    except Exception:
        raise ManualImportError("STORAGE_UNAVAILABLE") from None


def read_registered_source(document, root=ROOT):
    """Preview only catalogue entries within the local maintenance directory."""
    try:
        path = (root / document["path"]).resolve()
        if not path.is_relative_to((root / MAINTENANCE).resolve()):
            raise ManualImportError("SOURCE_MISMATCH")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != document["sha256"]:
            raise ManualImportError("SOURCE_MISMATCH")
        return raw
    except ManualImportError:
        raise
    except Exception:
        raise ManualImportError("STORAGE_UNAVAILABLE") from None
