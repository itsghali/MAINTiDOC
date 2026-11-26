import os
import sys
import json
import hashlib
import fitz # PyMuPDF
from PIL import Image
import io

RAW_PDF_DIR = r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\embeddings\multidoc_confirmation\raw"
OUTPUT_ASSETS_DIR = r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\visual_encoder\assets"
OUTPUT_MANIFEST = r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\visual_encoder\visual_assets.jsonl"

os.makedirs(OUTPUT_ASSETS_DIR, exist_ok=True)

def compute_sha256(filepath):
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(8192):
            h.update(chunk)
    return h.hexdigest()

def extract_all():
    assets = []
    print("Starting extraction of visual assets...")

    # =========================================================================
    # 1. SAN-LAB 2000 (Manuel_Maintenance_SAN_Projet_Integrateur.pdf)
    # =========================================================================
    san_pdf_path = os.path.join(RAW_PDF_DIR, "Manuel_Maintenance_SAN_Projet_Integrateur.pdf")
    doc_san = fitz.open(san_pdf_path)

    san_meta = [
        {
            "visual_id": "san-img-01",
            "page": 1,
            "visual_type": "equipment_photo",
            "caption": "SAN-LAB 2000 - Vue de la baie de stockage didactique",
            "nearby_text": "MAINTiDOC / SAN-LAB 2000 MANUEL DE MAINTENANCE D'UN SYSTEME SAN PROJET INTEGRATEUR Architecture SAN Fibre Channel Controleurs et disques Alarmes Diagnostic documentaire Validation humaine",
            "language": "fr",
            "source_provenance": "PROJECT TEST DOCUMENT (Manuel SAN Didactique)",
            "xref_index": 0
        },
        {
            "visual_id": "san-fig-01",
            "page": 2,
            "visual_type": "diagram",
            "caption": "FIG-01 : Architecture logique globale du SAN-LAB 2000",
            "nearby_text": "Le SAN-LAB 2000 est une baie de stockage fictive a deux controleurs (A et B). Deux fabrics Fibre Channel independantes relient les hotes aux ports de la baie.",
            "language": "fr",
            "source_provenance": "PROJECT TEST DOCUMENT (Manuel SAN Didactique)",
            "xref_index": 0
        },
        {
            "visual_id": "san-fig-02",
            "page": 3,
            "visual_type": "schematic",
            "caption": "FIG-02 : Reseau Fibre Channel et multipathing MPIO",
            "nearby_text": "Deux chemins independants entre les HBA des hotes, les fabrics et les ports de controleur. HBA Carte de connexion FC cote hote etat du port et WWPN.",
            "language": "fr",
            "source_provenance": "PROJECT TEST DOCUMENT (Manuel SAN Didactique)",
            "xref_index": 0
        },
        {
            "visual_id": "san-fig-03",
            "page": 4,
            "visual_type": "schematic",
            "caption": "FIG-03 : Controleurs, disques et canaux SAS du stockage",
            "nearby_text": "Vue didactique des chemins entre controleurs et enceinte disques. Controleur A/B Degrade ou inaccessible Verification des liens SAS.",
            "language": "fr",
            "source_provenance": "PROJECT TEST DOCUMENT (Manuel SAN Didactique)",
            "xref_index": 0
        },
        {
            "visual_id": "san-fig-04",
            "page": 5,
            "visual_type": "panel_indicator",
            "caption": "FIG-04 : Voyants, alertes et simulateur SAN-LAB 2000",
            "nearby_text": "Signification uniquement conventionnelle dans le simulateur SAN-LAB 2000. Code AL-01 Orange Chemin FC degrade. Code AL-02 Rouge Panne controleur B.",
            "language": "fr",
            "source_provenance": "PROJECT TEST DOCUMENT (Manuel SAN Didactique)",
            "xref_index": 0
        },
        {
            "visual_id": "san-fig-05",
            "page": 6,
            "visual_type": "diagram",
            "caption": "FIG-05 : Circuit documentaire du traitement d'une alerte et HITL",
            "nearby_text": "Circuit documentaire de traitement d une alerte. La validation humaine precede toute action externe. Procedure standard non intrusive PROC-SAN-01.",
            "language": "fr",
            "source_provenance": "PROJECT TEST DOCUMENT (Manuel SAN Didactique)",
            "xref_index": 0
        }
    ]

    for item in san_meta:
        page = doc_san[item["page"] - 1]
        imgs = page.get_images()
        if not imgs:
            print(f"Warning: no image found on SAN page {item['page']}")
            continue
        xref = imgs[item["xref_index"]][0]
        base = doc_san.extract_image(xref)
        out_name = f"{item['visual_id']}.png"
        out_path = os.path.join(OUTPUT_ASSETS_DIR, out_name)
        img = Image.open(io.BytesIO(base["image"]))
        img.save(out_path, format="PNG")
        
        assets.append({
            "visual_id": item["visual_id"],
            "document_id": "maintidoc-san-2000",
            "source_pdf": "Manuel_Maintenance_SAN_Projet_Integrateur.pdf",
            "source_page": item["page"],
            "visual_type": item["visual_type"],
            "caption": item["caption"],
            "nearby_text": item["nearby_text"],
            "language": item["language"],
            "width": img.width,
            "height": img.height,
            "file_name": out_name,
            "file_path": os.path.relpath(out_path, r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC").replace('\\', '/'),
            "sha256": compute_sha256(out_path),
            "source_provenance": item["source_provenance"]
        })
        print(f"Extracted SAN: {item['visual_id']} ({img.width}x{img.height})")

    # =========================================================================
    # 2. Compresseur CB-200 (compresseur_b_manuel.pdf & compresseur_b_schema.pdf)
    # =========================================================================
    comp_m_path = os.path.join(RAW_PDF_DIR, "compresseur_b_manuel.pdf")
    doc_comp_m = fitz.open(comp_m_path)
    page_comp_m = doc_comp_m[1] # Page 2
    xref = page_comp_m.get_images()[0][0]
    base = doc_comp_m.extract_image(xref)
    out_name = "cb200-fig-01.png"
    out_path = os.path.join(OUTPUT_ASSETS_DIR, out_name)
    img = Image.open(io.BytesIO(base["image"]))
    img.save(out_path, format="PNG")
    assets.append({
        "visual_id": "cb200-fig-01",
        "document_id": "compresseur-cb-200",
        "source_pdf": "compresseur_b_manuel.pdf",
        "source_page": 2,
        "visual_type": "panel_indicator",
        "caption": "SCHEMA FICTIF - CB-200 - Voyant orange associe au code defaut T201",
        "nearby_text": "Compresseur fictif CB-200 : manuel documentaire Equipement fictif CB-200, famille compresseurs. Le code T201 signale une surchauffe du premier etage. Voyant orange allume.",
        "language": "fr",
        "width": img.width,
        "height": img.height,
        "file_name": out_name,
        "file_path": os.path.relpath(out_path, r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC").replace('\\', '/'),
        "sha256": compute_sha256(out_path),
        "source_provenance": "SYNTHETIC BENCHMARK DOCUMENT (Compresseur CB-200)"
    })
    print(f"Extracted CB-200 Manuel: cb200-fig-01 ({img.width}x{img.height})")

    comp_s_path = os.path.join(RAW_PDF_DIR, "compresseur_b_schema.pdf")
    doc_comp_s = fitz.open(comp_s_path)
    page_comp_s = doc_comp_s[1] # Page 2
    xref = page_comp_s.get_images()[0][0]
    base = doc_comp_s.extract_image(xref)
    out_name = "cb200-fig-02.png"
    out_path = os.path.join(OUTPUT_ASSETS_DIR, out_name)
    img = Image.open(io.BytesIO(base["image"]))
    img.save(out_path, format="PNG")
    assets.append({
        "visual_id": "cb200-fig-02",
        "document_id": "compresseur-cb-200",
        "source_pdf": "compresseur_b_schema.pdf",
        "source_page": 2,
        "visual_type": "panel_indicator",
        "caption": "SCHEMA FICTIF - CB-200 - Voyant bleu, mode documentaire de refroidissement",
        "nearby_text": "Compresseur fictif CB-200 : schema du panneau. Le voyant bleu du panneau fictif CB-200 indique mode refroidissement en service. Aucun defaut actif.",
        "language": "fr",
        "width": img.width,
        "height": img.height,
        "file_name": out_name,
        "file_path": os.path.relpath(out_path, r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC").replace('\\', '/'),
        "sha256": compute_sha256(out_path),
        "source_provenance": "SYNTHETIC BENCHMARK DOCUMENT (Compresseur CB-200)"
    })
    print(f"Extracted CB-200 Schema: cb200-fig-02 ({img.width}x{img.height})")

    # =========================================================================
    # 3. Pompe PA-100 (pompe_a_manuel.pdf & pompe_a_scan.pdf)
    # =========================================================================
    pompe_m_path = os.path.join(RAW_PDF_DIR, "pompe_a_manuel.pdf")
    doc_pompe_m = fitz.open(pompe_m_path)
    page_pompe_m = doc_pompe_m[1] # Page 2
    xref = page_pompe_m.get_images()[0][0]
    base = doc_pompe_m.extract_image(xref)
    out_name = "pa100-fig-01.png"
    out_path = os.path.join(OUTPUT_ASSETS_DIR, out_name)
    img = Image.open(io.BytesIO(base["image"]))
    img.save(out_path, format="PNG")
    assets.append({
        "visual_id": "pa100-fig-01",
        "document_id": "pompe-pa-100",
        "source_pdf": "pompe_a_manuel.pdf",
        "source_page": 2,
        "visual_type": "panel_indicator",
        "caption": "SCHEMA FICTIF - PA-100 - Voyant orange associe au code defaut P101",
        "nearby_text": "Pompe fictive PA-100 : manuel documentaire Equipement de demonstration PA-100, famille pompes. Alarme de pression anormale P101. Voyant orange clignotant.",
        "language": "fr",
        "width": img.width,
        "height": img.height,
        "file_name": out_name,
        "file_path": os.path.relpath(out_path, r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC").replace('\\', '/'),
        "sha256": compute_sha256(out_path),
        "source_provenance": "SYNTHETIC BENCHMARK DOCUMENT (Pompe PA-100)"
    })
    print(f"Extracted Pompe PA-100 Manuel: pa100-fig-01 ({img.width}x{img.height})")

    pompe_s_path = os.path.join(RAW_PDF_DIR, "pompe_a_scan.pdf")
    doc_pompe_s = fitz.open(pompe_s_path)
    page_pompe_s = doc_pompe_s[1] # Page 2
    xref = page_pompe_s.get_images()[0][0]
    base = doc_pompe_s.extract_image(xref)
    out_name = "pa100-scan-01.png"
    out_path = os.path.join(OUTPUT_ASSETS_DIR, out_name)
    img = Image.open(io.BytesIO(base["image"]))
    img.save(out_path, format="PNG")
    assets.append({
        "visual_id": "pa100-scan-01",
        "document_id": "pompe-pa-100-scan-ocr",
        "source_pdf": "pompe_a_scan.pdf",
        "source_page": 2,
        "visual_type": "scanned_sheet",
        "caption": "FICHE TECHNIQUE SCANNEE - Pompe PA-100 - Releve d'intervention et maintenance",
        "nearby_text": "Fiche technique numerisee et signee de maintenance de la pompe PA-100 avec tampon de validation atelier et historique des pressions.",
        "language": "fr",
        "width": img.width,
        "height": img.height,
        "file_name": out_name,
        "file_path": os.path.relpath(out_path, r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC").replace('\\', '/'),
        "sha256": compute_sha256(out_path),
        "source_provenance": "DERIVED OCR VARIANT (Pompe PA-100 Scan)"
    })
    print(f"Extracted Pompe PA-100 Scan: pa100-scan-01 ({img.width}x{img.height})")

    # =========================================================================
    # 4. Honeywell Respirator Manual (hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf)
    # =========================================================================
    hon_pdf_path = os.path.join(RAW_PDF_DIR, "hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf")
    doc_hon = fitz.open(hon_pdf_path)

    # 4.1 Render Exploded Schematics (Pages 18, 19, 20)
    schematics_meta = [
        {
            "visual_id": "hon-sch-5400",
            "page": 18,
            "crop_rect": fitz.Rect(10, 15, 400, 300),
            "caption": "REPLACEMENT PARTS - 5400 Series Respirator Exploded Schematic Diagram",
            "nearby_text": "Replacement Parts for NIOSH & AS/NZS Approved Respirators. Item 1a 54002 Basic facepiece, Med/Lrg; Item 2 80844 Lens; Item 10 80814A Valve seat for oral/nasal cup; Item 13 770017 Inhalation valve; Item 14 770018 Exhalation valve.",
            "source_provenance": "REAL / EXTERNAL TECHNICAL DOCUMENT (Honeywell Manual § Replacement Parts 5400)",
            "visual_type": "schematic"
        },
        {
            "visual_id": "hon-sch-7600",
            "page": 19,
            "crop_rect": fitz.Rect(10, 15, 400, 276),
            "caption": "REPLACEMENT PARTS - 7600 Series Premium Silicone Respirator Exploded Schematic Diagram",
            "nearby_text": "Replacement Parts for NIOSH & AS/NZS Approved Respirators. Item 1a 80840-H5 Basic facepiece silicone, Med/Lrg; Item 3 80838 Speaking diaphragm; Item 4 80839 Diaphragm retainer; Item 13 770017 Inhalation Valve.",
            "source_provenance": "REAL / EXTERNAL TECHNICAL DOCUMENT (Honeywell Manual § Replacement Parts 7600)",
            "visual_type": "schematic"
        },
        {
            "visual_id": "hon-sch-ru6500",
            "page": 20,
            "crop_rect": fitz.Rect(10, 15, 400, 276),
            "caption": "REPLACEMENT PARTS - RU6500 Series Respirator Exploded Schematic Diagram with Mesh Headnet Kit",
            "nearby_text": "Replacement Parts for NIOSH & AS/NZS Approved Respirators. Item 1a RP962157 Basic facepiece, black, Small; Item 2 RP770016 Mesh Headnet Kit; Item 6 RP770020 Nozzle assembly; Item 13 RP770018 Valve.",
            "source_provenance": "REAL / EXTERNAL TECHNICAL DOCUMENT (Honeywell Manual § Replacement Parts RU6500)",
            "visual_type": "schematic"
        }
    ]

    for item in schematics_meta:
        page = doc_hon[item["page"] - 1]
        pix = page.get_pixmap(clip=item["crop_rect"], dpi=250)
        out_name = f"{item['visual_id']}.png"
        out_path = os.path.join(OUTPUT_ASSETS_DIR, out_name)
        pix.save(out_path)
        img = Image.open(out_path)
        assets.append({
            "visual_id": item["visual_id"],
            "document_id": "hon-ia-ppe-132074",
            "source_pdf": "hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf",
            "source_page": item["page"],
            "visual_type": item["visual_type"],
            "caption": item["caption"],
            "nearby_text": item["nearby_text"],
            "language": "en",
            "width": img.width,
            "height": img.height,
            "file_name": out_name,
            "file_path": os.path.relpath(out_path, r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC").replace('\\', '/'),
            "sha256": compute_sha256(out_path),
            "source_provenance": item["source_provenance"]
        })
        print(f"Rendered Honeywell Schematic: {item['visual_id']} ({img.width}x{img.height})")

    # 4.2 Render Procedural Plates (Pages 7, 8, 9, 10)
    procedural_meta = [
        {
            "visual_id": "hon-proc-donning-basic",
            "page": 7,
            "crop_rect": fitz.Rect(15, 120, 395, 480),
            "caption": "PROCEDURE - Respirator Donning Figures 1 through 5 (Chin placement, head harness pull, strap tightening)",
            "nearby_text": "DONNING YOUR RESPIRATOR: Place facepiece on chin and pull headstrap over head. Tighten the bottom neck straps first, then tighten temple straps. Figure 1 Figure 2 Figure 3 Figure 4 Figure 5.",
            "visual_type": "procedural_figure"
        },
        {
            "visual_id": "hon-proc-donning-headnet",
            "page": 8,
            "crop_rect": fitz.Rect(15, 20, 395, 600),
            "caption": "PROCEDURE - Respirator Donning Figures 6 through 11 (Head harness position, neck strap fastening, don adjustment)",
            "nearby_text": "Figure 6 Figure 7 Figure 8 Figure 9 Figure 10 Figure 11. Adjust straps to ensure proper fit and centering on head. Inspect seal around face perimeter.",
            "visual_type": "procedural_figure"
        },
        {
            "visual_id": "hon-proc-donning-ru6500",
            "page": 9,
            "crop_rect": fitz.Rect(15, 120, 395, 480),
            "caption": "PROCEDURE - RU6500 Facepiece Donning with Mesh Net Figures 12 through 15",
            "nearby_text": "For the RU6500 Series: Follow INSPECTION directions 1 through 4, then tug once more on cartridges. Adjust top straps, then tighten lower straps. Figure 12 Figure 13 Figure 14 Figure 15.",
            "visual_type": "procedural_figure"
        },
        {
            "visual_id": "hon-proc-seal-checks",
            "page": 10,
            "crop_rect": fitz.Rect(15, 20, 395, 600),
            "caption": "PROCEDURE - User Seal Checks Figures 16 through 23 (Positive and negative pressure seal checks)",
            "nearby_text": "USER SEAL CHECKS: Positive pressure seal check: cover exhalation valve and exhale gently. Negative pressure seal check: cover cartridge inlets with palms and inhale gently. Figures 16, 17, 18, 19, 20, 21, 22, 23.",
            "visual_type": "procedural_figure"
        }
    ]

    for item in procedural_meta:
        page = doc_hon[item["page"] - 1]
        pix = page.get_pixmap(clip=item["crop_rect"], dpi=200)
        out_name = f"{item['visual_id']}.png"
        out_path = os.path.join(OUTPUT_ASSETS_DIR, out_name)
        pix.save(out_path)
        img = Image.open(out_path)
        assets.append({
            "visual_id": item["visual_id"],
            "document_id": "hon-ia-ppe-132074",
            "source_pdf": "hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf",
            "source_page": item["page"],
            "visual_type": item["visual_type"],
            "caption": item["caption"],
            "nearby_text": item["nearby_text"],
            "language": "en",
            "width": img.width,
            "height": img.height,
            "file_name": out_name,
            "file_path": os.path.relpath(out_path, r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC").replace('\\', '/'),
            "sha256": compute_sha256(out_path),
            "source_provenance": "REAL / EXTERNAL TECHNICAL DOCUMENT (Honeywell Manual § User Instructions)"
        })
        print(f"Rendered Honeywell Procedural: {item['visual_id']} ({img.width}x{img.height})")

    # 4.3 Extract Individual Maintenance Action Figures (Pages 12, 13, 14, 15)
    # Map exact figures to their respective embedded xref and captions
    # Page 12: 7 figures (Figures 24 to 30)
    # Page 13: 8 figures (Figures 31 to 38)
    # Page 14: 4 figures (Figures 39 to 42)
    # Page 15: 8 figures (Figures 43 to 50)
    fig_actions = [
        # Page 12 (5400)
        ("hon-fig-24", 12, 0, "Figure 24 : 5400 - Remove oral/nasal cup from speech diaphragm housing", "5400 RESPIRATOR: Remove the oral/nasal cup by gently pulling it away from the speech diaphragm housing (Figure 24)."),
        ("hon-fig-25", 12, 1, "Figure 25 : 5400 - Pull out inhalation valves and valve seats in oral/nasal cup", "Pull out the inhalation valves and valve seats in the oral/nasal cup (Figure 25)."),
        ("hon-fig-26", 12, 2, "Figure 26 : 5400 - Pull exhalation guard off exhalation assembly", "Pull the exhalation guard off of the exhalation assembly by tugging firmly (Figure 26)."),
        ("hon-fig-27", 12, 3, "Figure 27 : 5400 - Exhalation valve assembly out of lens (two hands)", "Turn exhalation valve assembly out of the lens. It is easier to turn if held by two hands, one inside the mask (Figure 27)."),
        ("hon-fig-28", 12, 4, "Figure 28 : 5400 - Remove orange exhalation valve from valve seat", "Remove the orange exhalation valve from the exhalation valve seat (Figure 28)."),
        ("hon-fig-29", 12, 5, "Figure 29 : 5400 - Push in on cartridge connectors to unseat from gaskets", "Push in on the cartridge connectors to unseat them from the gaskets (Figure 29)."),
        ("hon-fig-30", 12, 6, "Figure 30 : 5400 - Pull cartridge gaskets out of lens", "Pull the cartridge gaskets out of the lens (Figure 30)."),

        # Page 13 (RU6500)
        ("hon-fig-31", 13, 0, "Figure 31 : RU6500 - Remove oral/nasal cup from nozzle assembly", "RU6500 RESPIRATOR: Remove the oral/nasal cup by gently pulling it away from the nozzle assembly (Figure 31)."),
        ("hon-fig-32", 13, 1, "Figure 32 : RU6500 - Remove inhalation valve seats from oral/nasal cup", "Remove the inhalation valve seats from the oral/nasal cup (Figure 32)."),
        ("hon-fig-33", 13, 2, "Figure 33 : RU6500 - Pull out inhalation valves from valve seats", "Pull out the inhalation valves from the valve seats (Figure 33)."),
        ("hon-fig-34", 13, 3, "Figure 34 : RU6500 - Dismount nozzle cover by pushing tabs inwards", "Dismount the nozzle cover from the assembly by pushing the tabs inwards and lifting the cover upwards (Figure 34)."),
        ("hon-fig-35", 13, 4, "Figure 35 : RU6500 - Remove nozzle from lens with both thumbs", "To remove the nozzle, grasp the outside of the lens with both hands so that both thumbs can push inward and downward (Figure 35)."),
        ("hon-fig-36", 13, 5, "Figure 36 : RU6500 - Remove exhalation valve from nozzle frontward", "Remove the exhalation valve from the nozzle by pulling it frontward (Figure 36)."),
        ("hon-fig-37", 13, 6, "Figure 37 : RU6500 - Rotate cartridge connectors counter-clockwise to remove", "To remove cartridge connectors, lift locking tab and rotate connector counter-clockwise, then push inwards (Figure 37)."),
        ("hon-fig-38", 13, 7, "Figure 38 : RU6500 - Remove O-rings from cartridge connector by pulling tab", "Remove the O-rings from the cartridge connector by pulling the tab (Figure 38)."),

        # Page 14 (Connectors & Gaskets)
        ("hon-fig-39", 14, 0, "Figure 39 : RU6500 - Cartridge connector O-ring inspection and tab pull", "Inspect the cartridge connector O-ring and pull tab to separate (Figure 39)."),
        ("hon-fig-40", 14, 1, "Figure 40 : RU6500 - Pull inhalation valve from cartridge connector", "Pull the inhalation valve from the cartridge connector to remove it (Figure 40)."),
        ("hon-fig-41", 14, 2, "Figure 41 : Cartridge connector gasket installation groove side up", "Install the gasket groove side up onto the connector (Figure 41)."),
        ("hon-fig-42", 14, 3, "Figure 42 : Gasket seated groove-side up below connector threading", "The gasket must be seated below the connector threading (Figure 42)."),

        # Page 15 (7600)
        ("hon-fig-43", 15, 0, "Figure 43 : 7600 - Remove oral/nasal cup from speech diaphragm housing", "7600 RESPIRATOR: Remove the oral/nasal cup by gently pulling it away from the speech diaphragm housing (Figure 43)."),
        ("hon-fig-44", 15, 1, "Figure 44 : 7600 - Pull out inhalation valves and valve seats", "Pull out the inhalation valves and valve seats in the oral/nasal cup (Figure 44)."),
        ("hon-fig-45", 15, 2, "Figure 45 : 7600 - Unthread exhalation valve guard while holding valve seat", "Unthread exhalation valve guard from speech diaphragm housing while holding the valve seat (Figure 45)."),
        ("hon-fig-46", 15, 3, "Figure 46 : 7600 - Remove speech diaphragm assembly by unthreading nut", "Remove the speech diaphragm assembly by unthreading the speech diaphragm nut on the outside of the mask (Figure 46)."),
        ("hon-fig-47", 15, 4, "Figure 47 : 7600 - Push speech diaphragm housing into mask", "Push the speech diaphragm housing into the mask to remove it (Figure 47)."),
        ("hon-fig-48", 15, 5, "Figure 48 : 7600 - Remove orange O-rings from cartridge connector", "Push in on the cartridge connectors to remove orange O-rings (Figure 48)."),
        ("hon-fig-49", 15, 6, "Figure 49 : 7600 - Push in on cartridge connectors to unseat from gaskets", "Push in on the cartridge connectors to unseat them from the gaskets (Figure 49)."),
        ("hon-fig-50", 15, 7, "Figure 50 : 7600 - Pull cartridge gaskets out of lens", "Pull the cartridge gaskets out of the lens (Figure 50).")
    ]

    for item_id, p_num, img_idx, caption, nearby in fig_actions:
        page = doc_hon[p_num - 1]
        imgs = page.get_images()
        xref = imgs[img_idx][0]
        base = doc_hon.extract_image(xref)
        out_name = f"{item_id}.png"
        out_path = os.path.join(OUTPUT_ASSETS_DIR, out_name)
        img = Image.open(io.BytesIO(base["image"]))
        img.save(out_path, format="PNG")
        
        assets.append({
            "visual_id": item_id,
            "document_id": "hon-ia-ppe-132074",
            "source_pdf": "hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf",
            "source_page": p_num,
            "visual_type": "component_illustration",
            "caption": caption,
            "nearby_text": nearby,
            "language": "en",
            "width": img.width,
            "height": img.height,
            "file_name": out_name,
            "file_path": os.path.relpath(out_path, r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC").replace('\\', '/'),
            "sha256": compute_sha256(out_path),
            "source_provenance": f"REAL / EXTERNAL TECHNICAL DOCUMENT (Honeywell Manual p.{p_num})"
        })
        print(f"Extracted Honeywell Component Figure: {item_id} ({img.width}x{img.height})")

    # Save manifest
    print(f"\nWriting {len(assets)} visual assets to {OUTPUT_MANIFEST}...")
    with open(OUTPUT_MANIFEST, "w", encoding="utf-8") as f:
        for a in assets:
            f.write(json.dumps(a, ensure_ascii=False) + "\n")
    print(f"Successfully extracted and registered {len(assets)} visual assets!")

if __name__ == "__main__":
    extract_all()

