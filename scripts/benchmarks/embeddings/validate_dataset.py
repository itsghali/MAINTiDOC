import os
import json
import sys

DATA_DIR = r"C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\embeddings\hon_ia_ppe_132074"
CORPUS_PATH = os.path.join(DATA_DIR, "corpus_units.jsonl")
QUERIES_PATH = os.path.join(DATA_DIR, "queries.jsonl")

def validate_dataset():
    print(f"Validating dataset integrity...")
    assert os.path.exists(CORPUS_PATH), f"Corpus not found: {CORPUS_PATH}"
    assert os.path.exists(QUERIES_PATH), f"Queries not found: {QUERIES_PATH}"

    # Load corpus
    units = {}
    with open(CORPUS_PATH, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            u = json.loads(line)
            uid = u.get("unit_id")
            assert uid, f"Line {idx} missing unit_id"
            assert uid not in units, f"Duplicate unit_id: {uid}"
            assert len(u.get("text", "").strip()) > 0, f"Empty text in unit: {uid}"
            assert isinstance(u.get("page"), int) and 1 <= u["page"] <= 76, f"Invalid page in unit: {uid}"
            units[uid] = u

    print(f"Corpus validated: {len(units)} units cleanly indexed.")

    # Load and validate queries
    query_ids = set()
    total_relevant_pairs = 0
    with open(QUERIES_PATH, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            q = json.loads(line)
            qid = q.get("query_id")
            assert qid, f"Line {idx} missing query_id"
            assert qid not in query_ids, f"Duplicate query_id: {qid}"
            query_ids.add(qid)

            text = q.get("query_text", "").strip()
            assert len(text) > 5, f"Query {qid} text is empty or too short"

            lang = q.get("query_language")
            assert lang in ("fr", "en"), f"Invalid query language {lang} in {qid}"

            rel = q.get("relevant_units", {})
            assert len(rel) > 0, f"Query {qid} has no relevant units assigned"

            has_direct_answer = False
            for uid, grade in rel.items():
                assert uid in units, f"Query {qid} references non-existent unit {uid}"
                assert grade in (1, 2), f"Query {qid} unit {uid} has invalid grade {grade} (must be 1 or 2)"
                if grade == 2:
                    has_direct_answer = True
                total_relevant_pairs += 1

            assert has_direct_answer, f"Query {qid} lacks a primary relevant unit (grade 2)"

            # Check pages
            pages = q.get("relevant_pages", [])
            assert len(pages) > 0, f"Query {qid} missing relevant_pages"
            for p in pages:
                assert 1 <= p <= 76, f"Query {qid} references invalid page {p}"

    print(f"Queries validated: {len(query_ids)} queries, {total_relevant_pairs} relevant judgments.")
    print(f"ALL DATASET INTEGRITY CHECKS PASSED PERFECTLY!")

if __name__ == "__main__":
    validate_dataset()

