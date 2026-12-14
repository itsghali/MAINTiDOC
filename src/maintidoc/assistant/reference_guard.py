"""Bounded deterministic guard for authenticated catalogue rows."""

import re
import unicodedata

from maintidoc.ingestion.model import IngestionError
from maintidoc.assistant.context_packing import section_metadata


def normalize_statement(text):
    return "".join(
        c for c in unicodedata.normalize("NFD", text)
        if unicodedata.category(c) != "Mn"
    )


def stated_reference(statement):
    statement = normalize_statement(statement)

    match = re.fullmatch(
        r"(?:the\s+|la\s+)?"
        r"(?:part number|reference(?: constructeur)?)"
        r"\b.*\b(?:is|est)\s+"
        r"([A-Za-z0-9][A-Za-z0-9_/-]*"
        r"(?:\.[A-Za-z0-9_/-]+)*)",
        statement.strip().rstrip(".!?"),
        re.IGNORECASE
    )

    return match.group(1) if match else None


def is_reference(text):
    return (
        bool(re.fullmatch(r"[A-Za-z0-9_./-]{4,64}", text))
        and any(c.isdigit() for c in text)
    )


def row_reference(text):
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    if (
        len(lines) >= 3
        and re.fullmatch(r"\d{1,3}", lines[0])
        and is_reference(lines[1])
    ):
        return lines[1]

    if len(lines) >= 2 and is_reference(lines[0]):
        return lines[0]

    return None


def build_catalogue_rows(evidence, elements, chosen):
    """Internal mapping from authorized ingestion and retrieval records."""

    originals = {
        element["element_id"]: element
        for element in elements
    }

    records = {
        record.payload["element_id"]: record.payload
        for record, _ in chosen
    }

    rows = {}

    for item in evidence:
        if item["kind"] != "text":
            continue

        original = originals.get(item["element_id"])
        payload = records.get(item["element_id"])

        if original is None or payload is None:
            raise IngestionError("CONSISTENCY_FAILED")

        if original.get("chunk_kind") != payload.get("chunk_kind"):
            raise IngestionError("CONSISTENCY_FAILED")

        if original.get("chunk_kind") != "catalogue_record":
            continue

        raw = original["text"]

        if (
            raw != payload["text"]
            or not item["text"]
            or not raw.startswith(item["text"])
            or item["page"] != original["page"]
            or item.get("section_anchor") != section_metadata(original)
        ):
            raise IngestionError("CONSISTENCY_FAILED")

        rows[item["evidence_id"]] = raw

    return rows


def validate_reference_claims(answer, evidence, catalogue_rows):
    """Fail closed for reference assertions in the bounded V2 policy."""

    if not isinstance(catalogue_rows, dict):
        raise IngestionError("INVALID_REQUEST")

    sources = {
        item["evidence_id"]: item
        for item in evidence
    }

    for source_id, raw in catalogue_rows.items():
        source = sources.get(source_id)

        if (
            source is None
            or source["kind"] != "text"
            or not isinstance(raw, str)
            or not source["text"]
            or not raw.startswith(source["text"])
        ):
            raise IngestionError("CONSISTENCY_FAILED")

    checked = []

    for claim in answer["claims"]:
        source_id = claim["source_id"]
        statement = normalize_statement(claim["statement"])

        reference_intent = bool(re.search(
            r"\b(?:part number|reference)\b",
            statement,
            re.IGNORECASE
        ))

        if source_id not in catalogue_rows:
            if reference_intent:
                raise IngestionError("UNSUPPORTED_CITATION")
            continue

        declared = stated_reference(claim["statement"])
        actual = row_reference(catalogue_rows[source_id])

        quote_lines = [
            line.strip()
            for line in claim["quote"].splitlines()
        ]

        if (
            declared is None
            or actual is None
            or declared != actual
            or actual not in quote_lines
        ):
            raise IngestionError("UNSUPPORTED_CITATION")

        checked.append(source_id)

    return checked
