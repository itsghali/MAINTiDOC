"""Live local-owner demo adapter; reuse the existing phase1 services unchanged."""
from maintidoc.observability import observed, span
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid
from zoneinfo import ZoneInfo

from manual_import import ROOT, MAINTENANCE, DEFAULT_MAINTENANCE, ManualImportError, catalogue_lock, data_location, read_registered_source
from presentation_data import COLLECTIONS, SOURCE_SHA, counts, digest

sys.path.insert(0, str(ROOT / "src"))
from maintidoc.ingestion import Config, Principal, Request, IngestionService
from maintidoc.ingestion.model import DEFAULT_MAX_PAGES, IngestionError
from maintidoc.corpus_manifest import (
    FINAL_FAMILIES,
    LEGACY_VALIDATION_TAGS,
    REDISTRIBUTION_LOCAL_ONLY,
    equipment_type_for_document,
)
from maintidoc.ingestion.storage import Postgres, Objects
from maintidoc.indexing.service import IndexService
from maintidoc.indexing.model import modality
from maintidoc.indexing.vectors import VectorStore

SUBJECT = "local_owner"
GROUP = "local_owner_demo"
# Historical validation tag kept for provenance only; new active builds use FINAL_FAMILIES.
LEGACY_FAMILY = "local_maintenance_validation"
FAMILY = LEGACY_FAMILY  # Compatibility alias for historical scripts; never assigned to active corpus docs.
STORE_PROJECT_VARIABLE = "MAINTIDOC_UI_STORE_PROJECT"
DEFAULT_PROJECT = "maintidoc-ui-local"


def resolve_page_cap(document):
    """Return explicit (max_pages, override_applied); never auto-allow > 50 pages."""
    total = int(document["pages"])
    if total <= 0:
        raise IngestionError("INVALID_PDF")
    override = document.get("max_pages_override")
    if override is not None:
        if type(override) is not int or override <= 0:
            raise IngestionError("INVALID_CONFIG")
        if override < total:
            raise IngestionError("RESOURCE_LIMIT")
        return override, True
    if total <= DEFAULT_MAX_PAGES:
        return DEFAULT_MAX_PAGES, False
    raise IngestionError("RESOURCE_LIMIT")


def store_project(environ=None):
    """P02 (CHG-0415): opt-in isolated Compose project for qualification stores.

    Unset keeps the owner's UI stores. The value only selects which local Compose
    project (and so which volumes) the fixed ports serve; it grants no access.
    """
    import re
    value = (os.environ if environ is None else environ).get(STORE_PROJECT_VARIABLE, DEFAULT_PROJECT)
    if not re.fullmatch(r"maintidoc-[a-z0-9][a-z0-9-]{1,40}", value):
        raise ManualImportError("INVALID_CONFIG")
    return value


PROJECT = store_project()
DEFAULT_LIVE = "data/presentation/live"
LIVE = data_location("MAINTIDOC_UI_LIVE_DIR", DEFAULT_LIVE)
# P02b (CHG-0469): another catalogue/state location is accepted only with an isolated
# store project, so the owner's store is never paired with a different catalogue.
if (MAINTENANCE != Path(DEFAULT_MAINTENANCE) or LIVE != Path(DEFAULT_LIVE)) and PROJECT == DEFAULT_PROJECT:
    raise ManualImportError("INVALID_CONFIG")
PORTS = {"MAINTIDOC_S4_PG_PORT": "15490", "MAINTIDOC_S4_MINIO_PORT": "19190",
         "MAINTIDOC_S4_CONSOLE_PORT": "19191", "MAINTIDOC_S4_QDRANT_PORT": "16390"}


def documents(root=ROOT):
    try:
        value = json.loads((root / MAINTENANCE / "catalogue.json").read_text(encoding="utf-8"))
        result = value["documents"]
        if not result or any(len(d["sha256"]) != 64 or any(c not in "0123456789abcdef" for c in d["sha256"]) for d in result):
            raise ValueError()
        return result
    except Exception:
        raise ManualImportError("INVALID_CATALOGUE") from None


def current_document(document, root=ROOT):
    found = next((d for d in documents(root) if d["sha256"] == document["sha256"]), None)
    if found is None:
        raise ManualImportError("INVALID_CATALOGUE")
    read_registered_source(found, root)
    return found


def job_directory(document, root=ROOT):
    sha = document["sha256"]
    if len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
        raise ManualImportError("INVALID_CATALOGUE")
    return root / LIVE / sha


def state(document, root=ROOT):
    path = job_directory(document, root) / "state.json"
    if not path.exists():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        if value["source_sha256"] != document["sha256"]:
            raise ValueError()
        return value
    except Exception:
        raise ManualImportError("INVALID_PROCESSING_STATE") from None


def publish_state(directory, value):
    value = dict(value, updated_at=datetime.now(ZoneInfo("Africa/Casablanca")).isoformat())
    directory.mkdir(parents=True, exist_ok=True)
    events = directory / "events"
    events.mkdir(exist_ok=True)
    raw = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    with (events / (uuid.uuid4().hex + ".json")).open("xb") as output:
        output.write(raw)
    with tempfile.NamedTemporaryFile(dir=directory, delete=False, suffix=".tmp") as output:
        output.write(raw)
        output.flush()
        os.fsync(output.fileno())
        temporary = output.name
    os.replace(temporary, directory / "state.json")


def start_services():
    command = ["docker", "compose", "-p", PROJECT, "--env-file", str(ROOT / ".env.s1"),
               "-f", str(ROOT / "docker/s4.yaml"), "-f", str(ROOT / "docker/presentation.override.yaml"),
               "up", "-d", "--wait", "--wait-timeout", "90", "--no-recreate", "--pull", "never"]
    try:
        result = subprocess.run(command, cwd=ROOT, env=dict(os.environ, **PORTS),
                                capture_output=True, timeout=120)
        if result.returncode:
            raise IngestionError("STORAGE_UNAVAILABLE")
    except (OSError, subprocess.TimeoutExpired):
        raise IngestionError("STORAGE_UNAVAILABLE") from None


def service_binding_stamp():
    """Recheck the inputs of the default client factory, not backend authority.

    This in-memory identity must never be exported (it covers private config).
    Live PostgreSQL/Qdrant/MinIO verification remains mandatory at each gate.
    """
    from maintidoc.config import get_runtime_settings
    try:
        return (str(ROOT.resolve()), tuple(sorted(PORTS.items())), "maintidoc-ui", PROJECT, MAINTENANCE.as_posix(), LIVE.as_posix(),
                str(get_runtime_settings().model_root),
                hashlib.sha256((ROOT / ".env.s1").read_bytes()).digest(),
                hashlib.sha256((ROOT / "data/phase1/s1/environment.json").read_bytes()).digest())
    except (OSError, ValueError, TypeError):
        raise IngestionError("STORAGE_UNAVAILABLE") from None


def service(document, initialize=False):
    """Fixed local-owner profile; no roles or permissions come from uploaded data."""
    return service_at(document, PORTS, "maintidoc-ui", initialize)


def service_at(document, ports, bucket, initialize=False):
    """Construct the local-owner clients for a caller-verified backend."""
    try:
        env = dict(line.split("=", 1) for line in (ROOT / ".env.s1").read_text().splitlines() if "=" in line)
        runtime = json.loads((ROOT / "data/phase1/s1/environment.json").read_text(encoding="utf-8"))
        database = Postgres(f"host=127.0.0.1 port={ports['MAINTIDOC_S4_PG_PORT']} "
                            "dbname=maintidoc user=maintidoc password=" + env["POSTGRES_PASSWORD"])
        objects = Objects(f"127.0.0.1:{ports['MAINTIDOC_S4_MINIO_PORT']}", env["MINIO_ROOT_USER"],
                          env["MINIO_ROOT_PASSWORD"], bucket=bucket)
        principals = {SUBJECT: Principal(frozenset({GROUP}), True), "denied": Principal(frozenset({"other"}))}
        # Explicit per-document allowance (default 50; Searchline 110 uses explicit override).
        page_cap, _ = resolve_page_cap(document)
        config = Config(max_pages=page_cap, **runtime)
        allowed_families = set(FINAL_FAMILIES)
        ingestion = IngestionService(database, objects, principals, {GROUP, "other"}, allowed_families, config)
        index = IndexService(ingestion, VectorStore(f"http://127.0.0.1:{ports['MAINTIDOC_S4_QDRANT_PORT']}"))
        if initialize:
            ingestion.initialize()
            index.initialize()
        return index
    except IngestionError:
        raise
    except Exception:
        raise IngestionError("STORAGE_UNAVAILABLE") from None


STRUCTURAL_VARIABLE = "MAINTIDOC_STRUCTURAL_EXTRACTION"


def structural_extraction(environ=None):
    """R10 (owner decision 2026-12-21): new builds use the R5 structural extraction (corpus B).

    Set MAINTIDOC_STRUCTURAL_EXTRACTION=0 to build with the original extraction (corpus A).
    Reads of existing generations never depend on this setting.
    """
    env = os.environ if environ is None else environ
    value = env.get(STRUCTURAL_VARIABLE, "1")
    if value not in {"0", "1"}:
        raise IngestionError("INVALID_CONFIG")
    return value == "1"


def structural_service(index):
    """Return a build service with the exact R5 arm-B configuration (r5_compare.build)."""
    from dataclasses import replace
    from maintidoc.chunk_representation import STRUCTURE_POLICY
    from maintidoc.context_index import ContextIndexConfig, ContextIndexService, STRUCTURE_SCHEMA
    from maintidoc.ingestion.structure import SCHEMA
    if not isinstance(index, IndexService) or not isinstance(index.ingestion.config, Config):
        return index
    index.ingestion.config = replace(index.ingestion.config, schema_revision=SCHEMA,
                                     enhanced_layout=True, structural_catalogue_rows=True)
    return ContextIndexService(index.ingestion, index.vectors, ContextIndexConfig(
        schema_revision=STRUCTURE_SCHEMA, representation_policy=STRUCTURE_POLICY))


def ready_service(document):
    start_services()
    for attempt in range(20):
        try:
            return service(document, initialize=True)
        except IngestionError as error:
            if error.code != "STORAGE_UNAVAILABLE" or attempt == 19:
                raise
            time.sleep(1)


def record_catalogue(document, record, root=ROOT):
    """Project the verified job result; preserve the previous source catalogue."""
    directory = root / MAINTENANCE
    with catalogue_lock(directory):
        path = directory / "catalogue.json"
        previous = path.read_bytes()
        catalogue = json.loads(previous)
        entry = next(d for d in catalogue["documents"] if d["sha256"] == document["sha256"])
        assigned_family = equipment_type_for_document(entry) or entry.get("equipment_type") or LEGACY_FAMILY
        history = list(entry.get("equipment_type_history") or [])
        old_tag = entry.get("equipment_type")
        if old_tag and old_tag != assigned_family and old_tag not in history:
            history.append(old_tag)
        entry.update(status="INGESTED_AND_INDEXED_LOCAL_DEMO" if record["status"] == "INDEXED" else "INGESTED_LOCAL_DEMO",
                     authorized_groups=[GROUP], equipment_type=assigned_family,
                     equipment_type_history=history,
                     authorization_status="Fixed local owner demonstration profile; not production IAM.",
                     redistribution_status=entry.get("redistribution_status", REDISTRIBUTION_LOCAL_ONLY),
                     processing={key: record[key] for key in ("generation_id", "index_id", "index_counts", "namespace", "per_run_max_pages", "default_page_cap", "page_cap_override", "updated_at") if key in record},
                     processing_evidence=(LIVE / document["sha256"] / "state.json").as_posix(),
                     streamlit_status="CURRENT_SERVICE_VIEW",
                     configuration_note="Explicit per-document page cap (default 50; override recorded when total > 50). No silent truncation.")
        catalogue.update(updated_at=datetime.now(ZoneInfo("Africa/Casablanca")).isoformat(), change="CHG-0086")
        history = directory / "catalogue_history"
        history.mkdir(exist_ok=True)
        (history / (uuid.uuid4().hex + ".json")).write_bytes(previous)
        with tempfile.NamedTemporaryFile(dir=directory, delete=False, suffix=".tmp") as output:
            output.write((json.dumps(catalogue, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
            output.flush()
            os.fsync(output.fileno())
            temporary = output.name
        os.replace(temporary, path)


def require_active_catalogue_root(root):
    # The live adapter always uses the fixed application services. A separate
    # filesystem catalogue does not create a separate backend.
    if Path(root).resolve() != ROOT.resolve():
        raise IngestionError("INVALID_CONFIG")


@observed('ingestion.process')
def process(document, with_index=True, root=ROOT):
    return process_active(document, with_index, root, ready_service)


def process_active(document, with_index, root, connect):
    require_active_catalogue_root(root)
    document = current_document(document, root)
    directory = job_directory(document, root)
    with catalogue_lock(directory):
        previous = state(document, root) or {}
        assigned_family = equipment_type_for_document(document)
        if assigned_family not in FINAL_FAMILIES:
            raise IngestionError("INVALID_METADATA")
        page_cap, cap_override = resolve_page_cap(document)
        record = dict(previous, source_sha256=document["sha256"], source_pages=document["pages"],
                      namespace=PROJECT, subject=SUBJECT, authorized_groups=[GROUP],
                      equipment_type=assigned_family,
                      equipment_type_history=list(dict.fromkeys(list(document.get("equipment_type_history") or []) + ([previous["equipment_type"]] if previous.get("equipment_type") in LEGACY_VALIDATION_TAGS else []))),
                      default_page_cap=DEFAULT_MAX_PAGES,
                      per_run_max_pages=page_cap,
                      page_cap_override=cap_override,
                      status="RUNNING")
        record.pop("error", None)
        publish_state(directory, record)
        try:
            index = connect(document)
            if structural_extraction():
                index = structural_service(index)
                if isinstance(index, IndexService):
                    index.ingestion.initialize()
                    index.initialize()
            request = Request(document_id="ui-" + document["sha256"], version="local-source-1",
                              equipment_type=assigned_family, authorized_groups=(GROUP,),
                              usage_authorization=document.get("usage_authorization", "Owner-authorized local maintenance demonstration"))
            with span('ingestion.extract_and_persist') as observation:
                report = index.ingestion.ingest(SUBJECT, request, read_registered_source(document, root))
                observation.count(result_count=len(report['elements']))
                observation.reference('generation_ref',report['generation_id'])
            retain_index = previous.get("status") == "INDEXED" and previous.get("generation_id") == report["generation_id"]
            if not retain_index:
                record.pop("index_id", None)
                record.pop("index_counts", None)
            record.update(generation_id=report["generation_id"], status="INDEXED" if retain_index else "INGESTED",
                          extracted_elements=len(report["elements"]), ingestion_manifest=report["manifest"])
            publish_state(directory, record)
            if with_index:
                with span('index.prepare') as index_observation:
                    index_observation.reference('generation_ref',report['generation_id'])
                    manifest = index.build(SUBJECT, report["generation_id"])
                    index_observation.reference('index_ref',manifest["index_id"])
                record.update(index_id=manifest["index_id"], status="INDEXED", index_counts=manifest["counts"])
                publish_state(directory, record)
            record_catalogue(document, state(document, root), root)
            return record
        except Exception as error:
            code = error.code if isinstance(error, IngestionError) else str(error) if isinstance(error, ManualImportError) else "PROCESSING_FAILED"
            record.update(status="FAILED", error=code)
            publish_state(directory, record)
            raise IngestionError(code) from None


def load_live(document, root=ROOT):
    """Always consult current service authority; a saved job is not an ACL cache."""
    require_active_catalogue_root(root)
    document = current_document(document, root)
    job = state(document, root)
    if not job or not job.get("generation_id"):
        return None
    index = service(document)
    report = index.ingestion.report(SUBJECT, job["generation_id"])
    source = index.ingestion.source(SUBJECT, job["generation_id"])
    if digest(source) != document["sha256"]:
        raise IngestionError("CONSISTENCY_FAILED")
    elements = []
    records = {}
    indexed = job.get("status") == "INDEXED" and bool(job.get("index_id"))
    if indexed:
        for kind in COLLECTIONS:
            for point in index.read(SUBJECT, job["index_id"], kind):
                if point.payload["generation_id"] != job["generation_id"] or point.payload["source_sha256"] != document["sha256"]:
                    raise IngestionError("CONSISTENCY_FAILED")
                records[point.payload["element_id"]] = {"point_id": str(point.id), "vector_sha256": point.payload["vector_sha256"]}
    for original in report["elements"]:
        kind = modality(original)
        if kind is None:
            continue
        element = dict(original, kind=kind)
        if indexed:
            if element["element_id"] not in records:
                raise IngestionError("CONSISTENCY_FAILED")
            element.update(records[element["element_id"]])
        elements.append(element)
    # Check current authority again after building the page's read model.
    index.ingestion.source(SUBJECT, job["generation_id"])
    bundle = dict(source_name=document.get("original_filename", Path(document["path"]).name),
                  source_sha256=document["sha256"], counts=counts(elements), elements=elements,
                  index_id=job.get("index_id"), indexed=indexed, live=True,
                  recorded_date=job["updated_at"][:10], document_id=report["elements"][0]["document_id"],
                  ingestion_manifest=report["manifest"])
    return bundle, source
