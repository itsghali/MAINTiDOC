import json
import os
from PIL import Image

ASSETS_DIR = r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\visual_encoder\assets"
MANIFEST_PATH = r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\visual_encoder\visual_assets.jsonl"
QUERIES_PATH = r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\visual_encoder\queries.jsonl"
GROUND_TRUTH_PATH = r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\visual_encoder\ground_truth.jsonl"

def validate():
    print("=== STARTING VISUAL DATASET INTEGRITY VALIDATION ===")
    errors = []

    # 1. Validate Visual Assets
    if not os.path.exists(MANIFEST_PATH):
        errors.append(f"Missing manifest file: {MANIFEST_PATH}")
        return False, errors

    visual_ids = set()
    visual_records = {}
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            if not line.strip():
                continue
            rec = json.loads(line)
            v_id = rec.get("visual_id")
            if not v_id:
                errors.append(f"Line {line_num} in manifest missing visual_id")
                continue
            if v_id in visual_ids:
                errors.append(f"Duplicate visual_id in manifest: {v_id}")
            visual_ids.add(v_id)
            visual_records[v_id] = rec

            # Verify image file on disk
            img_path = os.path.join(ASSETS_DIR, f"{v_id}.png")
            if not os.path.exists(img_path):
                errors.append(f"Visual asset {v_id} file does not exist at {img_path}")
            else:
                sz = os.path.getsize(img_path)
                if sz == 0:
                    errors.append(f"Visual asset {v_id} is 0 bytes: {img_path}")
                try:
                    with Image.open(img_path) as im:
                        im.verify()
                except Exception as e:
                    errors.append(f"Corrupted image for {v_id}: {e}")

    print(f"Validated {len(visual_ids)} visual assets on disk.")

    # 2. Validate Queries
    if not os.path.exists(QUERIES_PATH):
        errors.append(f"Missing queries file: {QUERIES_PATH}")
        return False, errors

    query_ids = set()
    with open(QUERIES_PATH, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            if not line.strip():
                continue
            q = json.loads(line)
            qid = q.get("query_id")
            if not qid:
                errors.append(f"Line {line_num} in queries missing query_id")
                continue
            if qid in query_ids:
                errors.append(f"Duplicate query_id in queries: {qid}")
            query_ids.add(qid)
            if not q.get("query_text"):
                errors.append(f"Query {qid} missing query_text")
            if not q.get("query_language") in ["fr", "en"]:
                errors.append(f"Query {qid} invalid language: {q.get('query_language')}")

    print(f"Validated {len(query_ids)} queries.")

    # 3. Validate Ground Truth
    if not os.path.exists(GROUND_TRUTH_PATH):
        errors.append(f"Missing ground truth file: {GROUND_TRUTH_PATH}")
        return False, errors

    gt_query_ids = set()
    with open(GROUND_TRUTH_PATH, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            if not line.strip():
                continue
            gt = json.loads(line)
            qid = gt.get("query_id")
            if not qid:
                errors.append(f"Line {line_num} in ground_truth missing query_id")
                continue
            if qid in gt_query_ids:
                errors.append(f"Duplicate query_id in ground_truth: {qid}")
            gt_query_ids.add(qid)

            rel_visuals = gt.get("relevant_visual_ids", {})
            if not rel_visuals:
                errors.append(f"Query {qid} has no relevant visual IDs")
            
            # Check every relevant visual exists in corpus
            has_positive = False
            for v_id, grade in rel_visuals.items():
                if v_id not in visual_ids:
                    errors.append(f"Query {qid} references unknown visual_id: {v_id}")
                if grade not in [0, 1, 2]:
                    errors.append(f"Query {qid} has invalid grade {grade} for {v_id}")
                if grade > 0:
                    has_positive = True
            
            if not has_positive:
                errors.append(f"Query {qid} has no positive relevant visual (all grades <= 0)")

    print(f"Validated {len(gt_query_ids)} ground truth records.")

    # Check alignment between queries and ground truth
    if query_ids != gt_query_ids:
        errors.append(f"Query IDs mismatch between queries ({len(query_ids)}) and ground_truth ({len(gt_query_ids)})")

    if errors:
        print(f"\nVALIDATION FAILED with {len(errors)} errors:")
        for err in errors:
            print(f"  - {err}")
        return False, errors
    else:
        print("\nALL INTEGRITY CHECKS PASSED PERFECTLY!")
        return True, []

if __name__ == "__main__":
    success, errs = validate()
    if not success:
        exit(1)

