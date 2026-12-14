"""Isolated live ingestion of the previously staged, approved Series PDF."""

from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import socket
import subprocess
from tempfile import NamedTemporaryFile
from types import SimpleNamespace
from uuid import uuid4

from maintidoc.ingestion.model import IngestionError
from maintidoc.observability import observed
from s4_dependency_review import SERIES_SHA256


PROJECT = "maintidoc-series-3000-dec02-rehearsal"
REGISTRATION = "series-3000-dec02-rehearsal-20261213T154900745284Z"
BUCKET = "maintidoc-series-3000-dec02"
ENGINE = "npipe:////./pipe/dockerDesktopLinuxEngine"
SERVICES = {
    "postgres": ("pgdata", "/var/lib/postgresql", {"5432": "MAINTIDOC_S4_PG_PORT"}),
    "minio": ("objects", "/data", {"9000": "MAINTIDOC_S4_MINIO_PORT", "9001": "MAINTIDOC_S4_CONSOLE_PORT"}),
    "qdrant": ("vectors", "/qdrant/storage", {"6333": "MAINTIDOC_S4_QDRANT_PORT"}),
}
FIXTURES = {"text-series": (35, ("s3kal2",)),
            "control-series-icon": (23, ("test pass icon", "every second"))}


def require(condition, code="REHEARSAL_BACKEND_IDENTITY_MISMATCH"):
    if not condition:
        raise IngestionError(code)


class LocalBackend:
    def __init__(self, root, project=PROJECT):
        from manual_processing import PORTS, PROJECT as ACTIVE_PROJECT

        require(project in (PROJECT, ACTIVE_PROJECT))
        self.project = project
        self.root = root
        self.ports = PORTS.copy()
        self.environment = dict(os.environ, **self.ports)
        self.environment.pop("DOCKER_CONTEXT", None)
        self.command = ["docker", "--host", ENGINE]
        self.compose = ["compose", "-p", project, "--env-file", str(root / ".env.s1"),
                        "-f", str(root / "docker/s4.yaml"),
                        "-f", str(root / "docker/presentation.override.yaml")]

    def run(self, *args):
        try:
            result = subprocess.run([*self.command, *args], cwd=self.root, env=self.environment,
                                    capture_output=True, check=True, timeout=150)
        except subprocess.CalledProcessError:
            code = "DEDICATED_STACK_START_FAILED" if "up" in args else "DOCKER_IDENTITY_QUERY_FAILED"
            raise IngestionError(code) from None
        except (OSError, subprocess.TimeoutExpired):
            raise IngestionError("REHEARSAL_DOCKER_UNAVAILABLE") from None
        return result.stdout.decode("utf-8")

    def expected_ports(self, mapping):
        return {f"{target}/tcp": [{"HostIp": "127.0.0.1", "HostPort": self.ports[key]}]
                for target, key in mapping.items()}

    def verify_config(self, config):
        require(config["name"] == self.project and set(config["services"]) == set(SERVICES))
        require(set(config["volumes"]) == {item[0] for item in SERVICES.values()})
        for service, (volume, target, ports) in SERVICES.items():
            definition = config["services"][service]
            storage = config["volumes"][volume]
            require(storage["name"] == f"{self.project}_{volume}" and not storage.get("external")
                    and storage.get("driver", "local") == "local" and not storage.get("driver_opts"))
            require([(mount["type"], mount["source"], mount["target"], mount.get("read_only", False))
                     for mount in definition["volumes"]] == [("volume", volume, target, False)])
            published = {f"{item['target']}/{item['protocol']}":
                         [{"HostIp": item.get("host_ip"), "HostPort": str(item["published"])}]
                         for item in definition["ports"]}
            require(len(definition["ports"]) == len(ports) and published == self.expected_ports(ports)
                    and definition.get("network_mode") == "bridge")

    def verify_volumes(self, *, ready):
        expected = {f"{self.project}_{volume}": volume for volume, _, _ in SERVICES.values()}
        if not ready:
            available = set(self.run("volume", "ls", "--format", "{{.Name}}").splitlines())
            expected = {name: volume for name, volume in expected.items() if name in available}
        if not expected:
            return
        records = json.loads(self.run("volume", "inspect", *expected))
        require(len(records) == len(expected) and {row["Name"] for row in records} == set(expected),
                "DEDICATED_VOLUME_MISSING")
        for record in records:
            labels = record["Labels"] or {}
            require(record["Driver"] == "local" and not record["Options"]
                    and labels.get("com.docker.compose.project") == self.project
                    and labels.get("com.docker.compose.volume") == expected[record["Name"]])

    def inspect(self, *, ready):
        discovered = {}
        for service in SERVICES:
            ids = self.run(*self.compose, "ps", "--all", "--quiet", service).splitlines()
            if not ids and not ready:
                continue
            require(len(ids) == 1)
            discovered[service] = ids[0]
        inventory = self.inspect_containers(discovered, ready=ready)
        self.verify_volumes(ready=ready or self.project != PROJECT)
        return inventory

    def inspect_containers(self, ids, *, ready):
        if not ids:
            return {}
        # Keep environment variables, health log contents and credentials out of inspection output.
        template = ("{{json .Id}}\n{{json .Config.Labels}}\n{{json .Mounts}}\n"
                    "{{json .HostConfig.PortBindings}}\n{{json .NetworkSettings.Ports}}\n"
                    "{{json .State.Running}}")
        lines = self.run("inspect", "--type", "container", "--format", template, *ids.values()).splitlines()
        require(len(lines) == 6 * len(ids))
        inventory = {}
        for offset, (service, identifier) in enumerate(ids.items()):
            volume, destination, ports = SERVICES[service]
            identity, labels, mounts, configured, published, running = map(
                json.loads, lines[offset * 6:offset * 6 + 6])
            bindings = self.expected_ports(ports)
            name = f"{self.project}_{volume}"
            require(identity.startswith(identifier) and labels.get("com.docker.compose.project") == self.project
                    and labels.get("com.docker.compose.service") == service)
            require([(mount["Type"], mount.get("Name"), mount["Destination"], mount["RW"])
                     for mount in mounts] == [("volume", name, destination, True)])
            require(configured == bindings and (not ready or running is True))
            if running:
                require(isinstance(published, dict)
                        and {port: hosts for port, hosts in published.items() if hosts} == bindings)
            inventory[service] = {"container": identity, "volume": name, "running": running,
                                  "ports": bindings}
        return inventory

    @observed('rehearsal.backend_identity')
    def verify(self, original):
        require(set(original) == set(SERVICES))
        require(self.inspect_containers({key: item["container"] for key, item in original.items()},
                                        ready=True) == original)
        self.verify_volumes(ready=True)

    def start(self):
        self.verify_config(json.loads(self.run(*self.compose, "config", "--format", "json")))
        previous = self.inspect(ready=False)
        with ExitStack() as stack:
            for key, (_, _, ports) in SERVICES.items():
                if previous.get(key, {}).get("running"):
                    continue
                for setting in ports.values():
                    listener = stack.enter_context(socket.socket())
                    if os.name == "nt":
                        listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                    try:
                        listener.bind(("127.0.0.1", int(self.ports[setting])))
                    except OSError:
                        raise IngestionError("SHARED_DEMO_PORT_UNAVAILABLE") from None
        self.run(*self.compose, "up", "-d", "--wait", "--wait-timeout", "80",
                 "--no-recreate", "--pull", "never", "--no-build")
        running = self.inspect(ready=True)
        require(all(running[key]["container"] == record["container"] for key, record in previous.items()))
        # Only stop containers this launcher started. A deliberately running rehearsal stays running.
        to_stop = [record["container"] for key, record in running.items()
                   if not previous.get(key, {}).get("running")]
        return running, to_stop


def staged_source(root, evidence, review):
    from manual_import import MAINTENANCE, read_registered_source
    from manual_processing import documents

    staged = evidence / REGISTRATION
    proof = json.loads((staged / "report.json").read_bytes())
    catalogue = staged / MAINTENANCE / "catalogue.json"
    require(proof["status"] == "ISOLATED_REGISTRATION_VERIFIED"
            and proof["source"]["sha256"] == SERIES_SHA256
            and proof["approval_sha256"] == review.get("approval_sha256")
            and staged.resolve() == root.resolve() / "data" / "phase6" / "s4" / REGISTRATION
            and catalogue.resolve().is_relative_to(staged.resolve())
            and sha256(catalogue.read_bytes()).hexdigest() == proof["isolated_catalogue_sha256"],
            "REHEARSAL_REGISTRATION_MISMATCH")
    entries = documents(staged)
    require(len(entries) == 1 and entries[0]["sha256"] == SERIES_SHA256 and entries[0]["pages"] == 43,
            "REHEARSAL_REGISTRATION_MISMATCH")
    return entries[0], read_registered_source(entries[0], staged)


def verify_index(index, extraction, manifest):
    from manual_processing import GROUP, SUBJECT
    from maintidoc.assistant.grounding import normalized
    from maintidoc.ingestion.model import digest

    generation, index_id = extraction["generation_id"], manifest["index_id"]
    row, _ = index._active(SUBJECT, index_id)
    require(row["source_sha256"] == SERIES_SHA256 and row["document_id"] == "ui-" + SERIES_SHA256
            and str(row["extraction_generation"]) == generation and row["authorized_groups"] == [GROUP]
            and digest(index.ingestion.source(SUBJECT, generation)) == SERIES_SHA256,
            "REHEARSAL_INDEX_MISMATCH")
    elements = extraction["elements"]
    require(extraction["manifest"]["pages"] == 43
            and all(type(element["page"]) is int and 1 <= element["page"] <= 43 for element in elements),
            "REHEARSAL_INDEX_MISMATCH")
    texts = index.read(SUBJECT, index_id, "text")
    visuals = index.read(SUBJECT, index_id, "visual")
    counts = {"text": len(texts), "visual": len(visuals)}
    require(counts == manifest["counts"] and all(counts.values()), "REHEARSAL_INDEX_MISMATCH")
    matches = {}
    for case, (page, anchors) in FIXTURES.items():
        passages = {point.payload["element_id"]: normalized(point.payload["text"]).casefold()
                    for point in texts if point.payload["page"] == page}
        matches[case] = {anchor: [element for element, text in passages.items() if anchor in text]
                         for anchor in anchors}
    require(all(elements for case in matches.values() for elements in case.values()),
            "REHEARSAL_EXPECTED_PASSAGE_MISSING")
    for read in (lambda: index.read("denied", index_id, "text"),
                 lambda: index.ingestion.source("denied", generation)):
        try:
            read()
        except IngestionError as error:
            if error.code != "ACCESS_DENIED":
                raise
        else:
            raise IngestionError("REHEARSAL_ACCESS_DENIAL_MISSING")
    return dict(document_id=row["document_id"], generation_id=generation, index_id=index_id,
                counts=counts, expected_passages=matches, authorized_groups=[GROUP], other_group_refused=True)


def verify_application(document, index_evidence, connect, output, *, benchmark=False):
    import assistant_service as app
    from run_s4_pilot import normalized, run_live, verified_cases
    from s4_recovery_evidence import traceable
    from manual_import import read_registered_source

    cases = [case for case in verified_cases(application_controls=True)[0]
             if case["id"] in {*FIXTURES, "control-missing-series-reference"}]
    require(len(cases) == 3, "REHEARSAL_APPLICATION_CASES_MISSING")

    def current_document(selected):
        require(selected == document, "REHEARSAL_REGISTRATION_MISMATCH")
        read_registered_source(document, output.parent / REGISTRATION)
        return document

    def service(selected):
        require(selected == document, "REHEARSAL_REGISTRATION_MISMATCH")
        return connect(selected)

    def verify(row):
        if not row["expected_decision_met"] or row["mcp_calls"] != 0:
            return "REHEARSAL_WRONG_DECISION"
        if not row["expected_answer"]:
            return None if row["safe_non_answer"] else "REHEARSAL_UNSAFE_NON_ANSWER"
        if not all(row["fact_anchors_found"]) or not row["expected_page_cited"]:
            return "REHEARSAL_EXPECTED_ANSWER_MISSING"
        # The quote and the statement must each contain the expected source facts.
        # Retain the original trial for the separate semantic review.
        page, anchors = FIXTURES[row["case"]]
        quotes = " ".join(normalized(citation["quote"]).casefold() for citation in row["citations"]
                          if citation["source_sha256"] == SERIES_SHA256 and citation["page"] == page)
        if not all(traceable(citation) for citation in row["citations"]) or not all(anchor in quotes for anchor in anchors):
            return "REHEARSAL_CITATION_NOT_VERIFIED"

    processing = SimpleNamespace(documents=lambda: [document], service=service, current_document=current_document,
                                 state=lambda selected: dict(index_evidence, status="INDEXED")
                                 if selected == document else None)
    output.mkdir()
    tracked = {case: tuple((SERIES_SHA256, element)
                           for element in sorted({element for matches in anchors.values() for element in matches}))
               for case, anchors in index_evidence.get("expected_passages", {}).items()}
    try:
        if benchmark:
            comparative = benchmark_application(cases, output, processing, verify, tracked)
            return {"status": "BENCHMARK_REVIEW_PENDING", "comparison": comparative}, []
        result = run_live(cases, output, verify=verify, processing=processing,
                          tracked=tracked, stop_on_failure=False)
    finally:
        app.shutdown_runtime()
    return {key: result[key] for key in ("status", "executions")}, result["results"]


def benchmark_application(cases, output, processing, verify, tracked):
    from run_s4_pilot import percentile, run_live

    comparison = {}
    profiles = [('legacy-10', 10, False), *((f'depth-{n}', n, True) for n in (0, 5, 10, 20))]
    for label, depth, expanded in profiles:
        rows = []
        for case in cases:
            for mode in ("cold", "warm"):
                path = output / f"{label}-{case['id']}-{mode}"
                path.mkdir()
                trial = run_live([case], path, processing=processing, verify=verify, tracked=tracked,
                                 rerank_depth=depth, expanded_bilingual=expanded,
                                 cold_runtime=mode == "cold", stop_on_failure=False)
                rows.extend(dict(row, temperature=mode, trial_path=str(path.relative_to(output)))
                            for row in trial["results"])
        warm = [row for row in rows if row["temperature"] == "warm"]
        completed_warm = [row["wall_seconds"] for row in warm if row["status"] == "COMPLETE"]
        comparison[label] = dict(trials=rows, passes=sum(row["status"] == "COMPLETE" for row in rows),
                                 depth=depth, expanded_bilingual=expanded, warm_trials=len(warm),
                                 warm_failures=len(warm) - len(completed_warm),
                                 pilot_warm_p95_seconds=percentile(completed_warm, 0.95))
    return comparison


def reuse_index(index, evidence, approval):
    from manual_processing import SUBJECT
    from maintidoc.ingestion import model

    for path in sorted(evidence.glob("rt08-asset-recovery-*.json"), reverse=True):
        recorded = json.loads(path.read_bytes())
        row = recorded.get("series_rehearsal") or {}
        if (row.get("index_status") == "ISOLATED_INDEX_VERIFIED" and row.get("backend_project") == PROJECT
                and row.get("minio_bucket") == BUCKET
                and (recorded.get("series_source_review") or {}).get("approval_sha256") == approval):
            generation = row["generation_id"]
            source = index.ingestion.report(SUBJECT, generation)
            current, _ = index._active(SUBJECT, row["index_id"])
            manifest = current["manifest"]
            implementation = sha256(b"".join(file.read_bytes() for file in
                                             sorted(Path(model.__file__).parent.glob("*.py")))).hexdigest()
            require(source["manifest"]["config"] == index.ingestion.config.manifest()
                    and source["manifest"]["implementation_sha256"] == implementation
                    and manifest["models"] == index.config.manifest()
                    and manifest["counts"] == row["counts"], "REHEARSAL_REUSE_IDENTITY_MISMATCH")
            return source, manifest, path.name
    return None


def run(root, evidence, review, report, check_storage, output, *, benchmark=False, compare_reranking=False):
    from manual_import import MAINTENANCE, catalogue_lock
    from manual_processing import FAMILY, GROUP, SUBJECT, documents, job_directory, service_at
    from maintidoc.ingestion import Request

    def active_files():
        files = [root / MAINTENANCE / "catalogue.json"]
        files.extend(job_directory(entry, root) / "state.json" for entry in documents(root))
        return {path: sha256(path.read_bytes()).hexdigest() if path.is_file() else None for path in files}

    with catalogue_lock(evidence / "series-3000-live-rehearsal"):
        before = active_files()
        document, raw = staged_source(root, evidence, review)
        check_storage()
        backend = LocalBackend(root)
        bindings, to_stop = backend.start()
        report.update(backend_project=PROJECT, backend_bindings=bindings, minio_bucket=BUCKET)
        try:
            check_storage()
            backend.verify(bindings)
            index = service_at(document, backend.ports, BUCKET)
            previous = reuse_index(index, evidence, review["approval_sha256"])
            if previous is None:
                require(not benchmark, "VERIFIED_REHEARSAL_INDEX_REQUIRED")
                index = service_at(document, backend.ports, BUCKET, initialize=True)
                request = Request(document_id="ui-" + SERIES_SHA256, version="local-source-1",
                                  equipment_type=FAMILY, authorized_groups=(GROUP,),
                                  usage_authorization=document["usage_authorization"])
                extraction = index.ingestion.ingest(SUBJECT, request, raw)
                check_storage()
                backend.verify(bindings)
                manifest = index.build(SUBJECT, extraction["generation_id"])
            else:
                extraction, manifest, reference = previous
                report["reused_verified_index"] = reference
            check_storage()
            backend.verify(bindings)
            report.update(verify_index(index, extraction, manifest))
            report["index_status"] = "ISOLATED_INDEX_VERIFIED"

            def connect(selected):
                backend.verify(bindings)
                return service_at(selected, backend.ports, BUCKET)

            check_storage()
            report["application"], trials = verify_application(document, report, connect, output, benchmark=benchmark)
            report["application"]["trials"] = []
            for row in trials:
                trial = output / f"{row['case']}-text_only.json"
                report["application"]["trials"].append(
                    {"case": row["case"], "status": row["status"], "error": row.get("error"),
                     "evidence": trial.relative_to(root).as_posix(),
                     "sha256": sha256(trial.read_bytes()).hexdigest()})
            if compare_reranking:
                check_storage()
                report["reranking_comparison"], _ = verify_application(
                    document, report, connect, output.with_suffix(".comparison"), benchmark=True)
            require(benchmark or (report["application"]["status"] == "PILOT_COMPLETE" and len(trials) == 3),
                    "REHEARSAL_APPLICATION_GATE_FAILED")
        finally:
            report["active_catalogue_and_jobs_unchanged"] = active_files() == before
            if to_stop:
                try:
                    backend.verify(bindings)
                    backend.run("container", "stop", *to_stop)
                except IngestionError as error:
                    report["cleanup_error"] = error.code
        require(report["active_catalogue_and_jobs_unchanged"], "ACTIVE_CATALOGUE_CHANGED_DURING_REHEARSAL")
        require("cleanup_error" not in report, "REHEARSAL_CLEANUP_NOT_VERIFIED")
        report["status"] = "BENCHMARK_REVIEW_PENDING" if benchmark else "ISOLATED_REHEARSAL_VERIFIED"


def withdraw_catalogue_entry(root, document):
    """Withdraw only this registration and preserve the full pre-withdrawal projection."""
    from manual_import import MAINTENANCE, catalogue_lock

    directory = root / MAINTENANCE
    with catalogue_lock(directory):
        path = directory / "catalogue.json"
        previous = path.read_bytes()
        catalogue = json.loads(previous)
        matches = [entry for entry in catalogue["documents"] if entry["sha256"] == SERIES_SHA256]
        require(len(matches) == 1 and all(matches[0][field] == document[field]
                                         for field in ("document_id", "path", "registered_at")),
                "SERIES_PROJECTION_CHANGED_DURING_PUBLICATION")
        catalogue["documents"] = [entry for entry in catalogue["documents"] if entry["sha256"] != SERIES_SHA256]
        history = directory / "catalogue_history"
        history.mkdir(exist_ok=True)
        require(history.resolve().is_relative_to(directory.resolve()), "INVALID_CATALOGUE")
        with (history / (uuid4().hex + ".json")).open("xb") as stream:
            stream.write(previous)
        with NamedTemporaryFile(dir=directory, delete=False, suffix=".tmp") as stream:
            stream.write((json.dumps(catalogue, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(stream.name, path)


def publish(root, evidence, review, rehearsal, report, check_storage):
    """Publish this source only after the current launcher has verified the rehearsal."""
    from manual_import import catalogue_lock, register_pdf
    from manual_processing import PROJECT as ACTIVE_PROJECT, SUBJECT, documents, job_directory
    from manual_processing import process_active, service_at, state
    from s4_dependency_review import review_series
    from s4_live_checks import verify_series_authority

    require(rehearsal.get("status") == "ISOLATED_REHEARSAL_VERIFIED", "SERIES_REHEARSAL_REQUIRED")
    document, raw = staged_source(root, evidence, review)
    document_id = "ui-" + SERIES_SHA256

    def other_documents():
        return [(entry, sha256((job_directory(entry, root) / "state.json").read_bytes()).hexdigest()
                 if state(entry, root) else None)
                for entry in documents(root) if entry["sha256"] != SERIES_SHA256]

    with catalogue_lock(evidence / "series-3000-live-publication"):
        before = other_documents()
        require(all(entry["sha256"] != SERIES_SHA256 for entry in documents(root))
                and state(document, root) is None, "SERIES_ACTIVE_PARTIAL_STATE_REVIEW_REQUIRED")
        check_storage()
        backend = LocalBackend(root, ACTIVE_PROJECT)
        bindings, _ = backend.start()
        report["backend_bindings"] = bindings

        def connect(selected):
            require(selected["sha256"] == SERIES_SHA256, "REHEARSAL_REGISTRATION_MISMATCH")
            backend.verify(bindings)
            return service_at(selected, backend.ports, "maintidoc-ui")

        # A previous registration may have left a durable authority block or an index.
        # Only a clean source publication is eligible for this path.
        index = connect(document)
        with index.ingestion.database.connection() as connection:
            existing = connection.execute(
                "SELECT 1 FROM s1_documents WHERE document_id=%s UNION ALL "
                "SELECT 1 FROM s3_document_policy WHERE document_id=%s", (document_id, document_id)).fetchone()
        require(existing is None, "SERIES_ACTIVE_PARTIAL_STATE_REVIEW_REQUIRED")
        registered = register_pdf(raw, document["original_filename"], True, root)
        require(registered["created"], "SERIES_ACTIVE_PARTIAL_STATE_REVIEW_REQUIRED")
        target = registered["document"]
        try:
            check_storage()
            job = process_active(target, True, root, connect)
            check_storage()
            current = review_series(root, evidence)
            require(current["state"] == "LOCAL_SOURCE_READY_LIVE_ACL_PENDING"
                    and current["approval_sha256"] == review["approval_sha256"]
                    and job["index_id"] == rehearsal["index_id"]
                    and job["generation_id"] == rehearsal["generation_id"]
                    and job["index_counts"] == rehearsal["counts"], "SERIES_PUBLICATION_MISMATCH")
            authority = verify_series_authority(SimpleNamespace(service=connect), current)
            require(other_documents() == before, "OTHER_CATALOGUE_ENTRIES_CHANGED_DURING_PUBLICATION")
        except (Exception, KeyboardInterrupt):
            # Preserve the failed job, source, vectors and evidence for review.
            # Withdraw the catalogue projection only after the server-side block.
            try:
                index = connect(target)
                with index.ingestion.database.connection() as connection:
                    stored = connection.execute("SELECT 1 FROM s1_documents WHERE document_id=%s",
                                                (document_id,)).fetchone()
                if stored:
                    index.change_access(SUBJECT, document_id, ())
                withdraw_catalogue_entry(root, target)
                report["rollback"] = "SOURCE_WITHDRAWN"
            except Exception:
                report["rollback"] = "REQUIRES_OWNER_REVIEW"
            raise
        report.update(authority, status="PUBLISHED_AND_AUTHORITY_VERIFIED", document_id=document_id,
                      counts=job["index_counts"], other_documents_unchanged=True)
        return current
