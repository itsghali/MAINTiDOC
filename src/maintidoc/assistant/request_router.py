"""Explicit placement policy for RAG query encoding."""

from enum import Enum
import re

from maintidoc.ingestion.model import IngestionError


class Placement(str, Enum):
    CPU = "cpu_fp32"
    CUDA = "cuda"


# Explicit visual requests, not mere mentions of an illustrated component.
# This is an opt-in intent heuristic, independent of document names or contents.
_VISUAL_OBJECT = r'(?:figures?|schemas?|diagrams?|illustrations?|images?|photos?|dessins?|plans?|schematics?|pictures?|drawings?|nameplates?|plaques signaletiques?)'
_VISUAL_REQUEST = re.compile(
    r'\b(?:montre(?:r|z)?|affiche(?:r|z)?|visualise(?:r|z)?|show|display|draw|see)\b'
    r'[^.!?]{0,100}\b' + _VISUAL_OBJECT + r'\b'
    r'|\b(?:sur|dans|on|in|from|according to|d.apres)\s+(?:(?:le|la|les|un|une|the|a|this|ce|cette)\s+|l[\x27’])?'
    + _VISUAL_OBJECT + r'\b'
    r'|\b(?:analyse(?:r|z)?|decris|decrire|describe|inspect|interpret|interprete(?:r|z)?|identify)\s+'
    r'(?:(?:le|la|les|un|une|the|a|this|ce|cette)\s+|l[\x27’])?' + _VISUAL_OBJECT + r'\b'
    r'|^\s*(?:ou|where)\b[^.!?]{0,100}\b' + _VISUAL_OBJECT + r'\b'
    r'|^\s*' + _VISUAL_OBJECT + r'\b'
)


def documentary_settings(question, photo=None, *, text_first=None):
    """Assign the attachment budget before document retrieval on either UI."""
    from maintidoc.assistant.issue_catalogue import fold, requested

    import os
    if text_first is None:
        text_first = os.environ.get('MAINTIDOC_TEXT_FIRST') == '1'
    if type(text_first) is not bool:
        raise IngestionError('INVALID_REQUEST')
    if text_first:
        # Actual photo is an independent input and always gets its image slot.
        # Do not force CUDA just because the user names a lamp, label or table.
        visual = question.strip()[:500] if _VISUAL_REQUEST.search(fold(question)) else ''
        if not photo and requested(question):
            visual = ''
        return dict(context=4096, pages=3, images=int(bool(photo or visual)), visual=visual)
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
