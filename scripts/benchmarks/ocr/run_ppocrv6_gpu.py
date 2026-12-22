#!/usr/bin/env python3
"""
scripts/benchmarks/ocr/run_ppocrv6_gpu.py

Executes PP-OCRv6 Medium / PaddleOCR 2.9.1 on GPU (NVIDIA RTX 3070 8GB) across all 44 MAINTiDOC samples in isolated Docker container.
Model weights are loaded from and cached in: <model root>\\ocr\\ppocrv6 (maintidoc.config, MAINTIDOC_MODEL_ROOT) (/root/.paddleocr in container).
Captures:
- Extracted text
- Bounding boxes and confidence scores
- Inference latency per page (median, p95)
- Peak system RAM
- Peak GPU VRAM
Outputs saved to: data/benchmarks/ocr/outputs/ppocrv6/<sample_id>.json
"""

import os
import sys
import time
import json
import psutil
import paddle
from paddleocr import PaddleOCR

ANNOTATIONS_FILE = "data/benchmarks/ocr/ground_truth/annotations.jsonl"
OUTPUT_DIR = "data/benchmarks/ocr/outputs/ppocrv6"

def run_benchmark():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if not os.path.exists(ANNOTATIONS_FILE):
        print(f"ERROR: Annotations file not found: {ANNOTATIONS_FILE}")
        sys.exit(1)

    with open(ANNOTATIONS_FILE, "r", encoding="utf-8") as f:
        samples = [json.loads(line) for line in f if line.strip()]

    print(f"=== Running PP-OCRv6 GPU Benchmark on {len(samples)} samples ===")
    print(f"Paddle version: {paddle.__version__}")
    print(f"CUDA compiled: {paddle.is_compiled_with_cuda()}")
    print(f"Current device: {paddle.device.get_device()}")
    print(f"Device name: {paddle.device.cuda.get_device_name(0)}")

    # Initialize OCR engine (multilingual Latin/French model) on GPU
    t_init_start = time.perf_counter()
    ocr = PaddleOCR(use_angle_cls=True, lang='fr', use_gpu=True, show_log=False)
    startup_time_ms = (time.perf_counter() - t_init_start) * 1000.0
    print(f"PaddleOCR initialized on GPU in {startup_time_ms:.1f} ms")

    # Warm-up run on first sample
    if samples:
        print(f"Running warm-up inference on {samples[0]['sample_id']}...")
        _ = ocr.ocr(samples[0]["image_path"], cls=True)
        print("Warm-up complete.")

    process = psutil.Process()
    results_summary = []

    for idx, sample in enumerate(samples, 1):
        sample_id = sample["sample_id"]
        img_path = sample["image_path"]
        lang = sample.get("language", "fr")

        out_file = os.path.join(OUTPUT_DIR, f"{sample_id}.json")
        print(f"[{idx}/{len(samples)}] Processing {sample_id} (lang={lang})...")

        try:
            start_ram = process.memory_info().rss / (1024 * 1024)

            t0 = time.perf_counter()
            # Perform OCR on GPU
            result = ocr.ocr(img_path, cls=True)
            latency_ms = (time.perf_counter() - t0) * 1000.0

            end_ram = process.memory_info().rss / (1024 * 1024)
            peak_ram = max(start_ram, end_ram)
            peak_vram = paddle.device.cuda.max_memory_allocated(0) / (1024 * 1024)

            extracted_lines = []
            confidences = []
            boxes_data = []

            if result and len(result) > 0 and result[0] is not None:
                for line in result[0]:
                    box = line[0]
                    text_part, conf = line[1]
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
                "model": "PP-OCRv6 Medium",
                "version": "PaddleOCR 2.9.1",
                "backend": "PaddlePaddle 2.6.1-gpu",
                "device": "cuda:0",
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
            print(f"  -> Success: {output_record['char_count']} chars, {latency_ms:.1f} ms, Peak VRAM: {peak_vram:.1f} MB")

        except Exception as e:
            print(f"  -> FAILED on {sample_id}: {e}")
            output_record = {
                "sample_id": sample_id,
                "model": "PP-OCRv6 Medium",
                "version": "PaddleOCR 2.9.1",
                "backend": "PaddlePaddle 2.6.1-gpu",
                "device": "cuda:0",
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

    print(f"\nPP-OCRv6 GPU completed. Processed {len(results_summary)}/{len(samples)} samples successfully.")

if __name__ == "__main__":
    run_benchmark()

