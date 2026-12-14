"""Conservative derived text normalization."""

import unicodedata

PROTECTED = frozenset(
    "\u2212-+\u00b0\u03a9\u2126%\n\t"
)


def technical_signature(text):
    return tuple(
        c for c in text
        if c.isdigit() or c in PROTECTED
    )


def normalize_search_text(text):

    candidate = unicodedata.normalize("NFC", text)

    if technical_signature(candidate) != technical_signature(text):
        candidate = text

    return candidate.translate({
        0x00A0: 0x0020,
        0x202F: 0x0020
    })
