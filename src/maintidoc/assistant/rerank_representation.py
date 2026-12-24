"""Source-preserving passage representation for reranking."""

from maintidoc.ingestion.model import IngestionError
from maintidoc.context_index import CONTEXT_SCHEMA
from maintidoc.chunk_representation import (
    embedding_text, CANDIDATE_POLICY
)


def reranker_text(element, model_manifest, profile=None):
    """Choose a representation from the recorded index policy.

    Derived text is used for scoring only, never as citation content.
    """

    config = model_manifest.get("config", {})

    policy = config.get("representation_policy")
    schema = config.get("schema_revision")

    if policy is not None or schema == CONTEXT_SCHEMA:

        if (
            policy != CANDIDATE_POLICY
            or schema != CONTEXT_SCHEMA
        ):
            raise IngestionError("INVALID_CONFIG")

        try:
            return embedding_text(element, CANDIDATE_POLICY)
        except (ValueError, KeyError, TypeError):
            raise IngestionError("CONSISTENCY_FAILED") from None

    raw = element["text"]

    if profile is None:
        return raw

    description = "\n".join(
        e["text"] for e in profile["excerpts"]
    )

    return (
        profile["title"] + "\n"
        + description
        + "\nPASSAGE ORIGINAL:\n"
        + raw
    )


def generic_reranker_text(payload, question, page_banners):
    """Bound cross-encoder padding while retaining the strongest matching span."""
    from maintidoc.assistant.context_packing import evidence_excerpt
    from maintidoc.assistant.generic_ranking import terms

    raw = payload["text"]
    banner = page_banners.get((payload.get("index_id"), payload.get("page")))
    prefix = f"[{banner[:96]}]\n" if banner and banner not in raw else ""
    return prefix + evidence_excerpt(raw, 280 - len(prefix), terms(question),
                                     table=payload.get("element_type") == "table")
