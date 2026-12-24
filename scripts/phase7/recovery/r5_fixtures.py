"""Synthetic R5 inputs and passage judgments. No application-specific rules."""

import pymupdf as pdf


def make_fixtures(directory):
    creation = directory / "fixtures"
    creation.mkdir()
    docs = {}
    with pdf.open() as doc:
        doc.set_metadata({"title": "MX fixture handbook"})
        page = doc.new_page()
        page.insert_text((45, 35), "MX WORKSHOP", fontsize=18)
        page.insert_text((45, 100), "2.1 Inspection sequence", fontsize=16)
        # Object stream is deliberately interleaved.
        for x, y, content in [
            (45, 150, "Prerequisite: isolate MX-41 before inspection."),
            (340, 150, "MX-42 has a different connector."),
            (45, 225, "1. Inspect the support bracket."),
            (340, 225, "Its connector is REF-4207."),
            (45, 720, "2. Record the clearance in mm."),
        ]:
            page.insert_text((x, y), content)
        page = doc.new_page()
        page.insert_text((45, 35), "MX WORKSHOP", fontsize=18)
        page.insert_text((45, 105), "3. Attach the completed inspection record.")
        page.insert_text((45, 190), "3.1 Spare parts", fontsize=16)
        for y, values in enumerate([
            ("Component", "Reference", "Model"),
            ("Connector", "REF-4107", "MX-41"),
            ("Seal", "REF-4108", "MX-41"),
            ("Cover", "REF-4109", "MX-41"),
        ], 11):
            for x, value in zip((45, 200, 355), values):
                page.insert_text((x, y * 22), value)
        path = creation / "mx.pdf"
        doc.save(path)
        docs["mx"] = path

    with pdf.open() as doc:
        doc.set_metadata({"title": "Banc HX — manuel français"})
        for index, rows in enumerate([
            [("Composant", "Référence", "Valeur (mm)"),
             ("Goupille", "HX-813", "12"), ("Douille", "HX-814", "16")],
            [("Composant", "Référence", "Valeur (mm)"),
             ("Bride", "HX-815", "24"), ("Capot", "HX-816", "30")],
        ]):
            page = doc.new_page()
            top = 708 if index == 0 else 75
            for y in range(top, top + 61, 20):
                page.draw_line((50, y), (470, y))
            for x in (50, 190, 330, 470):
                page.draw_line((x, top), (x, top + 60))
            for i, values in enumerate(rows):
                for x, value in zip((57, 197, 337), values):
                    page.insert_text((x, top + 14 + i * 20), value)
            if index:
                page.draw_circle((220, 240), 24)
                page.draw_line((202, 221), (238, 259))
                page.insert_text((182, 305), "Figure 1 : vue de la bride")
                page.set_rotation(90)
        # Raster-only third page inside the same document.
        with pdf.open() as scan:
            original = scan.new_page()
            original.insert_text((55, 100), "Banc HX - inspection", fontsize=20)
            original.insert_text((55, 150), "Code HX-917. Jeu nominal 2,5 mm.", fontsize=18)
            original.insert_text((55, 205), "Pression nominale : 7 bar.", fontsize=18)
            image = original.get_pixmap(dpi=200)
            doc.new_page().insert_image(original.rect, pixmap=image)
            raster = pdf.open()
            raster.new_page().insert_image(original.rect, pixmap=image)
            path = creation / "scan.pdf"
            raster.save(path)
            raster.close()
            docs["scan"] = path
        path = creation / "hx.pdf"
        doc.save(path)
        docs["hx"] = path
    return docs


# Each requirement must co-occur in one passage on its source page.
# A complete case requires all such passages.
CASES = (
    ("history-connector", "history", "eddfe61d", "What is the cartridge connector reference?",
     [(18, ["770016", "Cartridge connector"])]),
    ("history-valve", "history", "eddfe61d", "What is the part number of the exhalation valve?",
     [(18, ["770018", "Exhalation valve"])]),
    ("history-connector-pack", "history", "eddfe61d", "What is the cartridge connector two-pack reference?",
     [(20, ["RP805002", "Cartridge connector"])]),
    ("history-procedure", "history", "caec09fa", "Quelles sont toutes les étapes de PROC-SAN-01 ?",
     [(6, ["Enregistrer date/heure"]), (6, ["Verifier le perimetre affecte"]),
      (6, ["Rechercher les passages"]), (6, ["Consulter les evenements"]),
      (6, ["Preciser preuves"]), (6, ["Preparer un brouillon"]),
      (6, ["Attendre l’approbation explicite"])]),
    ("history-intro", "history", "c370dbd7",
     "In the Series 3000 MkII introduction, what type of electrical output does the transmitter use?",
     [(5, ["2 wire 4-20mA", "loop (sink)"])]),
    ("mx-parts", "development", "mx", "Which reference belongs to the MX-41 connector?",
     [(2, ["Connector", "REF-4107", "MX-41"])]),
    ("mx-procedure", "development", "mx", "What must happen before inspection, and what are all three steps?",
     [(1, ["isolate MX-41"]), (1, ["Inspect the support bracket"]),
      (1, ["Record the clearance"]), (2, ["Attach the completed inspection record"])]),
    ("hx-bride", "independent", "hx", "Quelle est la cote de la bride HX-815 ?",
     [(2, ["Bride", "HX-815", "24"])]),
    ("hx-caption", "independent", "hx", "Quelle figure montre la vue de la bride ?",
     [(2, ["Figure 1", "vue de la bride"])]),
    ("hx-ocr", "independent", "scan", "Quel est le jeu nominal de HX-917 ?",
     [(1, ["HX-917", "2,5 mm"])]),
    ("hx-pressure", "independent", "hx", "Quelle est la pression nominale du banc HX ?",
     [(3, ["7 bar"])]),
)
