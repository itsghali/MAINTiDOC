import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

docs = set()
with open('data/benchmarks/embeddings/multidoc_confirmation/corpus_units.jsonl', 'r', encoding='utf-8') as f:
    for line in f:
        u = json.loads(line)
        doc = u.get('doc_id') or u.get('document_id')
        docs.add(doc)

print("Unique document IDs in corpus_units.jsonl:", docs)

with open('data/benchmarks/embeddings/multidoc_confirmation/corpus_units.jsonl', 'r', encoding='utf-8') as f:
    for line in f:
        u = json.loads(line)
        doc = u.get('doc_id') or u.get('document_id')
        if "hon" not in str(doc).lower():
            print(f"{u['unit_id']} | {doc} | p.{u.get('page')} | {u.get('section')} | {u.get('char_count')} chars")
