#!/usr/bin/env python3
"""
scripts/benchmarks/ocr/render_pdf_pages.py

Renders selected representative pages from:
1. MAINTiDOC SAN Manual (Dataset A)
2. Honeywell FFM Manual (Dataset B)
into standard 300 DPI PNG images for the local OCR benchmark.
"""

import os
import sys
import pymupdf

SAN_PDF_PATH = "data/benchmarks/ocr/raw/Manuel_Maintenance_SAN_Projet_Integrateur.pdf"
HONEYWELL_PDF_PATH = "data/benchmarks/ocr/raw/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf"
OUTPUT_DIR = "data/benchmarks/ocr/rendered"
DPI = 300

# Pages to render (1-based index)
SAN_PAGES = [1, 2, 3, 4, 5, 6, 7, 8, 9]
HONEYWELL_PAGES = [3, 4, 6, 8, 10, 11, 16, 18, 39, 40, 41, 43, 47, 48, 53]

def render_pages():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    rendered_files = []

    # 1. Render SAN pages
    if not os.path.exists(SAN_PDF_PATH):
        print(f"ERROR: SAN PDF not found at {SAN_PDF_PATH}")
        sys.exit(1)
    
    doc_san = pymupdf.open(SAN_PDF_PATH)
    print(f"Rendering {len(SAN_PAGES)} pages from SAN manual ({SAN_PDF_PATH})...")
    zoom = DPI / 72.0
    matrix = pymupdf.Matrix(zoom, zoom)

    for page_num in SAN_PAGES:
        page = doc_san[page_num - 1]
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        filename = f"san_page_{page_num:02d}_clean.png"
        filepath = os.path.join(OUTPUT_DIR, filename)
        pix.save(filepath)
        rendered_files.append((filepath, "san", page_num))
        print(f"  -> Rendered {filename} ({pix.width}x{pix.height})")
    doc_san.close()

    # 2. Render Honeywell pages
    if not os.path.exists(HONEYWELL_PDF_PATH):
        print(f"ERROR: Honeywell PDF not found at {HONEYWELL_PDF_PATH}")
        sys.exit(1)

    doc_hon = pymupdf.open(HONEYWELL_PDF_PATH)
    print(f"Rendering {len(HONEYWELL_PAGES)} pages from Honeywell manual ({HONEYWELL_PDF_PATH})...")
    for page_num in HONEYWELL_PAGES:
        page = doc_hon[page_num - 1]
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        filename = f"hon_page_{page_num:02d}_clean.png"
        filepath = os.path.join(OUTPUT_DIR, filename)
        pix.save(filepath)
        rendered_files.append((filepath, "honeywell", page_num))
        print(f"  -> Rendered {filename} ({pix.width}x{pix.height})")
    doc_hon.close()

    print(f"\nSuccessfully rendered {len(rendered_files)} clean benchmark page images to {OUTPUT_DIR}.")

if __name__ == "__main__":
    render_pages()

