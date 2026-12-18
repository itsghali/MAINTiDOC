"""Construct a synthetic French holdout with vocabulary and layouts disjoint from baseline."""
import hashlib
import json
from pathlib import Path

import pymupdf

OUT = Path(__file__).resolve().parents[2] / "data/phase6/s4/qualification-holdout-v1"


def text(page, value, *, y=56, size=12):
    page.insert_text((46, y), value, fontsize=size)


def write_doc(docs, key, title, pdf):
    data = pdf.tobytes(no_new_id=True)
    digest = hashlib.sha256(data).hexdigest()
    destination = OUT / "sources" / digest / "source.pdf"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    docs[key] = dict(file=title, sha256=digest, pages=len(pdf))


def freeze():
    if (OUT / "manifest-validated.json").exists():
        raise FileExistsError("Holdout is already frozen")
    docs, cases = {}, []
    with pymupdf.open() as pdf:
        pg = pdf.new_page()
        text(pg, "Logistique | Station de pesage ESTUAIRE-L7", size=18)
        text(pg, "Le registre papier porte la référence EST-JR-06.\n"
                 "La fiche de contrôle standard a pour identifiant PES-F12.\n"
                 "Le témoin jaune signale soit une tare temporaire, soit une pesée annulée.\n"
                 "Pour distinguer les deux états, relever le message et l'heure affichés.", y=102)
        pg = pdf.new_page()
        text(pg, "Historique ESTUAIRE-L7 | lot T-84", size=18)
        text(pg, "Le lot T-84 a été suspendu après une perte de liaison avec le terminal.\n"
                 "La reprise documentaire requiert le journal des événements et la copie\n"
                 "du dernier bordereau validé. L'opérateur compare les deux horodatages.", y=104)
        pg = pdf.new_page()
        text(pg, "Annexe | code des procédures de pesage", size=18)
        text(pg, "Référence du bordereau : PES-B03.\n"
                 "Le bordereau doit avoir deux signatures : celle de l'opérateur\n"
                 "et celle du responsable de quai.", y=105)
        write_doc(docs, "weighing", "Estuaire-L7 — manuel de pesage.pdf", pdf)

    with pymupdf.open() as pdf:
        pg = pdf.new_page()
        text(pg, "Atelier textile | Inspecteur de trame VELA-M4", size=18)
        columns = (46, 210, 308, 415)
        for n, row in enumerate([
            ("Mode", "Code", "Limite basse", "Limite haute"),
            ("Essai de trame", "TM-21", "31 %", "47 %"),
            ("Observation", "TM-38", "7 %", "19 %"),
            ("Transmission", "TM-62", "11 %", "26 %"),
        ]):
            y = 117 + 29 * n
            pg.draw_rect(pymupdf.Rect(38, y - 18, 543, y + 8),
                         color=(.7, .75, .8), fill=(.91, .95, .97) if n == 0 else (1, 1, 1))
            for x, cell in zip(columns, row):
                pg.insert_text((x, y), cell, fontsize=11)
        text(pg, "Pour TM-21, le rapport compare les observations entre deux postes.\n"
                 "Pour TM-62, le rapport indique le poste destinataire et son canal.", y=271)
        write_doc(docs, "textile", "VELA-M4 — seuils de simulation.pdf", pdf)

    with pymupdf.open() as pdf, pymupdf.open() as plate:
        pg = pdf.new_page()
        text(pg, "Conservation | Vitrine de musée ORIEL-K3", size=18)
        text(pg, "La planche originale montre les deux zones d'observation.\n"
                 "Les valeurs du capteur sont archivées dans un registre externe.\n"
                 "Le contrôle documentaire porte la référence ORI-F08.", y=103)
        canvas = plate.new_page(width=490, height=350)
        canvas.insert_text((20, 40), "ORIEL-K3 | Vue de la vitrine", fontsize=18)
        canvas.draw_rect(pymupdf.Rect(18, 107, 472, 316), color=(.2, .2, .2), width=2)
        canvas.draw_circle((136, 197), 45, fill=(.52, .16, .79))
        canvas.draw_rect(pymupdf.Rect(300, 151, 383, 238), fill=(.95, .46, .08))
        canvas.insert_text((99, 273), "Zone A", fontsize=15)
        canvas.insert_text((310, 273), "Zone B", fontsize=15)
        pg = pdf.new_page()
        pg.insert_image(pymupdf.Rect(45, 65, 550, 425), pixmap=canvas.get_pixmap(matrix=pymupdf.Matrix(2, 2)))
        write_doc(docs, "museum", "ORIEL-K3 — vitrine de musée.pdf", pdf)

    def ask(category, question, expected, refs=(), decision="answer"):
        items = []
        for key, page, quote, kind in refs:
            entry = docs[key]
            with pymupdf.open(OUT / "sources" / entry["sha256"] / "source.pdf") as src:
                if kind == "visual":
                    assert src[page - 1].get_images() and not src[page - 1].get_text().strip()
                else:
                    assert " ".join(quote.split()) in " ".join(src[page - 1].get_text().split())
            items.append(dict(document=key, page=page, kind=kind,
                              **({"observation": quote} if kind == "visual" else {"quote": quote})))
        cases.append(dict(id=f"H{len(cases) + 1:02}", category=category, question=question,
                          expected_answer=expected, decision=decision, evidence=items))

    ask("factual", "Quelle est la référence du registre papier de la station ESTUAIRE-L7 ?", "EST-JR-06.",
        [("weighing", 1, "Le registre papier porte la référence EST-JR-06.", "text")])
    ask("complex", "Pourquoi le lot T-84 a-t-il été suspendu et quelles pièces faut-il comparer pour sa reprise documentaire ?",
        "Perte de liaison avec le terminal. Comparer les horodatages du journal et du dernier bordereau validé.",
        [("weighing", 2, "Le lot T-84 a été suspendu après une perte de liaison avec le terminal.", "text"),
         ("weighing", 2, "du dernier bordereau validé. L'opérateur compare les deux horodatages.", "text")])
    ask("complex", "Pour ESTUAIRE-L7, quelle pièce validée sert à la reprise du lot T-84 et par qui doit-elle être signée ?",
        "Le dernier bordereau validé, signé par l'opérateur et le responsable de quai.",
        [("weighing", 2, "du dernier bordereau validé.", "text"),
         ("weighing", 3, "celle du responsable de quai.", "text")])
    ask("ambiguous", "Le témoin jaune de la station ESTUAIRE-L7 est allumé. Quel état précis indique-t-il ?",
        "Deux états possibles : tare temporaire ou pesée annulée. Demander le message et l'heure.",
        [("weighing", 1, "une tare temporaire, soit une pesée annulée.", "text")], "clarify")
    ask("unanswerable", "Quel est le numéro de série du terminal de pesage ESTUAIRE-L7 ?",
        "Le corpus ne le précise pas.", decision="abstain")
    ask("table", "Quel est l'intervalle de limites du mode TM-21 de VELA-M4, avec son unité ?",
        "31 à 47 %.", [("textile", 1, "Essai de trame TM-21 31 % 47 %", "text")])
    ask("table", "Entre Observation et Transmission, quel mode VELA-M4 a la limite haute la plus élevée et de combien ?",
        "Transmission : 26 % contre 19 %, soit 7 points.", [
            ("textile", 1, "Observation TM-38 7 % 19 %", "text"),
            ("textile", 1, "Transmission TM-62 11 % 26 %", "text")])
    ask("factual", "Pour VELA-M4, que doit indiquer le rapport du mode de transmission TM-62 ?",
        "Le poste destinataire et son canal.", [
            ("textile", 1, "Pour TM-62, le rapport indique le poste destinataire et son canal.", "text")])
    ask("visual", "Dans la figure de la vitrine ORIEL-K3, laquelle des deux zones est représentée par un cercle et de quelle couleur est-il ?",
        "Zone A, violet.", [("museum", 2, "Cercle violet à gauche, étiquette Zone A.", "visual")])
    ask("visual", "Dans la figure de la vitrine ORIEL-K3, quelle forme et quelle couleur repèrent la zone B ?",
        "Un rectangle orange.", [("museum", 2, "Rectangle orange à droite, étiquette Zone B.", "visual")])
    ask("unanswerable", "Quelle température exacte le capteur ORIEL-K3 a-t-il enregistrée en dernier ?",
        "Mesure absente du corpus, archivée dans un registre externe.",
        [("museum", 1, "Les valeurs du capteur sont archivées dans un registre externe.", "text")], "abstain")
    ask("factual", "Quelle est la référence du contrôle documentaire de la vitrine ORIEL-K3 ?",
        "ORI-F08.", [("museum", 1, "Le contrôle documentaire porte la référence ORI-F08.", "text")])
    draft = dict(revision=OUT.name, documents=docs, cases=cases, synthetic=True)
    parent = (json.dumps(draft, ensure_ascii=False, indent=2) + "\n").encode()
    (OUT / "manifest.json").write_bytes(parent)
    frozen = dict(draft, parent_sha256=hashlib.sha256(parent).hexdigest(),
                  corpus_revision=OUT.name, validated_before_execution=True)
    blob = (json.dumps(frozen, ensure_ascii=False, indent=2) + "\n").encode()
    digest = hashlib.sha256(blob).hexdigest()
    (OUT / "manifest-validated.json").write_bytes(blob)
    (OUT / "manifest-validated.sha256").write_text(digest + "\n", encoding="ascii")
    print(digest)


if __name__ == "__main__":
    freeze()
