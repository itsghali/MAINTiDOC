import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

with open('data/benchmarks/embeddings/multidoc_confirmation/corpus_units.jsonl', 'r', encoding='utf-8') as f:
    for line in f:
        u = json.loads(line)
        doc = u.get('doc_id')
        if doc != 'hon-ia-ppe-132074':
            print(f"=== {u['unit_id']} | {doc} | Page {u['page']} | {u['section']} ===")
            print(u['text'])
            print()

