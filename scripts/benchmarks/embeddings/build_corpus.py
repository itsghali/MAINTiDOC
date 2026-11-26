import os
import re
import json
import fitz

PDF_PATH = r"C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\ocr\raw\hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf"
OUTPUT_DIR = r"C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\embeddings\hon_ia_ppe_132074"
CORPUS_PATH = os.path.join(OUTPUT_DIR, "corpus_units.jsonl")

def get_page_language(page_num):
    # Based on document structure inspection:
    # Page 1: Title (EN/Multi)
    # Page 2: TOC (Multi)
    # Pages 3-20: English (EN)
    # Pages 21-38: Spanish (ES)
    # Pages 39-57: French (FR)
    # Pages 58-75: Portuguese (PT)
    # Page 76: Contact info (EN)
    if page_num == 1:
        return "en"
    elif page_num == 2:
        return "multi"
    elif 3 <= page_num <= 20:
        return "en"
    elif 21 <= page_num <= 38:
        return "es"
    elif 39 <= page_num <= 57:
        return "fr"
    elif 58 <= page_num <= 75:
        return "pt"
    else:
        return "en"

def build_corpus():
    doc = fitz.open(PDF_PATH)
    units = []
    chunk_counter = 1

    for page_idx in range(len(doc)):
        page_num = page_idx + 1
        page = doc[page_idx]
        lang = get_page_language(page_num)
        text = page.get_text("text").strip()
        
        if not text:
            continue

        # Clean up common PDF formatting artifacts while preserving genuine words and punctuation
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        
        # Determine page category and primary section heading
        section_title = f"Page {page_num}"
        for line in lines[:5]:
            # If line is all uppercase and between 3 and 60 chars, it's usually a section heading
            clean_l = re.sub(r'[^A-Za-z0-9\s\u00C0-\u00FF]', '', line).strip()
            if clean_l.isupper() and 3 <= len(clean_l) <= 60 and not clean_l.isdigit():
                section_title = clean_l
                break

        # Check for specific known sections
        unit_type = "general_text"
        if "REPLACEMENT PARTS" in text or "PIÈCES DE RECHANGE" in text or "PIEZAS DE REPUESTO" in text or "PEÇAS DE REPOSIÇÃO" in text:
            unit_type = "table_parts"
        elif "WARNING" in text or "AVERTISSEMENT" in text or "ADVERTENCIA" in text or "AVISO" in text or "CAUTION" in text:
            unit_type = "safety_warning"
        elif "Figure" in text or "Figura" in text:
            unit_type = "procedure_diagram"
        elif "INSPECTION" in text or "CLEANING" in text or "USER SEAL CHECKS" in text or "NETTOYAGE" in text or "CONTRÔLE" in text:
            unit_type = "procedure"

        # Segmentation strategy:
        # If text is small (< 300 words), keep as 1 chunk.
        # If text is between 300 and 700 words, split logically into 2 chunks at natural section/paragraph boundaries.
        # If > 700 words, split into 3 chunks.
        words = text.split()
        if len(words) <= 320 or unit_type == "table_parts":
            # Keep as single cohesive chunk
            units.append({
                "unit_id": f"chunk_{chunk_counter:04d}",
                "doc_id": "hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf",
                "page": page_num,
                "section": section_title,
                "language": lang,
                "unit_type": unit_type,
                "word_count": len(words),
                "char_count": len(text),
                "text": text
            })
            chunk_counter += 1
        else:
            # Structure-aware split by paragraphs / headings
            paragraphs = []
            curr_p = []
            for line in lines:
                curr_p.append(line)
                if len(" ".join(curr_p).split()) >= 200:
                    paragraphs.append(" ".join(curr_p))
                    curr_p = []
            if curr_p:
                paragraphs.append(" ".join(curr_p))

            for part_idx, p_text in enumerate(paragraphs):
                p_words = p_text.split()
                units.append({
                    "unit_id": f"chunk_{chunk_counter:04d}",
                    "doc_id": "hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf",
                    "page": page_num,
                    "section": f"{section_title} (Part {part_idx + 1})",
                    "language": lang,
                    "unit_type": unit_type,
                    "word_count": len(p_words),
                    "char_count": len(p_text),
                    "text": p_text
                })
                chunk_counter += 1

    with open(CORPUS_PATH, "w", encoding="utf-8") as f:
        for u in units:
            f.write(json.dumps(u, ensure_ascii=False) + "\n")

    print(f"Corpus extraction complete!")
    print(f"Total retrieval units generated: {len(units)}")
    print(f"Saved to: {CORPUS_PATH}")
    
    # Language distribution
    lang_counts = {}
    type_counts = {}
    for u in units:
        lang_counts[u["language"]] = lang_counts.get(u["language"], 0) + 1
        type_counts[u["unit_type"]] = type_counts.get(u["unit_type"], 0) + 1
    print(f"Units by language: {lang_counts}")
    print(f"Units by type: {type_counts}")

if __name__ == "__main__":
    build_corpus()

