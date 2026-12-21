"""Deterministic, source-preserving text representations."""

from maintidoc.ingestion.text_normalization import normalize_search_text

RAW_POLICY = "raw-v1"
CANDIDATE_POLICY = "catalogue-context-v1"
STRUCTURE_POLICY = "structure-context-v1"


def embedding_text(element, policy=RAW_POLICY):
    """Build encoder input without modifying source evidence."""

    raw = element["text"]

    if not isinstance(raw, str):
        raise ValueError("INVALID_SOURCE_TEXT")

    if policy == RAW_POLICY:
        return raw

    if policy == STRUCTURE_POLICY:
        fields = []
        for key, label in (("document_title", "Document"), ("equipment_type", "Equipment")):
            if value := element.get(key):
                fields.append(f"{label}: {value}")
        path = [anchor["text"][:160] for anchor in element.get("section_path", [])[-4:]]
        if path:
            fields.append("Section: " + " / ".join(path))
        if header := element.get("table_header"):
            fields.append("Columns: " + " | ".join(header))
        return "\n".join([*fields, raw])

    if policy != CANDIDATE_POLICY:
        raise ValueError("UNKNOWN_CHUNK_POLICY")

    text = raw

    if "normalized_text" in element:
        expected = normalize_search_text(raw)

        if element["normalized_text"] != expected:
            raise ValueError("INVALID_NORMALIZED_TEXT")

        text = expected

    anchor = element.get("section_anchor")

    if (
        element.get("chunk_kind") == "catalogue_record"
        and isinstance(anchor, dict)
        and anchor.get("page") == element.get("page")
        and isinstance(anchor.get("text"), str)
        and anchor["text"].strip()
    ):
        return "Section : " + anchor["text"] + "\n" + text

    return text
