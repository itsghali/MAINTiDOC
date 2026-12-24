#!/usr/bin/env python3
"""
scripts/benchmarks/ocr/run_easyocr.py

Executes EasyOCR 1.7.2 with GPU acceleration (RTX 3070 8GB) on all 44 MAINTiDOC samples.
Model weights are loaded from: <model root>\ocr\easyocr (maintidoc.config, MAINTIDOC_MODEL_ROOT)
Captures:
- Extracted text
- Word and line bounding boxes
- Confidences
- Inference latency per page (median, p95)
- Peak system RAM
- Peak GPU VRAM
Outputs saved to: data/benchmarks/ocr/outputs/easyocr/<sample_id>.json
"""

import os
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
import sys
import time
import json
import psutil
import torch
import easyocr

ANNOTATIONS_FILE = "data/benchmarks/ocr/ground_truth/annotations.jsonl"
OUTPUT_DIR = "data/benchmarks/ocr/outputs/easyocr"
MODEL_DIR = str(MODEL_ROOT / "ocr/easyocr")

def run_benchmark():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if not os.path.exists(ANNOTATIONS_FILE):
        print(f"ERROR: Annotations file not found: {ANNOTATIONS_FILE}")
        sys.exit(1)

    with open(ANNOTATIONS_FILE, "r", encoding="utf-8") as f:
        samples = [json.loads(line) for line in f if line.strip()]

    print(f"=== Running EasyOCR Benchmark on {len(samples)} samples ===")
    cuda_available = torch.cuda.is_available()
    device_name = torch.cuda.get_device_name(0) if cuda_available else "CPU"
    print(f"EasyOCR Version: {easyocr.__version__}")
    print(f"Device: {device_name} (CUDA={cuda_available})")
    print(f"Model Storage: {MODEL_DIR}")

    # Initialize EasyOCR Reader with GPU
    t_init_start = time.perf_counter()
    reader = easyocr.Reader(['fr', 'en'], gpu=cuda_available, model_storage_directory=MODEL_DIR, download_enabled=False)
    startup_time_ms = (time.perf_counter() - t_init_start) * 1000.0
    print(f"EasyOCR initialized in {startup_time_ms:.1f} ms")

    # Warm-up run on first sample
    if samples and cuda_available:
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        _ = reader.readtext(samples[0]["image_path"])

    process = psutil.Process()
    results_summary = []

    for idx, sample in enumerate(samples, 1):
        sample_id = sample["sample_id"]
        img_path = sample["image_path"]

        out_file = os.path.join(OUTPUT_DIR, f"{sample_id}.json")
        print(f"[{idx}/{len(samples)}] Processing {sample_id}...")

        try:
            if cuda_available:
                torch.cuda.empty_cache()
                torch.cuda.reset_peak_memory_stats()

            start_ram = process.memory_info().rss / (1024 * 1024)
            t0 = time.perf_counter()

            # Execute OCR: returns list of (bbox, text, prob)
            detections = reader.readtext(img_path, detail=1, paragraph=False)

            latency_ms = (time.perf_counter() - t0) * 1000.0
            end_ram = process.memory_info().rss / (1024 * 1024)
            peak_ram = max(start_ram, end_ram)

            peak_vram = (torch.cuda.max_memory_allocated() / (1024 * 1024)) if cuda_available else 0.0

            # Reconstruct text and extract confidences
            extracted_lines = []
            confidences = []
            boxes_data = []

            for det in detections:
                box, text_part, conf = det
                text_part = text_part.strip()
                if text_part:
                    extracted_lines.append(text_part)
                    confidences.append(float(conf))
                    boxes_data.append({
                        "box": [[int(coord) for coord in pt] for pt in box],
                        "text": text_part,
                        "confidence": round(float(conf), 4)
                    })

            full_text = "\n".join(extracted_lines)
            avg_conf = float(sum(confidences) / len(confidences)) if confidences else 0.0

            output_record = {
                "sample_id": sample_id,
                "model": "EasyOCR",
                "version": easyocr.__version__,
                "detector": "CRAFT",
                "recognizer": "latin_g2",
                "device": "cuda:0" if cuda_available else "cpu",
                "gpu_device_name": device_name,
                "status": "SUCCESS",
                "latency_ms": round(latency_ms, 2),
                "peak_ram_mb": round(peak_ram, 2),
                "peak_vram_mb": round(peak_vram, 2),
                "confidence_avg": round(avg_conf, 4),
                "text": full_text,
                "boxes": boxes_data,
                "line_count": len(extracted_lines),
                "word_count": len(full_text.split()),
                "char_count": len(full_text),
                "timestamp": time.time()
            }

            with open(out_file, "w", encoding="utf-8") as out_f:
                json.dump(output_record, out_f, ensure_ascii=False, indent=2)

            results_summary.append(output_record)
            print(f"  -> Success: {output_record['char_count']} chars, {latency_ms:.1f} ms, VRAM: {peak_vram:.1f} MB")

        except Exception as e:
            print(f"  -> FAILED on {sample_id}: {e}")
            output_record = {
                "sample_id": sample_id,
                "model": "EasyOCR",
                "version": easyocr.__version__,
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

    print(f"\nEasyOCR completed. Processed {len(results_summary)}/{len(samples)} samples successfully.")

if __name__ == "__main__":
    run_benchmark()

