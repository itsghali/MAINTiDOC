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
# A locative visual reference can have a short label or compound noun before
# its head, as in "in the wiring cabinet diagram".
_QUALIFIED_VISUAL = r'(?:(?:(?:le|la|les|un|une|the|a|this|ce|cette)\s+)(?:[\w-]+\s+){0,4}|l[\x27’])?'
_VISUAL_REQUEST = re.compile(
    r'\b(?:montre(?:r|z)?|affiche(?:r|z)?|visualise(?:r|z)?|show|display|draw|see)\b'
    r'[^.!?]{0,100}\b' + _VISUAL_OBJECT + r'\b'
    r'|\b(?:sur|dans|on|in|from|according to|d.apres)\s+' + _QUALIFIED_VISUAL + _VISUAL_OBJECT + r'\b'
    r'|\b(?:analyse(?:r|z)?|decris|decrire|describe|inspect|interpret|interprete(?:r|z)?|identify)\s+'
    r'(?:(?:le|la|les|un|une|the|a|this|ce|cette)\s+|l[\x27’])?' + _VISUAL_OBJECT + r'\b'
    r'|^\s*(?:ou|where)\b[^.!?]{0,100}\b' + _VISUAL_OBJECT + r'\b'
    r'|^\s*(?:quel(?:le)?s?|which)\s+' + _VISUAL_OBJECT + r'\b'
    r'|^\s*' + _VISUAL_OBJECT + r'\b'
)


def documentary_settings(question, photo=None, *, text_first=None, generic_documentary=False):
    """Assign the attachment budget before document retrieval on either UI."""
    from maintidoc.assistant.issue_catalogue import fold, requested

    import os
    if text_first is None:
        text_first = os.environ.get('MAINTIDOC_TEXT_FIRST') == '1'
    if type(text_first) is not bool:
        raise IngestionError('INVALID_REQUEST')
    if text_first or generic_documentary:
        # Actual photo is an independent input and always gets its image slot.
        # Do not force CUDA just because the user names a lamp, label or table.
        folded = fold(question)
        # A question about a mark's geometry/colour can require a figure even
        # when the user omits the word "diagram". Only the generic route changes.
        geometry = re.search(r'\b(?:triangle|rectangle|circle|cercle|square|carre|shape|forme|'
                             r'colour|color|couleur|circulaire|triangular|triangulaire)\b', folded)
        marker = re.search(r'\b(?:marks?|markers?|symbols?|symboles?|pictograms?|pictogrammes?|'
                           r'reperes?|labels?|etiquettes?)\b', folded)
        visual = question.strip()[:500] if (_VISUAL_REQUEST.search(folded)
                  or (generic_documentary and geometry and marker)) else ''
        if not generic_documentary and not photo and requested(question):
            visual = ''
        return dict(context=4096, pages=5 if generic_documentary else 3, images=int(bool(photo or visual)), visual=visual)
    visual = question.strip()[:500] if re.search(
        r'\b(figures?|schemas?|diagrams?|illustrations?|voyants?|etiquettes?|nameplates?|schematics?)\b',
        fold(question),
    ) else ''
    if not photo and requested(question):
        visual = ''
    return dict(context=4096, pages=3, images=int(bool(photo or visual)), visual=visual)


def scoped_documentary_settings(app, question, photo=None):
    """Shared evidence budget for governed and direct documentary requests."""
    return documentary_settings(question, photo,
                                generic_documentary=getattr(app, "CANDIDATE_GENERIC_RANKING", False) is True)


def query_placement(
    question,
    visual_query="",
    photo=None,
    photo_base64=None,
    *,
    cpu_visual_text=False,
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

    if (photo and photo_base64) or type(cpu_visual_text) is not bool:
        raise IngestionError("INVALID_REQUEST")

    if photo or photo_base64 or (visual_query.strip() and not cpu_visual_text):
        return Placement.CUDA

    return Placement.CPU
