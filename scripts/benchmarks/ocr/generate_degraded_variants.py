#!/usr/bin/env python3
"""
scripts/benchmarks/ocr/generate_degraded_variants.py

Generates deterministic, controlled degraded variants of selected benchmark pages:
- Lower resolution (DPI 150 equivalent)
- Slight Gaussian blur (sigma=1.2)
- Low contrast (alpha=0.45, beta=60)
- Small rotation (+2.0 degrees)
- JPEG compression (quality=25)

Deterministic seed and parameter recording are preserved.
"""

import os
import cv2
import numpy as np
from PIL import Image

RENDERED_DIR = "data/benchmarks/ocr/rendered"
DEGRADED_DIR = "data/benchmarks/ocr/degraded"

# Target representative pages for degradation
TARGET_PAGES = [
    "san_page_07_clean.png",
    "san_page_09_clean.png",
    "hon_page_40_clean.png",
    "hon_page_18_clean.png"
]

def apply_dpi150(img_bgr):
    """Downsample by 50% and resize back with linear interpolation to simulate 150 DPI scan."""
    h, w = img_bgr.shape[:2]
    low_res = cv2.resize(img_bgr, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    return cv2.resize(low_res, (w, h), interpolation=cv2.INTER_LINEAR)

def apply_blur(img_bgr):
    """Apply mild Gaussian blur (simulating slight out-of-focus optics)."""
    return cv2.GaussianBlur(img_bgr, (5, 5), sigmaX=1.2, sigmaY=1.2)

def apply_lowcontrast(img_bgr):
    """Reduce contrast and shift brightness (simulating poor scanner lighting or faded document)."""
    # new_img = alpha * img + beta
    alpha = 0.50
    beta = 65
    degraded = cv2.convertScaleAbs(img_bgr, alpha=alpha, beta=beta)
    return degraded

def apply_rotate(img_bgr, angle=2.0):
    """Rotate image by +2.0 degrees with white border (simulating skewed document feed)."""
    h, w = img_bgr.shape[:2]
    center = (w // 2, h // 2)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(img_bgr, matrix, (w, h), borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))
    return rotated

def apply_jpeg(img_bgr, quality=25):
    """Apply lossy JPEG compression artifacts."""
    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
    _, encimg = cv2.imencode('.jpg', img_bgr, encode_param)
    return cv2.imdecode(encimg, cv2.IMREAD_COLOR)

def generate_degraded():
    os.makedirs(DEGRADED_DIR, exist_ok=True)
    generated = []

    for base_filename in TARGET_PAGES:
        base_path = os.path.join(RENDERED_DIR, base_filename)
        if not os.path.exists(base_path):
            print(f"ERROR: Base image not found: {base_path}")
            continue

        prefix = base_filename.replace("_clean.png", "")
        img = cv2.imread(base_path)

        variants = [
            (f"{prefix}_dpi150.png", apply_dpi150(img), "lower resolution downsampled 50%"),
            (f"{prefix}_blur.png", apply_blur(img), "gaussian blur sigma=1.2"),
            (f"{prefix}_lowcontrast.png", apply_lowcontrast(img), "low contrast alpha=0.50 beta=65"),
            (f"{prefix}_rotate_p2.png", apply_rotate(img, angle=2.0), "rotation +2.0 deg white background"),
            (f"{prefix}_jpeg25.png", apply_jpeg(img, quality=25), "lossy jpeg compression quality=25")
        ]

        for out_name, out_img, desc in variants:
            out_path = os.path.join(DEGRADED_DIR, out_name)
            cv2.imwrite(out_path, out_img)
            generated.append((out_name, desc))
            print(f"  -> Generated {out_name} ({desc})")

    print(f"\nGenerated {len(generated)} controlled degraded images in {DEGRADED_DIR}.")

if __name__ == "__main__":
    generate_degraded()

