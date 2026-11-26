"""Read-only checks plus idempotent re-submission of an existing local UI job."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import uuid

from manual_processing import ROOT, SUBJECT, documents, job_directory, load_live, process, service, state
from maintidoc.ingestion.model import IngestionError


def main():
    sha = sys.argv[1]
    document = next(d for d in documents() if d["sha256"] == sha)
    before = state(document)
    assert before["status"] == "INDEXED", "Process the source before verification"
    initial, source = load_live(document)
    old_points = {e["element_id"]: (e["point_id"], e["vector_sha256"]) for e in initial["elements"]}
    repeated = process(document, with_index=True)
    current, repeated_source = load_live(document)
    assert repeated["generation_id"] == before["generation_id"]
    assert repeated["index_id"] == before["index_id"]
    assert current["counts"] == initial["counts"] and source == repeated_source
    assert old_points == {e["element_id"]: (e["point_id"], e["vector_sha256"]) for e in current["elements"]}
    client = service(document)
    denied = {}
    operations = {
        "report": lambda: client.ingestion.report("denied", repeated["generation_id"]),
        "source": lambda: client.ingestion.source("denied", repeated["generation_id"]),
        "text_points": lambda: client.read("denied", repeated["index_id"], "text"),
        "visual_points": lambda: client.read("denied", repeated["index_id"], "visual"),
    }
    for name, operation in operations.items():
        try:
            operation()
        except IngestionError as error:
            assert error.code == "ACCESS_DENIED", (name, error.code)
            denied[name] = error.code
        else:
            raise AssertionError("Unexpected access: " + name)
    # Existing active manifest, verified by build without re-encoding.
    manifest = client.build(SUBJECT, repeated["generation_id"])
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60)
    at.session_state["active_manual"] = sha
    at.run()
    assert not at.exception, list(at.exception)
    metrics = {m.label: m.value for m in at.metric if m.label != "Points enregistrés"}
    assert metrics["Pages du manuel"] == str(document["pages"])
    assert metrics["Points texte"] == f'{current["counts"]["text"]:,}'.replace(",", " ")
    assert metrics["Points visuels"] == str(current["counts"]["visual"])
    at.selectbox(key="element_type").set_value("page").run()
    assert not at.exception
    assert at.selectbox(key="page_number").options == [f"Page {page}" for page in range(1, document["pages"] + 1)]
    assert not any("Validation · 77" in e.label for e in at.expander)
    result = dict(recorded_at=datetime.now(timezone.utc).isoformat(), change="CHG-0086",
                  source_sha256=sha, source_bytes=len(source), counts=current["counts"],
                  generation_id=repeated["generation_id"], index_id=repeated["index_id"],
                  idempotent_ids_hashes_and_counts=True, denied=denied,
                  execution=manifest["execution"], ui_metrics=metrics,
                  ui_uses_selected_live_source=True, historical_suite_rerun=False)
    destination = job_directory(document) / ("verification-" + uuid.uuid4().hex + ".json")
    with destination.open("x", encoding="utf-8") as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
    print(json.dumps({"verification": destination.relative_to(ROOT).as_posix(), "counts": current["counts"],
                      "denied": denied, "ui_metrics": metrics}, ensure_ascii=False))


if __name__ == "__main__":
    main()
