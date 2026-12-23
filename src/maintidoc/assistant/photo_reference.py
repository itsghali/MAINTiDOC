"""P02b (CHG-0462, narrowed CHG-0469): a question that refers to an ATTACHED image needs the image.

FROM PDF §8 p5 (MANDATORY): an unreadable photo or a non-identifiable equipment
=> clarification. When a question points at an attached image and no image was
attached, the assistant asks for it instead of naming a model from the documents
(P02 control photo-PHOTO01-nophoto named PA-100). Deterministic, before retrieval.

Only an explicit attachment marker (« jointe », « ci-jointe », « pièce jointe »,
« attached ») or a demonstrative (« cette photo », « this picture ») counts. A plain
article (« la photo », « the photograph alone », « the image of the scanned sheet »)
is a documentary question and is not flagged: the CHG-0462 version flagged those
(P02b Q36, Q50 regressions).
"""
import re
import unicodedata


def _fold(text):
    return ''.join(ch for ch in unicodedata.normalize('NFKD', (text or '').casefold())
                   if not unicodedata.combining(ch)).replace('\u2019', "'")


_NOUN = r"(?:image|photo|photographie|capture|cliche|picture|photograph|screenshot|pic)s?"
_ATTACHED = r"(?:jointe?s?|ci-jointe?s?|attachee?s?|envoyee?s?|attached|enclosed|uploaded)"
_REFERENCE = re.compile(
    rf"\b(?:(?:cette|ce|cet|ces|this|these)\s+{_NOUN}"
    rf"|{_NOUN}\s+{_ATTACHED}"
    rf"|(?:attached|uploaded|enclosed)\s+{_NOUN}"
    rf"|ci-joint(?:e|es|s)?|piece jointe|en piece jointe)\b")
_DOCUMENTARY = re.compile(r"\b(?:prendre|faire|take|joindre|attach|fournir|provide)\s+(?:une|la|cette|a|an|the|this)\s+" + _NOUN)


def refers_to_attached_image(question):
    text = _fold(question)
    if _DOCUMENTARY.search(text):
        return False
    return bool(_REFERENCE.search(text))
