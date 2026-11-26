import os
import sys
import json
import hashlib
from collections import Counter
import fitz  # PyMuPDF
from langdetect import detect_langs, DetectorFactory

DetectorFactory.seed = 42

PDF_PATH = r"C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\ocr\raw\hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf"
OUTPUT_DIR = r"C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\embeddings\hon_ia_ppe_132074"
PROFILE_PATH = os.path.join(OUTPUT_DIR, "document_profile.json")

def inspect_pdf():
    print(f"Inspecting PDF: {PDF_PATH}")
    assert os.path.exists(PDF_PATH), f"File not found: {PDF_PATH}"
    
    file_size = os.path.getsize(PDF_PATH)
    with open(PDF_PATH, "rb") as f:
        file_hash = hashlib.sha256(f.read()).hexdigest()
        
    doc = fitz.open(PDF_PATH)
    page_count = len(doc)
    toc = doc.get_toc()
    
    pages_data = []
    total_chars = 0
    total_words = 0
    pages_with_native_text = 0
    pages_scanned_or_empty = []
    total_images = 0
    total_tables = 0
    
    lang_counter = Counter()
    
    for page_idx in range(page_count):
        page = doc[page_idx]
        text = page.get_text("text")
        char_count = len(text)
        words = text.split()
        word_count = len(words)
        
        # Images
        image_list = page.get_images(full=True)
        img_count = len(image_list)
        total_images += img_count
        
        # Tables using PyMuPDF table finder
        tables = page.find_tables()
        tbl_count = len(tables.tables) if tables else 0
        total_tables += tbl_count
        
        # Language detection on pages with sufficient text
        page_lang = "unknown"
        if word_count > 20:
            try:
                detected = detect_langs(text)
                if detected:
                    page_lang = detected[0].lang
                    lang_counter[page_lang] += 1
            except Exception:
                pass
                
        is_native = char_count > 50
        if is_native:
            pages_with_native_text += 1
        else:
            pages_scanned_or_empty.append(page_idx + 1)
            
        total_chars += char_count
        total_words += word_count
        
        pages_data.append({
            "page_number": page_idx + 1,
            "char_count": char_count,
            "word_count": word_count,
            "image_count": img_count,
            "table_count": tbl_count,
            "detected_lang": page_lang,
            "is_native_text": is_native,
            "first_100_chars": text[:100].strip().replace("\n", " ") if text else ""
        })
        
    native_coverage_pct = round(100.0 * pages_with_native_text / page_count, 2)
    dominant_language = lang_counter.most_common(1)[0][0] if lang_counter else "unknown"
    
    profile = {
        "pdf_path": PDF_PATH,
        "file_size_bytes": file_size,
        "file_size_mb": round(file_size / (1024 * 1024), 2),
        "sha256": file_hash,
        "page_count": page_count,
        "native_text_coverage_pct": native_coverage_pct,
        "pages_with_native_text": pages_with_native_text,
        "pages_requiring_ocr": pages_scanned_or_empty,
        "total_chars": total_chars,
        "total_words": total_words,
        "total_images": total_images,
        "total_tables": total_tables,
        "dominant_language": dominant_language,
        "language_distribution": dict(lang_counter),
        "toc_entries_count": len(toc),
        "toc": toc[:20],  # first 20 entries
        "pages_summary": pages_data
    }
    
    with open(PROFILE_PATH, "w", encoding="utf-8") as f:
        json.dump(profile, f, indent=2, ensure_ascii=False)
        
    print(f"Inspection complete. Profile written to {PROFILE_PATH}")
    print(f"Page count: {page_count}")
    print(f"Native text coverage: {native_coverage_pct}% ({pages_with_native_text}/{page_count} pages)")
    print(f"Pages requiring OCR / low text: {pages_scanned_or_empty}")
    print(f"Dominant language: {dominant_language} (Distribution: {dict(lang_counter)})")
    print(f"Total words: {total_words}, Total images: {total_images}, Total tables: {total_tables}")

if __name__ == "__main__":
    inspect_pdf()

