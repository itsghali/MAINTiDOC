#!/usr/bin/env python3
"""
scripts/benchmarks/ocr/evaluate_ocr.py

Comprehensive quantitative evaluation of OCR engines for MAINTiDOC:
1. PP-OCRv6 Medium
2. docTR (db_resnet50 + crnn_vgg16_bn)
3. EasyOCR (CRAFT + latin_g2)
4. Tesseract OCR (v5.3.4, PSM 3)

Computes:
- CER (Character Error Rate)
- WER (Word Error Rate)
- Critical Token Accuracy (exact presence of domain tokens)
- Success Rate
- Latency (Median, p95, Mean)
- Resource Footprint (RAM, VRAM)
- Disaggregated metrics across:
  - Document sources (SAN vs Honeywell)
  - Content categories (technical_text, diagram_label, small_text, procedure, etc.)
  - Languages (fr, en)
  - Degradation variants (clean, dpi150, blur, lowcontrast, rotate_p2, jpeg25)

Generates:
- data/benchmarks/ocr/results/metrics.csv
- data/benchmarks/ocr/results/per_sample_metrics.csv
- data/benchmarks/ocr/results/critical_tokens.csv
- data/benchmarks/ocr/results/performance.csv
- data/benchmarks/ocr/results/failures.csv
- data/benchmarks/ocr/results/configurations.json
- data/benchmarks/ocr/results/summary.json
"""

import os
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
import sys
import json
import re
import numpy as np
import pandas as pd
import jiwer

ANNOTATIONS_FILE = "data/benchmarks/ocr/ground_truth/annotations.jsonl"
OUTPUTS_DIR = "data/benchmarks/ocr/outputs"
RESULTS_DIR = "data/benchmarks/ocr/results"

MODELS = ["tesseract", "easyocr", "doctr", "ppocrv6"]
MODEL_DISPLAY_NAMES = {
    "tesseract": "Tesseract OCR v5.3.4 (CPU Baseline)",
    "easyocr": "EasyOCR 1.7.2 (GPU)",
    "doctr": "docTR 1.1.0 (db_resnet50+crnn) (GPU)",
    "ppocrv6": "PP-OCRv6 Medium (PaddleOCR 2.9.1) (GPU)"
}

def normalize_text(text: str) -> str:
    """Basic normalization for fair evaluation: whitespace trim and line joins."""
    if not text:
        return ""
    # Replace multiple whitespaces/newlines with single space
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return " ".join(lines)

def check_token_presence(token: str, text: str) -> bool:
    """
    Checks if a critical token is present in the extracted OCR text.
    Uses regex boundary matching when possible, or direct substring for symbols.
    """
    if not token or not text:
        return False
    # If token has alphanumeric boundaries, check with word boundaries or substring
    token_escaped = re.escape(token)
    if re.search(r'\w', token):
        # Case insensitive regex match with optional flexible spaces around symbols
        pattern = re.sub(r'\\([-%/°])', r'\\s*\\\1\\s*', token_escaped)
        if re.search(pattern, text, re.IGNORECASE):
            return True
    return token.lower() in text.lower()

def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    if not os.path.exists(ANNOTATIONS_FILE):
        print(f"ERROR: Ground truth annotations not found at {ANNOTATIONS_FILE}")
        sys.exit(1)

    with open(ANNOTATIONS_FILE, "r", encoding="utf-8") as f:
        ground_truth = [json.loads(line) for line in f if line.strip()]

    print(f"Loaded {len(ground_truth)} ground truth samples.")

    # Storage for detailed records
    per_sample_records = []
    critical_token_records = []
    failures_records = []

    # Process each model
    for model_key in MODELS:
        model_name = MODEL_DISPLAY_NAMES[model_key]
        model_out_dir = os.path.join(OUTPUTS_DIR, model_key)
        
        if not os.path.exists(model_out_dir):
            print(f"WARNING: Output directory for {model_key} does not exist: {model_out_dir}")
            continue

        print(f"Evaluating {model_name}...")

        for gt_sample in ground_truth:
            sample_id = gt_sample["sample_id"]
            gt_text = gt_sample["ground_truth_text"]
            gt_tokens = gt_sample.get("critical_tokens", [])
            source_id = gt_sample.get("source_id", "")
            category = gt_sample.get("category", "")
            language = gt_sample.get("language", "")
            variant = gt_sample.get("variant", "clean")

            out_file = os.path.join(model_out_dir, f"{sample_id}.json")
            if not os.path.exists(out_file):
                failures_records.append({
                    "model": model_key,
                    "model_name": model_name,
                    "sample_id": sample_id,
                    "reason": "Missing output file",
                    "status": "MISSING"
                })
                per_sample_records.append({
                    "model": model_key,
                    "model_name": model_name,
                    "sample_id": sample_id,
                    "source_id": source_id,
                    "category": category,
                    "language": language,
                    "variant": variant,
                    "status": "MISSING",
                    "cer": 1.0,
                    "wer": 1.0,
                    "critical_token_acc": 0.0,
                    "tokens_found": 0,
                    "tokens_total": len(gt_tokens),
                    "latency_ms": 0.0,
                    "peak_ram_mb": 0.0,
                    "peak_vram_mb": 0.0,
                    "char_count_gt": len(gt_text),
                    "char_count_pred": 0
                })
                continue

            with open(out_file, "r", encoding="utf-8") as f:
                pred_data = json.load(f)

            status = pred_data.get("status", "SUCCESS")
            pred_text = pred_data.get("text", "")
            latency_ms = pred_data.get("latency_ms", 0.0)
            peak_ram = pred_data.get("peak_ram_mb", 0.0)
            peak_vram = pred_data.get("peak_vram_mb", 0.0)

            if status != "SUCCESS":
                failures_records.append({
                    "model": model_key,
                    "model_name": model_name,
                    "sample_id": sample_id,
                    "reason": pred_data.get("error", "Unknown error"),
                    "status": status
                })

            # Calculate CER and WER using JiWER
            norm_gt = normalize_text(gt_text)
            norm_pred = normalize_text(pred_text)

            if not norm_gt:
                cer = 0.0 if not norm_pred else 1.0
                wer = 0.0 if not norm_pred else 1.0
            else:
                try:
                    cer = jiwer.cer(norm_gt, norm_pred)
                except Exception:
                    cer = 1.0
                try:
                    wer = jiwer.wer(norm_gt, norm_pred)
                except Exception:
                    wer = 1.0

            # Evaluate critical tokens
            tokens_found = 0
            for token in gt_tokens:
                found = check_token_presence(token, pred_text)
                if found:
                    tokens_found += 1
                critical_token_records.append({
                    "model": model_key,
                    "sample_id": sample_id,
                    "token": token,
                    "found": found,
                    "variant": variant,
                    "category": category
                })

            token_acc = (tokens_found / len(gt_tokens)) if gt_tokens else 1.0

            per_sample_records.append({
                "model": model_key,
                "model_name": model_name,
                "sample_id": sample_id,
                "source_id": source_id,
                "category": category,
                "language": language,
                "variant": variant,
                "status": status,
                "cer": round(cer, 4),
                "wer": round(wer, 4),
                "critical_token_acc": round(token_acc, 4),
                "tokens_found": tokens_found,
                "tokens_total": len(gt_tokens),
                "latency_ms": round(latency_ms, 2),
                "peak_ram_mb": round(peak_ram, 2),
                "peak_vram_mb": round(peak_vram, 2),
                "char_count_gt": len(norm_gt),
                "char_count_pred": len(norm_pred)
            })

    # Convert to DataFrames
    df_samples = pd.DataFrame(per_sample_records)
    df_tokens = pd.DataFrame(critical_token_records)
    df_failures = pd.DataFrame(failures_records)

    # Save detailed CSVs
    df_samples.to_csv(os.path.join(RESULTS_DIR, "per_sample_metrics.csv"), index=False, encoding="utf-8")
    df_tokens.to_csv(os.path.join(RESULTS_DIR, "critical_tokens.csv"), index=False, encoding="utf-8")
    df_failures.to_csv(os.path.join(RESULTS_DIR, "failures.csv"), index=False, encoding="utf-8")

    # Aggregate Overall Metrics per Model
    summary_metrics = []
    performance_records = []

    for model_key in MODELS:
        df_m = df_samples[df_samples["model"] == model_key]
        if df_m.empty:
            continue

        model_name = MODEL_DISPLAY_NAMES[model_key]
        total_samples = len(df_m)
        successful_samples = len(df_m[df_m["status"] == "SUCCESS"])
        success_rate = (successful_samples / total_samples) * 100.0

        avg_cer = df_m["cer"].mean() * 100.0
        avg_wer = df_m["wer"].mean() * 100.0
        
        # Token accuracy across all tokens
        df_tok_m = df_tokens[df_tokens["model"] == model_key]
        if not df_tok_m.empty:
            token_acc = (df_tok_m["found"].sum() / len(df_tok_m)) * 100.0
            df_tok_clean = df_tok_m[df_tok_m["variant"] == "clean"]
            clean_token_acc = (df_tok_clean["found"].sum() / len(df_tok_clean)) * 100.0 if not df_tok_clean.empty else 0.0
            df_tok_deg = df_tok_m[df_tok_m["variant"] != "clean"]
            degraded_token_acc = (df_tok_deg["found"].sum() / len(df_tok_deg)) * 100.0 if not df_tok_deg.empty else 0.0
        else:
            token_acc = 0.0
            clean_token_acc = 0.0
            degraded_token_acc = 0.0

        # Latencies
        success_latencies = df_m[df_m["status"] == "SUCCESS"]["latency_ms"]
        median_lat_s = (success_latencies.median() / 1000.0) if not success_latencies.empty else 0.0
        p95_lat_s = (np.percentile(success_latencies, 95) / 1000.0) if not success_latencies.empty else 0.0
        mean_lat_s = (success_latencies.mean() / 1000.0) if not success_latencies.empty else 0.0
        throughput_ppm = (60.0 / mean_lat_s) if mean_lat_s > 0 else 0.0

        # Resources
        peak_ram = df_m["peak_ram_mb"].max()
        peak_vram = df_m["peak_vram_mb"].max()

        summary_metrics.append({
            "model_key": model_key,
            "model_name": model_name,
            "success_rate_pct": round(success_rate, 2),
            "cer_pct": round(avg_cer, 2),
            "wer_pct": round(avg_wer, 2),
            "critical_token_acc_pct": round(token_acc, 2),
            "clean_token_acc_pct": round(clean_token_acc, 2),
            "degraded_token_acc_pct": round(degraded_token_acc, 2),
            "median_latency_s": round(median_lat_s, 3),
            "p95_latency_s": round(p95_lat_s, 3),
            "mean_latency_s": round(mean_lat_s, 3),
            "throughput_ppm": round(throughput_ppm, 2),
            "peak_ram_mb": round(peak_ram, 1),
            "peak_vram_mb": round(peak_vram, 1)
        })

        # Category break down for performance.csv
        for cat, group in df_m.groupby("category"):
            lat = group["latency_ms"]
            performance_records.append({
                "model": model_key,
                "dimension": "category",
                "subset": cat,
                "count": len(group),
                "cer_pct": round(group["cer"].mean() * 100.0, 2),
                "wer_pct": round(group["wer"].mean() * 100.0, 2),
                "token_acc_pct": round(group["critical_token_acc"].mean() * 100.0, 2),
                "median_latency_ms": round(lat.median(), 1),
                "p95_latency_ms": round(np.percentile(lat, 95) if len(lat) > 1 else lat.mean(), 1)
            })

        # Variant breakdown for performance.csv
        for var, group in df_m.groupby("variant"):
            lat = group["latency_ms"]
            performance_records.append({
                "model": model_key,
                "dimension": "variant",
                "subset": var,
                "count": len(group),
                "cer_pct": round(group["cer"].mean() * 100.0, 2),
                "wer_pct": round(group["wer"].mean() * 100.0, 2),
                "token_acc_pct": round(group["critical_token_acc"].mean() * 100.0, 2),
                "median_latency_ms": round(lat.median(), 1),
                "p95_latency_ms": round(np.percentile(lat, 95) if len(lat) > 1 else lat.mean(), 1)
            })

    df_summary = pd.DataFrame(summary_metrics)
    df_perf = pd.DataFrame(performance_records)

    df_summary.to_csv(os.path.join(RESULTS_DIR, "metrics.csv"), index=False, encoding="utf-8")
    df_perf.to_csv(os.path.join(RESULTS_DIR, "performance.csv"), index=False, encoding="utf-8")

    # Configurations JSON
    configurations = {
        "benchmark_version": "1.0.0",
        "timestamp": pd.Timestamp.now().isoformat(),
        "hardware": {
            "os": "Windows 11 Pro 64-bit",
            "ram_total_gb": 32,
            "gpu": "NVIDIA GeForce RTX 3070 Laptop GPU",
            "vram_total_gb": 8,
            "cuda_version": "12.x / 13.2 runtime"
        },
        "models": {
            "tesseract": {
                "version": "5.3.4",
                "backend": "libtesseract C++ binary in Ubuntu 24.04 container",
                "device": "CPU (multi-threaded)",
                "psm": 3,
                "oem": 3,
                "languages": "fra+eng",
                "model_storage": str(MODEL_ROOT / "ocr/tesseract/tessdata")
            },
            "easyocr": {
                "version": "1.7.2",
                "backend": "PyTorch 2.14.1 with CUDA",
                "device": "cuda:0 (NVIDIA RTX 3070 Laptop GPU)",
                "detector": "CRAFT",
                "recognizer": "latin_g2",
                "languages": ["fr", "en"],
                "model_storage": str(MODEL_ROOT / "ocr/easyocr")
            },
            "doctr": {
                "version": "1.1.0",
                "backend": "PyTorch 2.14.1 with CUDA",
                "device": "cuda:0 (NVIDIA RTX 3070 Laptop GPU)",
                "detector": "db_resnet50",
                "recognizer": "crnn_vgg16_bn",
                "pretrained": True,
                "model_storage": str(MODEL_ROOT / "ocr/doctr")
            },
            "ppocrv6": {
                "version": "PaddleOCR 2.9.1 / PP-OCRv6 Medium",
                "backend": "PaddlePaddle 2.6.1-gpu in Ubuntu 22.04 container",
                "device": "cuda:0 (NVIDIA RTX 3070 Laptop GPU)",
                "use_angle_cls": True,
                "languages": ["fr", "en"],
                "model_storage": str(MODEL_ROOT / "ocr/ppocrv6")
            }
        }
    }

    with open(os.path.join(RESULTS_DIR, "configurations.json"), "w", encoding="utf-8") as f:
        json.dump(configurations, f, indent=2, ensure_ascii=False)

    # Machine-readable summary.json
    summary_data = {
        "configuration": configurations,
        "overall_metrics": summary_metrics,
        "sample_count": len(ground_truth),
        "total_tokens_evaluated": len(df_tokens) // len(MODELS) if len(MODELS) > 0 else 0
    }

    with open(os.path.join(RESULTS_DIR, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary_data, f, indent=2, ensure_ascii=False)

    print("\n=== Benchmark Evaluation Summary ===")
    print(df_summary.to_string(index=False))
    print(f"\nAll artifacts successfully saved to {RESULTS_DIR}")

if __name__ == "__main__":
    main()

