"""Build R5 indexes in dedicated stores and compare source-judged passage recall."""

import argparse
from collections import Counter
from dataclasses import replace
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts/phase1"))

import manual_processing as active
from maintidoc.chunk_representation import STRUCTURE_POLICY
from maintidoc.context_index import ContextIndexConfig, ContextIndexService, STRUCTURE_SCHEMA
from maintidoc.indexing.model import vector_hash, modality
from maintidoc.indexing.vectors import COLLECTIONS, selector
from maintidoc.ingestion.model import IngestionError, Request, digest
from maintidoc.ingestion.structure import SCHEMA, expand_context
from r5_fixtures import CASES, make_fixtures


PROJECT = "maintidoc-r5"
PORTS = {"MAINTIDOC_S4_PG_PORT": "15525", "MAINTIDOC_S4_MINIO_PORT": "19525",
         "MAINTIDOC_S4_CONSOLE_PORT": "19526", "MAINTIDOC_S4_QDRANT_PORT": "16525"}
SERVICES = (("postgres", "pgdata", "5432", "15525"),
            ("minio", "objects", "9000", "19525"), ("qdrant", "vectors", "6333", "16525"))


def verify_stores():
    for name, volume, internal, external in SERVICES:
        rendered = subprocess.check_output(
            ["docker", "inspect", "--format",
             "{{json .Config.Labels}}\t{{json .NetworkSettings.Ports}}\t{{json .Mounts}}",
             f"{PROJECT}-{name}-1"], text=True
        )
        labels, ports, mounts = map(json.loads, rendered.strip().split("\t"))
        if (labels["com.docker.compose.project"] != PROJECT
                or labels["com.docker.compose.service"] != name
                or ports.get(internal + "/tcp") != [{"HostIp": "127.0.0.1", "HostPort": external}]
                or [(m["Type"], m.get("Name")) for m in mounts] != [("volume", f"{PROJECT}_{volume}")]):
            raise RuntimeError(f"R5 isolation check failed for {name}")
    os.environ.update(MAINTIDOC_NETWORK_PROFILE="local-v1",
                      MAINTIDOC_ALLOWED_PORTS="16525,19525",
                      MAINTIDOC_ALLOWED_POSTGRES_PORTS="15525")


def live_snapshot():
    documents = active.documents()
    files = [active.ROOT / active.MAINTENANCE / "catalogue.json"]
    files += [active.job_directory(doc) / "state.json" for doc in documents]
    index = active.service(documents[0])
    with index.ingestion.database.read_connection() as connection:
        rows = connection.execute(
            """SELECT a.document_id, a.index_id, r.extraction_generation
               FROM s2_active_indexes a JOIN s2_index_runs r USING (index_id)
               ORDER BY a.document_id"""
        ).fetchall()
    return {"files": {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in files if p.is_file()},
            "pointers": rows}


def save(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def baseline(document):
    state = active.state(document)
    if state["status"] != "INDEXED":
        raise RuntimeError("Expected a live indexed baseline")
    index = active.service(document)
    manifest = index._active(active.SUBJECT, state["index_id"])[0]["manifest"]
    generation = state["generation_id"]
    report = index.ingestion.report(active.SUBJECT, generation)
    if manifest["extraction_generation"] != generation:
        raise RuntimeError("Live state/generation mismatch")
    return index, manifest, report, {"source": "existing active", "ingestion_seconds": None}


def build(run_id, key, arm, document, source):
    started = time.monotonic()
    index = active.service_at(document, PORTS, "maintidoc-r5")
    if arm == "B":
        index.ingestion.config = replace(index.ingestion.config, schema_revision=SCHEMA,
                                         enhanced_layout=True, structural_catalogue_rows=True)
        index = ContextIndexService(index.ingestion, index.vectors, ContextIndexConfig(
            schema_revision=STRUCTURE_SCHEMA, representation_policy=STRUCTURE_POLICY
        ))
    index.ingestion.initialize()
    index.initialize()
    request = Request(f"r5-{run_id}-{arm}-{key}", "local-r5-1", active.FAMILY,
                      (active.GROUP,), "Authorized local R5 comparison")
    report = index.ingestion.ingest(active.SUBJECT, request, source)
    extracted = time.monotonic()
    print(f"  extracted {report['generation_id']}", flush=True)
    manifest = index.build(active.SUBJECT, report["generation_id"])
    result = {"source": "isolated build", "ingestion_seconds": extracted - started,
              "index_seconds": time.monotonic() - extracted}
    return index, manifest, report, result


def measure(index, manifest, report, result, document_bytes):
    points = index.read(active.SUBJECT, manifest["index_id"], "text")
    if index.ingestion.source(active.SUBJECT, report["generation_id"]) != document_bytes:
        raise RuntimeError("Source readback differs")
    try:
        index.read("denied", manifest["index_id"], "text")
    except IngestionError as error:
        if error.code != "ACCESS_DENIED":
            raise
    else:
        raise RuntimeError("Unexpected cross-group access")
    collection = index.vectors.client.get_collection(COLLECTIONS["text"][0])
    ocr = report["manifest"]["extraction"]["ocr"]
    return dict(result, index_id=manifest["index_id"], generation_id=report["generation_id"],
                document_id=manifest["document_id"], version=manifest["version"],
                source_sha256=manifest["source_sha256"], counts=manifest["counts"],
                authorized_groups=manifest["authorized_groups"], dimensions=collection.config.params.vectors.size,
                distance=str(collection.config.params.vectors.distance.value),
                vector_bytes_float32=sum(manifest["counts"][k] * spec[1] * 4
                                         for k, spec in COLLECTIONS.items()),
                verified_payload_json_bytes=sum(len(json.dumps(p.payload).encode()) for p in points),
                ocr_routes=[{k: e[k] for k in ("page", "region", "device", "seconds") if k in e} for e in ocr],
                encoding=manifest["execution"], denied_group=True,
                extraction_config={k: report["manifest"]["config"].get(k)
                                   for k in ("schema_revision", "enhanced_layout", "structural_catalogue_rows")})


def normalize(text):
    return " ".join(text.casefold().split())


def matches(items, requirements):
    return [any(e["page"] == page and all(normalize(term) in normalize(e["text"]) for term in words)
                for e in items) for page, words in requirements]


def dense_indexes(bindings, questions, path):
    source = next(iter(bindings.values()))[1]["models"]
    for _, manifest, _, _ in bindings.values():
        candidate = manifest["models"]
        if candidate["models"]["bge"]["files"] != source["models"]["bge"]["files"]:
            raise RuntimeError("BGE generations are incompatible")
        if candidate["config"]["max_text_tokens"] != 1024:
            raise RuntimeError("Index token limits are incompatible")
    # Reuse the pinned offline encoder in its configured isolated runtime.
    from maintidoc.indexing.encoder import encode
    index = next(iter(bindings.values()))[0]
    encoded = encode(source["config"], index.ingestion, questions, [])
    for vector in encoded["text"]:
        vector_hash(vector, 1024)
    save(path, {"bge": source["models"]["bge"]["files"], "normalization": "L2",
                "pooling_config_sha256": source["models"]["bge"]["files"]["1_Pooling/config.json"],
                "max_text_tokens": 1024, "dimensions": 1024, "distance": "Cosine",
                "query_execution": encoded["execution"]})
    return encoded["text"]


def evaluate(bindings, vectors, fixtures, cases=CASES):
    results = []
    for (case, cohort, key, question, requirements), vector in zip(cases, vectors, strict=True):
        record = {"case": case, "cohort": cohort, "question": question, "requirements": requirements}
        for arm in ("A", "B"):
            fused = []
            for (candidate_arm, name), (index, manifest, report, _) in bindings.items():
                if candidate_arm != arm or ((name in fixtures and name != "mx") != (cohort == "independent")):
                    continue
                filt = selector(manifest["index_id"], manifest["document_id"], manifest["version"],
                                report["generation_id"], manifest["authorized_groups"])
                from qdrant_client.models import SearchParams
                hits = index.vectors.client.query_points(
                    COLLECTIONS["text"][0], query=vector, query_filter=filt,
                    search_params=SearchParams(exact=True), limit=10, with_payload=True,
                ).points
                fused += [(hit.score, name, hit.payload, report["elements"]) for hit in hits]
            fused.sort(key=lambda item: (-item[0], item[2]["element_id"]))
            top = fused[:10]
            correct_source = bindings[(arm, key)][2]["elements"]
            ranked = [e for _, name, e, _ in top if name == key]
            context = pack(top, arm, key)
            retrieved = {}
            for k in (1, 3, 5, 10):
                prefix = [e for _, name, e, _ in top[:k] if name == key]
                retrieved[k] = matches(prefix, requirements)
            record[arm] = {"extracted": matches(correct_source, requirements),
                           "indexable": matches([e for e in correct_source if modality(e) == "text"], requirements),
                           "recall_at": retrieved, "context_coverage": matches(context, requirements),
                           "page_recall_at_10": sorted({e["page"] for e in ranked}),
                           "top": [{"source": name, "page": e["page"], "id": e["element_id"], "score": score}
                                   for score, name, e, _ in top],
                           "context": [{"page": e["page"], "id": e["element_id"], "text": e["text"]}
                                       for e in context]}
        results.append(record)
    return results


def pack(top, arm, target):
    kept = {}
    remaining = 4200
    for _, name, element, elements in top[:3]:
        if len(element["text"]) <= remaining:
            kept[(name, element["element_id"])] = element
            remaining -= len(element["text"])
    if arm == "B":
        for _, name, element, elements in top[:3]:
            for extra in expand_context(element, elements, max_items=8, max_chars=4200):
                identity = (name, extra["element_id"])
                if (identity not in kept and len(kept) < 8 and modality(extra) == "text"
                        and len(extra["text"]) <= remaining):
                    kept[identity] = extra
                    remaining -= len(extra["text"])
    return [dict(item, evaluation_source=name) for (name, _), item in kept.items()
            if target is None or name == target]


def stored_reports(run_id):
    """Read completed and failed candidate extractions without opening model assets."""
    local = {d["sha256"][:8]: d for d in active.documents()}
    isolated = active.service_at({"pages": 1}, PORTS, "maintidoc-r5")
    with isolated.ingestion.database.read_connection() as connection:
        rows = connection.execute(
            """SELECT g.document_id, g.generation_id, g.status, r.index_id, r.status AS index_status
               FROM s1_generations g LEFT JOIN s2_index_runs r ON g.generation_id=r.extraction_generation
               WHERE left(g.document_id, length(%s)) = %s""",
            ("r5-" + run_id + "-", "r5-" + run_id + "-"),
        ).fetchall()
    found = {}
    for row in rows:
        arm, key = row["document_id"][len(run_id) + 4:].split("-", 1)
        if row["status"] == "EXTRACTED":
            report = isolated.ingestion.report(active.SUBJECT, row["generation_id"])
            found[(arm, key)] = (isolated, row["index_id"], row["index_status"], report)
    for key, document in local.items():
        index, manifest, report, _ = baseline(document)
        found[("A", key)] = (index, manifest["index_id"], "ACTIVE", report)
    return found


def word_tokens(text):
    return set(re.findall(r"[^\W_]+(?:-[^\W_]+)*", normalize(text)))


def edit_distance(expected, observed):
    previous = list(range(len(observed) + 1))
    for i, first in enumerate(expected, start=1):
        current = [i]
        for j, second in enumerate(observed, start=1):
            current.append(min(current[-1] + 1, previous[j] + 1,
                               previous[j - 1] + (first != second)))
        previous = current
    return previous[-1]


def ocr_metrics(found):
    expected = "Banc HX - inspection Code HX-917. Jeu nominal 2,5 mm. Pression nominale : 7 bar."
    rows = {}
    for (arm, key), (_, _, _, report) in found.items():
        if key not in {"hx", "scan"}:
            continue
        page = 3 if key == "hx" else 1
        lines = sorted((e for e in report["elements"] if e["page"] == page
                        and e["element_type"] == "ocr_text"), key=lambda e: (e["bbox"][1], e["bbox"][0]))
        observed = " ".join(e["text"] for e in lines)
        chars = len(normalize(expected))
        errors = edit_distance(normalize(expected), normalize(observed))
        rows[f"{arm}-{key}"] = {
            "page": page, "expected_characters": chars, "character_errors": errors,
            "normalized_cer": errors / chars, "lines": len(lines),
            "anchors": {term: normalize(term) in normalize(observed)
                        for term in ("HX-917", "2,5", "7", "mm", "bar")},
        }
    return rows


def fixture_tables(found):
    expected = {
        "mx": [(2, ["Connector", "REF-4107", "MX-41"]), (2, ["Seal", "REF-4108", "MX-41"]),
               (2, ["Cover", "REF-4109", "MX-41"])],
        "hx": [(1, ["Goupille", "HX-813", "12"]), (1, ["Douille", "HX-814", "16"]),
               (2, ["Bride", "HX-815", "24"]), (2, ["Capot", "HX-816", "30"])],
    }
    table_checks = {}
    for (arm, key), (_, _, _, report) in found.items():
        if key not in expected:
            continue
        checks = []
        for page, values in expected[key]:
            table_rows = [e for e in report["elements"] if e["page"] == page
                          and e.get("chunk_kind") == "table_row" and e["cells"] == values]
            full_tables = [e for e in report["elements"] if e["page"] == page
                           and e["element_type"] == "table" and values in e.get("cells", [])]
            checks.append({"page": page, "expected_cells": values,
                           "table_representation": [e["element_id"] for e in full_tables],
                           "independent_rows": [e["element_id"] for e in table_rows]})
        table_checks[f"{arm}-{key}"] = checks
    return table_checks


def stored_audit(run_id, path):
    found = stored_reports(run_id)
    verified, metadata = {}, {}
    for (arm, key), (index, index_id, status, report) in found.items():
        if status == "ACTIVE":
            verified[(arm, key)] = [point.payload for point in index.read(active.SUBJECT, index_id, "text")]
        kinds = Counter(e.get("chunk_kind", e["element_type"]) for e in report["elements"])
        extraction = report["manifest"]["extraction"]
        metadata[f"{arm}-{key}"] = {
            "index_status": status, "index_id": index_id, "generation": report["generation_id"],
            "extraction_seconds": extraction["seconds"], "kinds": kinds,
            "implementation_sha256": report["manifest"]["implementation_sha256"],
            "source_sha256": report["manifest"]["source_sha256"],
            "ocr_peak_allocated_bytes": max((r.get("peak_allocated_bytes", 0)
                                             for r in extraction["ocr"]), default=0),
            "ocr_calls": len(extraction["ocr"]),
            "ocr_reused": sum(bool(r.get("model_reused")) for r in extraction["ocr"]),
            "ocr_weight_receipts": [r.get("weights") for r in extraction["ocr"][:1]],
        }
    results = []
    for case, cohort, key, question, requirements in CASES:
        row = {"case": case, "cohort": cohort, "requirements": requirements}
        for arm in ("A", "B"):
            if (arm, key) not in found:
                continue
            target = found[(arm, key)][3]["elements"]
            terms = word_tokens(question)
            ranked = []
            for (side, name), passages in verified.items():
                if side != arm or ((name in {"hx", "scan"}) != (cohort == "independent")):
                    continue
                elements = found[(arm, name)][3]["elements"]
                for passage in passages:
                    tokens = word_tokens(passage["text"])
                    score = len(terms & tokens) / max(1, len(tokens)) ** .5
                    if score:
                        ranked.append((score, name, passage, elements))
            ranked.sort(key=lambda result: (-result[0], result[1], result[2]["element_id"]))
            source_ranked = lambda k: [e for _, name, e, _ in ranked[:k] if name == key]
            row[arm] = {
                "evidence": [
                    [{"id": e["element_id"], "text": e["text"], "bbox": e["bbox"]}
                     for e in target if matches([e], [requirement])[0]][:3]
                    for requirement in requirements
                ],
                "extracted": matches(target, requirements),
                "lexical_recall_at": {k: matches(source_ranked(k), requirements)
                                      for k in (1, 3, 5, 10)} if (arm, key) in verified else None,
                "lexical_context_coverage": matches(pack(ranked, arm, key), requirements)
                if (arm, key) in verified else None,
            }
        results.append(row)
    save(path, {"corpus_bindings": metadata, "ocr": ocr_metrics(found),
                "fixture_tables": fixture_tables(found), "cases": results})


def answer_inputs(run_id, output):
    found = stored_reports(run_id)
    comparison = json.loads((output / "comparison.json").read_text(encoding="utf-8"))
    verified = {}
    for (arm, key), (index, index_id, status, report) in found.items():
        if status == "ACTIVE":
            points = index.read(active.SUBJECT, index_id, "text")
            verified[(arm, key)] = ({p.payload["element_id"]: p.payload for p in points}, report)
    for case in comparison:
        for arm in ("A", "B"):
            ranked = []
            for hit in case[arm]["top"]:
                by_id, report = verified[(arm, hit["source"])]
                ranked.append((hit["score"], hit["source"], by_id[hit["id"]], report["elements"]))
            case[arm]["answer_context"] = [
                {key: e[key] for key in ("evaluation_source", "source_sha256", "page", "element_id", "text")}
                for e in pack(ranked, arm, None)
            ]
    save(output / "answer-input.json", comparison)


def retry_ranking(run_id, output):
    found = stored_reports(run_id)
    common_keys = {key for arm, key in found
                   if all(found.get((side, key), (None, None, None))[2] == "ACTIVE"
                          for side in ("A", "B"))}
    bindings = {}
    for (arm, key), (index, index_id, _, report) in found.items():
        if key not in common_keys:
            continue
        index.read(active.SUBJECT, index_id, "text")
        manifest = index._active(active.SUBJECT, index_id)[0]["manifest"]
        bindings[(arm, key)] = (index, manifest, report, {})
    cases = [case for case in CASES if case[2] in common_keys]
    if not cases:
        raise RuntimeError("No paired active indexes")
    vectors = dense_indexes(bindings, [case[3] for case in cases], output / "embedding-resume.json")
    save(output / "comparison-resume.json", {
        "paired_documents": sorted(common_keys), "excluded_cases": [c[0] for c in CASES if c not in cases],
        "cases": evaluate(bindings, vectors, {"mx", "hx", "scan"}, cases),
    })


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True)
    parser.add_argument("--audit-stored", action="store_true")
    parser.add_argument("--answer-input", action="store_true")
    parser.add_argument("--resume-ranking", action="store_true")
    args = parser.parse_args()
    if not args.run.isascii() or not args.run.replace("-", "").isalnum():
        parser.error("Use an ASCII alphanumeric run name with optional hyphens")
    verify_stores()
    output = ROOT / "data/phase7/s2/recovery" / ("r5-" + args.run)
    if args.answer_input:
        answer_inputs(args.run, output)
        return
    if args.resume_ranking:
        retry_ranking(args.run, output)
        return
    if args.audit_stored:
        stored_audit(args.run, output / "stored-audit.json")
        save(output / "active-readback.json", live_snapshot())
        return
    output.mkdir()
    fixtures = make_fixtures(output)
    save(output / "cases.json", CASES)
    before = live_snapshot()
    save(output / "active-before.json", before)
    bindings, receipts = {}, {}
    try:
        local = {doc["sha256"][:8]: doc for doc in active.documents()}
        corpus = {}
        for key in ("eddfe61d", "caec09fa", "33a6a299", "c370dbd7"):
            doc = local[key]
            corpus[key] = (doc, active.read_registered_source(doc))
        for key, path in fixtures.items():
            import pymupdf
            with pymupdf.open(path) as doc:
                corpus[key] = ({"pages": len(doc)}, path.read_bytes())
        for key, (doc, raw) in corpus.items():
            for arm in ("A", "B"):
                print(f"{arm} {key}", flush=True)
                try:
                    binding = baseline(doc) if arm == "A" and key in local else build(
                        args.run, key, arm, doc, raw
                    )
                    receipts[f"{arm}-{key}"] = measure(*binding, raw)
                    bindings[(arm, key)] = binding
                except IngestionError as error:
                    receipts[f"{arm}-{key}"] = {"error": error.code}
                save(output / "indexes.json", receipts)
        if all((arm, case[2]) in bindings for arm in ("A", "B") for case in CASES):
            vectors = dense_indexes(bindings, [case[3] for case in CASES], output / "embedding.json")
            save(output / "comparison.json", evaluate(bindings, vectors, fixtures))
    finally:
        after = live_snapshot()
        save(output / "active-after.json", after)
        if before != after:
            raise RuntimeError("Active catalogue or pointers changed during comparison")


if __name__ == "__main__":
    main()
