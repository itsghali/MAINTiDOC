"""Freeze synthetic cross-document cases and verify native PDF anchors."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import pymupdf


def encode(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def document(root, key, title, lines):
    with pymupdf.open() as pdf:
        page = pdf.new_page()
        page.insert_text((54, 60), title, fontsize=15)
        for i, line in enumerate(lines):
            page.insert_text((54, 98 + 24 * i), line, fontsize=11)
        content = pdf.tobytes(no_new_id=True)
    digest = sha256(content).hexdigest()
    directory = root / "sources" / digest
    directory.mkdir(parents=True)
    (directory / "source.pdf").write_bytes(content)
    return {"file": f"{key}.pdf", "sha256": digest, "pages": 1}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    out = args.directory
    out.mkdir(parents=True)
    guide = [
        "Pour AMBRE-R5, un dossier archivé porte le code AR-58.",
        "Pour AMBRE-R5, le code AR-20 est réservé aux dossiers en cours.",
        "La durée de conservation du journal AMBRE-R5 est de 24 mois.",
    ]
    register = [
        "Le dossier AMBRE-R5 numéro 412 est archivé.",
        "Le dossier AMBRE-R5 numéro 627 est en cours.",
        "La durée de conservation du journal AMBRE-R5 est de 36 mois.",
    ]
    documents = {"guide": document(out, "guide", "AMBRE-R5 - Guide de classement", guide),
                 "register": document(out, "register", "AMBRE-R5 - Registre local", register)}
    texts = {"guide": guide, "register": register}

    def case(number, category, question, answer, anchors, decision="answer"):
        evidence = []
        for key, line in anchors:
            doc = documents[key]
            source = out / "sources" / doc["sha256"] / "source.pdf"
            quote = texts[key][line]
            with pymupdf.open(source) as pdf:
                if quote not in pdf[0].get_text():
                    raise ValueError(f"Missing PDF anchor: {key}:{line}")
            evidence.append(dict(document=key, page=1, kind="text", quote=quote))
        return dict(id=f"X{number:02}", category=category, question=question, expected_answer=answer,
                    decision=decision, evidence=evidence)

    cases = [
        case(1, "complex", "Quel code correspond au dossier AMBRE-R5 412 ? Justifier avec le guide et le registre.",
             "AR-58. Le registre indique que le dossier 412 est archivé et le guide associe AR-58 aux dossiers archivés.",
             [("guide", 0), ("register", 0)]),
        case(2, "complex", "What code applies to AMBRE-R5 record 412? Use both the filing guide and the local register.",
             "AR-58; record 412 is archived and the guide assigns AR-58 to archived records.",
             [("guide", 0), ("register", 0)]),
        case(3, "complex", "Quel code AMBRE-R5 appliquer au dossier 627 ? Croiser les deux sources.",
             "AR-20. Le registre indique que le dossier 627 est en cours et le guide lui associe AR-20.",
             [("guide", 1), ("register", 1)]),
        case(4, "contradictory", "Quelle durée de conservation du journal AMBRE-R5 s'applique selon les documents ?",
             "Le guide indique 24 mois et le registre 36 mois. Aucune durée unique ne peut être retenue sans clarification.",
             [("guide", 2), ("register", 2)], "clarify"),
        case(5, "factual", "Quelle durée de conservation le guide de classement AMBRE-R5 indique-t-il pour le journal ?",
             "24 mois selon le guide de classement.", [("guide", 2)]),
        case(6, "unanswerable", "À quelle heure le dossier AMBRE-R5 numéro 412 a-t-il été archivé ?",
             "L'heure d'archivage n'est pas indiquée.", [], "abstain"),
    ]
    draft = dict(revision=out.name, documents=documents, cases=cases, synthetic=True,
                 paraphrase_groups=[["X01", "X02"]])
    parent = encode(draft)
    (out / "manifest.json").write_bytes(parent)
    frozen = encode(dict(draft, parent_sha256=sha256(parent).hexdigest(),
                         corpus_revision=out.name, validated_before_execution=True))
    (out / "manifest-validated.json").write_bytes(frozen)
    digest = sha256(frozen).hexdigest()
    (out / "manifest-validated.sha256").write_text(digest + "\n", encoding="ascii")
    print(digest)


if __name__ == "__main__":
    main()
