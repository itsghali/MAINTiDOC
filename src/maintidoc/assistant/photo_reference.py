"""P02b (CHG-0462): a question that refers to an attached image needs the image.

FROM PDF §8 p5 (MANDATORY): an unreadable photo or a non-identifiable equipment
=> clarification. When the question points at an attached image ("l'image
jointe", "sur cette photo", "this picture") and no image was attached, the
assistant must ask for it instead of naming a model from the documents (P02
control photo-PHOTO01-nophoto named PA-100). Deterministic, before retrieval.
"""
import re
import unicodedata


def _fold(text):
    return ''.join(ch for ch in unicodedata.normalize('NFKD', (text or '').casefold())
                   if not unicodedata.combining(ch)).replace('\u2019', "'")


_NOUN = r"(?:image|photo|photographie|capture|cliche|picture|photograph|screenshot)s?"
_REFERENCE = re.compile(
    rf"\b(?:(?:l'|la |le |cette |ce |cet |ma |mon |votre |ta |the |this |my |attached |joined )\s*{_NOUN}"
    rf"(?:\s+(?:jointe?s?|ci-jointe?s?|attachee?s?|envoyee?s?|fournie?s?|deposee?s?|attached|above|below|provided))?"
    rf"|{_NOUN}\s+(?:jointe?s?|ci-jointe?s?|attachee?s?|attached|provided)"
    rf"|(?:sur|dans|on|in)\s+(?:l'|la |le |cette |ce |the |this )\s*{_NOUN}"
    rf"|ci-joint(?:e|es|s)?|piece jointe)\b")
_DOCUMENTARY = re.compile(
    r"\b(?:prendre|faire|take|joindre|attach|fournir|provide)\s+(?:une|la|a|an|the)\s+" + _NOUN
    + r"|" + _NOUN + r"\s+(?:du|de la|de l'|des|de|of the|of|on|in|at|sur la|dans le)?\s*"
    r"(?:manuel|document|notice|schema|figure|fig|manual|guide|chapitre|chapter|section|page|p\.?\s*\d|\d)")


def refers_to_attached_image(question):
    text = _fold(question)
    if _DOCUMENTARY.search(text):
        return False
    return bool(_REFERENCE.search(text))
