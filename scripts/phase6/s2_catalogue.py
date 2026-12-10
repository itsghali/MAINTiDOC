"""Extract verifiable ordering-table entries from the three fixed MAINTiDOC editions."""

from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import os.path
import re

from verify_s1 import require


@dataclass(frozen=True)
class Entry:
    source: str
    page: int
    block: int
    group: str
    language: str
    start: int
    end: int
    key: str
    description: str
    text: str

    def reference(self, digest, grade):
        return dict(source=self.source, source_sha256=digest, page=self.page, block=self.block,
                    start=self.start, end=self.end, text_sha256=sha256(self.text.encode("utf-8")).hexdigest(),
                    language=self.language, grade=grade, catalogue_key=self.key, catalogue_group=self.group)


HONEYWELL_ITEM = re.compile(r"(?<!\S)\d{1,2}[abc]?(?:\s*[&/]\s*\d{1,2})?\s+((?:[A-Z]{1,3})?\d{5,}[A-Z]?(?:-H5)?)(?=\s)")
SEARCHLINE_CODE = re.compile(r"(?:\d{5}-[A-Z]-\d{4}|\d{4}[A-Z]\d{4}|\d{3}-\d{3}-\d{3}|\d{4}-\d{4})(?=\s)")
SERIES_CODE = re.compile(r"(?<!\S)((?:S3K|SPXCD)[A-Z0-9]+)(?=\s)")


def text_blocks(doc, page):
    return {block[5]: " ".join(block[4].split()) for block in doc[page - 1].get_text("blocks") if block[6] == 0}


def from_matches(source, page, block, group, lang, text, pattern, start=0, end=None):
    end = len(text) if end is None else end
    matches = list(pattern.finditer(text, start, end))
    for i, match in enumerate(matches):
        stop = matches[i + 1].start() if i + 1 < len(matches) else end
        desc = text[match.end():stop].strip()
        require(bool(desc), f"Empty catalogue description at {source}/{page}/{block}")
        row = text[match.start():stop].rstrip()
        yield Entry(source, page, block, group, lang, match.start(), match.start() + len(row),
                    match.group(1) if match.lastindex else match.group(0), desc, row)


def honeywell_entries(pdf):
    entries = []
    source = "honeywell_rev_a"
    for page, model, indexes in ((18, "5400", (21, 22, 23)), (19, "7600", (25, 26, 27)),
                                 (20, "RU6500", (25, 26, 27, 28))):
        blocks = text_blocks(pdf, page)
        for block in indexes:
            text = blocks[block]
            stop = text.find(" Complete Assemblies")
            entries.extend(from_matches(source, page, block, model, "en", text, HONEYWELL_ITEM,
                                        end=None if stop == -1 else stop))

    return entries


def gather_entries(pdfs):
    entries = honeywell_entries(pdfs["honeywell_rev_a"])
    source = "searchline_fr"
    for page in range(106, 110):
        for block, text in text_blocks(pdfs[source], page).items():
            code = SEARCHLINE_CODE.match(text)
            if not code:
                continue
            desc = text[code.end():].strip()
            if 2 <= len(desc.split()) and len(list(SEARCHLINE_CODE.finditer(text))) == 1:
                entries.append(Entry(source, page, block, "Annexe C", "fr", 0, len(text), code.group(), desc, text))

    source = "series_3000"
    blocks = text_blocks(pdfs[source], 35)
    desc_groups = (
        (2, "transmitters", None, None),
        (4, "serviceable sensors", None, "Accessories "),
        (4, "accessories", "Accessories ", None),
        (5, "accessories", None, "Consumables: "),
        (5, "spare cells", "Consumables: ", " Spares "),
        (5, "spares", " Spares ", None),
    )
    for block, group, start_marker, end_marker in desc_groups:
        text = blocks[block]
        start = text.index(start_marker) + len(start_marker) if start_marker else 0
        end = text.index(end_marker, start) if end_marker else None
        entries.extend(from_matches(source, 35, block, group, "en", text, SERIES_CODE, start, end))

    counts = Counter((item.source, item.key) for item in entries)
    unique = [item for item in entries if counts[item.source, item.key] == 1]
    return unique


def catalogue_question(entry):
    if entry.source == "honeywell_rev_a":
        return f"What component does part number {entry.key} identify in the Honeywell {entry.group} replacement-parts table?"
    if entry.source == "searchline_fr":
        return f"À quoi correspond la référence {entry.key} dans l’annexe C du Searchline Excel ?"
    return f"What does part number {entry.key} identify in the Series 3000 MkII ordering information?"


def compatible_negative(positive, negative):
    if (positive.source != negative.source or positive.group != negative.group or positive.key == negative.key
            or positive.key.casefold() in negative.text.casefold()
            or positive.description.casefold() == negative.description.casefold()):
        return False
    overlap, prefix = similarity(positive, negative)
    return overlap > 0 or prefix >= 4


def similarity(positive, negative):
    words = re.compile(r"[^\W_]+")
    a = set(words.findall(positive.description.casefold()))
    b = set(words.findall(negative.description.casefold()))
    prefix = len(os.path.commonprefix([positive.key, negative.key]))
    return len(a & b) / len(a | b), prefix
