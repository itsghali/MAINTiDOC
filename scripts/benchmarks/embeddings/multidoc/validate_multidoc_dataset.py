import os
import json
import hashlib
from collections import Counter

BASE_DIR = r"C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC"
BENCH_DIR = os.path.join(BASE_DIR, "data", "benchmarks", "embeddings", "multidoc_confirmation")
RAW_DIR = os.path.join(BENCH_DIR, "raw")
DOCS_PATH = os.path.join(BENCH_DIR, "documents.json")
CORPUS_PATH = os.path.join(BENCH_DIR, "corpus_units.jsonl")
QUERIES_PATH = os.path.join(BENCH_DIR, "queries.jsonl")

def get_file_sha256(filepath):
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def validate():
    print("=" * 70)
    print("MAINTiDOC Multi-Document Dataset Validation")
    print("=" * 70)

    # 1. Validate documents.json
    assert os.path.exists(DOCS_PATH), f"Missing {DOCS_PATH}"
    with open(DOCS_PATH, "r", encoding="utf-8") as f:
        docs = json.load(f)
    print(f"[OK] documents.json loaded: {len(docs)} documents.")
    assert len(docs) == 5, f"Expected 5 documents, got {len(docs)}"

    doc_ids = set()
    for d in docs:
        doc_id = d["document_id"]
        doc_ids.add(doc_id)
        assert "title" in d
        assert "page_count" in d
        assert "unit_count" in d
        assert "primary_language" in d
        assert "sha256" in d
        print(f"  - {d['document_id']}: {d['title']} ({d['page_count']}p, {d['unit_count']} units, lang={d['primary_language']})")

    # 2. Validate corpus_units.jsonl
    assert os.path.exists(CORPUS_PATH), f"Missing {CORPUS_PATH}"
    corpus_units = {}
    doc_unit_counts = Counter()
    with open(CORPUS_PATH, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            if not line.strip():
                continue
            u = json.loads(line)
            uid = u["unit_id"]
            assert uid not in corpus_units, f"Duplicate unit_id '{uid}' at line {line_num}"
            assert "text" in u and len(u["text"]) > 0, f"Empty text in unit {uid}"
            assert "doc_id" in u, f"Missing doc_id in unit {uid}"
            assert u["doc_id"] in doc_ids, f"Unknown doc_id '{u['doc_id']}' in unit {uid}"
            assert "page" in u, f"Missing page in unit {uid}"
            corpus_units[uid] = u
            doc_unit_counts[u["doc_id"]] += 1

    print(f"\n[OK] corpus_units.jsonl loaded: {len(corpus_units)} unique units.")
    assert len(corpus_units) == 234, f"Expected 234 corpus units, got {len(corpus_units)}"
    for doc_id, count in doc_unit_counts.items():
        print(f"  - {doc_id}: {count} units")

    # 3. Validate queries.jsonl
    assert os.path.exists(QUERIES_PATH), f"Missing {QUERIES_PATH}"
    queries = []
    query_ids = set()
    lang_counter = Counter()
    cat_counter = Counter()
    doc_query_counter = Counter()
    orphan_units = set()

    with open(QUERIES_PATH, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            if not line.strip():
                continue
            q = json.loads(line)
            qid = q["query_id"]
            assert qid not in query_ids, f"Duplicate query_id '{qid}' at line {line_num}"
            query_ids.add(qid)
            assert "query_text" in q and len(q["query_text"]) > 0
            assert "query_language" in q
            assert "query_category" in q
            assert "relevant_units" in q

            lang = q["query_language"]
            lang_counter[lang] += 1
            cat_counter[q["query_category"]] += 1
            doc_query_counter[q.get("doc_id", "unknown")] += 1

            for rel_uid, grade in q["relevant_units"].items():
                if rel_uid not in corpus_units:
                    orphan_units.add((qid, rel_uid))
                assert grade in [1, 2], f"Invalid relevance grade {grade} in query {qid}"

            queries.append(q)

    print(f"\n[OK] queries.jsonl loaded: {len(queries)} unique queries.")
    assert len(queries) == 155, f"Expected 155 queries, got {len(queries)}"
    assert len(orphan_units) == 0, f"Found orphan units referenced in queries: {orphan_units}"
    print("[OK] Referential integrity: 100% of referenced target units exist in corpus.")

    print("\nQuery Distribution by Document:")
    for doc_id, count in doc_query_counter.items():
        print(f"  - {doc_id}: {count} queries")

    print("\nQuery Distribution by Language:")
    for lang, count in lang_counter.items():
        pct = (count / len(queries)) * 100
        print(f"  - {lang}: {count} ({pct:.1f}%)")

    fr_pct = (lang_counter["fr"] / len(queries)) * 100
    assert fr_pct >= 50.0, f"French language share {fr_pct:.1f}% is below mandatory 50% target"
    print(f"[OK] French share = {fr_pct:.1f}% >= 50.0% mandatory requirement.")

    print("\nQuery Distribution by Category:")
    for cat, count in cat_counter.most_common():
        print(f"  - {cat}: {count}")

    print("\n" + "=" * 70)
    print("ALL VALIDATION CHECKS PASSED PERFECTLY!")
    print("=" * 70)

if __name__ == "__main__":
    validate()

