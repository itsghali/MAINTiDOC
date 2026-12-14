"""Version-aware evidence packing without changing source text."""

from maintidoc.ingestion.model import IngestionError


def contextual_manifest(manifest):
    from maintidoc.context_index import CONTEXT_SCHEMA
    from maintidoc.chunk_representation import CANDIDATE_POLICY

    config = manifest.get("config", {})

    return (
        config.get("schema_revision") == CONTEXT_SCHEMA
        and config.get("representation_policy") == CANDIDATE_POLICY
    )


def section_metadata(element):
    anchor = element.get("section_anchor")
    page = element.get("page")

    if (
        isinstance(anchor, dict)
        and type(page) is int
        and page > 0
        and type(anchor.get("page")) is int
        and anchor["page"] == page
        and isinstance(anchor.get("text"), str)
        and anchor["text"].strip()
        and len(anchor["text"]) <= 512
    ):
        return {
            "page": page,
            "text": anchor["text"]
        }

    return None


def pack_texts(chosen, budget, adaptive=False, cap=1200):
    chosen = list(chosen)

    if not chosen:
        return chosen, []

    if (
        type(budget) is not int or budget <= 0
        or type(cap) is not int or cap <= 0
        or len(chosen) > 5
    ):
        raise IngestionError("INVALID_REQUEST")

    # Preserve structural neighbor order when expansion occurred.
    if adaptive and all(score is not None for _, score in chosen):
        chosen.sort(key=lambda pair: -pair[1])

    raw = [record.payload["text"] for record, _ in chosen]

    fair = min(cap, budget // len(raw))
    allocations = [min(len(text), fair) for text in raw]

    if adaptive:
        remaining = budget - sum(allocations)

        for i, text in enumerate(raw):
            extra = min(
                remaining,
                min(cap, len(text)) - allocations[i]
            )
            allocations[i] += extra
            remaining -= extra

    return chosen, [
        text[:limit]
        for text, limit in zip(raw, allocations)
    ]


def section_fields(element, enabled):
    anchor = section_metadata(element) if enabled else None
    return {"section_anchor": anchor} if anchor is not None else {}


def prompt_source(evidence, include_document=False):
    keys = ["evidence_id", "page", "element_id", "text"]

    if include_document or "section_anchor" in evidence:
        keys += ["document_id", "version"]

    result = {key: evidence[key] for key in keys}

    if "section_anchor" in evidence:
        result["section_anchor"] = dict(evidence["section_anchor"])

    return result
