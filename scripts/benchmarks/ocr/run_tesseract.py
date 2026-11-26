#!/usr/bin/env python3
"""
scripts/benchmarks/ocr/run_tesseract.py

Executes Tesseract OCR 5.x on all 44 MAINTiDOC benchmark samples.
Captures:
- Extracted text
- Word confidences
- Per-page inference latency
- Peak RAM usage
Outputs saved to: data/benchmarks/ocr/outputs/tesseract/<sample_id>.json
"""

import os
import sys
import time
import json
import psutil
from PIL import Image
import pytesseract

ANNOTATIONS_FILE = "data/benchmarks/ocr/ground_truth/annotations.jsonl"
OUTPUT_DIR = "data/benchmarks/ocr/outputs/tesseract"

def run_benchmark():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if not os.path.exists(ANNOTATIONS_FILE):
        print(f"ERROR: Annotations file not found: {ANNOTATIONS_FILE}")
        sys.exit(1)

    with open(ANNOTATIONS_FILE, "r", encoding="utf-8") as f:
        samples = [json.loads(line) for line in f if line.strip()]

    print(f"=== Running Tesseract OCR Benchmark on {len(samples)} samples ===")
    tesseract_version = str(pytesseract.get_tesseract_version())
    print(f"Tesseract Version: {tesseract_version}")

    # Warm-up run on first sample
    if samples:
        warmup_img = Image.open(samples[0]["image_path"])
        _ = pytesseract.image_to_string(warmup_img, lang="fra+eng", config="--psm 3")

    results_summary = []
    process = psutil.Process()

    for idx, sample in enumerate(samples, 1):
        sample_id = sample["sample_id"]
        img_path = sample["image_path"]
        lang = "fra+eng" if sample.get("language") == "fr" else "eng"

        out_file = os.path.join(OUTPUT_DIR, f"{sample_id}.json")
        print(f"[{idx}/{len(samples)}] Processing {sample_id} (lang={lang})...")

        try:
            img = Image.open(img_path)
            start_ram = process.memory_info().rss / (1024 * 1024)

            t0 = time.perf_counter()
            # Perform OCR
            text = pytesseract.image_to_string(img, lang=lang, config="--psm 3")
            data = pytesseract.image_to_data(img, lang=lang, config="--psm 3", output_type=pytesseract.Output.DICT)
            latency_ms = (time.perf_counter() - t0) * 1000.0

            end_ram = process.memory_info().rss / (1024 * 1024)
            peak_ram = max(start_ram, end_ram)

            # Extract confidence scores
            confidences = [int(c) for c in data.get("conf", []) if str(c).lstrip("-").isdigit() and int(c) >= 0]
            avg_conf = float(sum(confidences) / len(confidences)) if confidences else 0.0

            output_record = {
                "sample_id": sample_id,
                "model": "Tesseract OCR",
                "version": tesseract_version,
                "engine_type": "CPU",
                "device": "cpu",
                "status": "SUCCESS",
                "language": lang,
                "config": "--psm 3",
                "latency_ms": round(latency_ms, 2),
                "peak_ram_mb": round(peak_ram, 2),
                "peak_vram_mb": 0.0,
                "confidence_avg": round(avg_conf, 2),
                "text": text,
                "word_count": len(text.split()),
                "char_count": len(text),
                "timestamp": time.time()
            }

            with open(out_file, "w", encoding="utf-8") as out_f:
                json.dump(output_record, out_f, ensure_ascii=False, indent=2)

            results_summary.append(output_record)
            print(f"  -> Success: {output_record['char_count']} chars, {latency_ms:.1f} ms")

        except Exception as e:
            print(f"  -> FAILED on {sample_id}: {e}")
            output_record = {
                "sample_id": sample_id,
                "model": "Tesseract OCR",
                "version": tesseract_version,
                "status": "FAILED",
                "error": str(e),
                "text": "",
                "latency_ms": 0.0,
                "peak_ram_mb": 0.0,
                "peak_vram_mb": 0.0,
                "timestamp": time.time()
            }
            with open(out_file, "w", encoding="utf-8") as out_f:
                json.dump(output_record, out_f, ensure_ascii=False, indent=2)

    print(f"\nTesseract OCR completed. Processed {len(results_summary)}/{len(samples)} samples successfully.")

if __name__ == "__main__":
    run_benchmark()

