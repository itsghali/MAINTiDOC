"""Explicit placement policy for RAG query encoding."""

from enum import Enum
import re

from maintidoc.ingestion.model import IngestionError


class Placement(str, Enum):
    CPU = "cpu_fp32"
    CUDA = "cuda"


def documentary_settings(question, photo=None):
    """Assign the attachment budget before document retrieval on either UI."""
    from maintidoc.assistant.issue_catalogue import fold, requested

    visual = question.strip()[:500] if re.search(
        r'\b(figures?|schemas?|diagrams?|illustrations?|voyants?|etiquettes?|nameplates?|schematics?)\b',
        fold(question),
    ) else ''
    if not photo and requested(question):
        visual = ''
    return dict(context=4096, pages=3, images=int(bool(photo or visual)), visual=visual)


def query_placement(
    question,
    visual_query="",
    photo=None,
    photo_base64=None,
):
    """Select the worker without loading models or accessing storage."""

    if (
        not isinstance(question, str)
        or not question.strip()
        or len(question) > 2000
    ):
        raise IngestionError("INVALID_REQUEST")

    if (
        not isinstance(visual_query, str)
        or len(visual_query) > 500
    ):
        raise IngestionError("INVALID_REQUEST")

    for value in (photo, photo_base64):
        if value is not None and (
            not isinstance(value, str)
            or not value.strip()
        ):
            raise IngestionError("INVALID_REQUEST")

    if photo and photo_base64:
        raise IngestionError("INVALID_REQUEST")

    if visual_query.strip() or photo or photo_base64:
        return Placement.CUDA

    return Placement.CPU
