"""Frozen RT08-F6 V2 diagnostic. Never grants authorization or bypasses validation.

Recovered from the 2026-12-12 23:49 experiment. Pass only eligible records
and an independently known, unambiguous equipment anchor. Empty or unknown
scope must fall back. A candidate is not a production bypass decision.
"""

from collections import Counter
import re
import unicodedata


def normalize(text):
    text = unicodedata.normalize("NFKD", text.casefold())

    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
    )

    return " ".join(re.findall(r"\w+", text))


def tokens(text):
    return Counter(normalize(text).split())


def parse(corpus):
    catalogue = {}
    excluded = Counter()

    for cid, row in corpus.items():
        source = row.get("source_record", row)

        if source.get("chunk_kind") != "catalogue_record":
            excluded["not_catalogue"] += 1
            continue

        lines = [
            line.strip()
            for line in source.get("text", "").splitlines()
            if line.strip()
        ]

        if len(lines) < 3:
            excluded["insufficient_lines"] += 1
            continue

        item, reference = lines[:2]

        if not re.fullmatch(r"\d+[A-Za-z]?", item):
            excluded["unsupported_item_format"] += 1
            continue

        if not re.fullmatch(r"\d{5,}[A-Za-z]?", reference):
            excluded["unsupported_reference_format"] += 1
            continue

        anchor = source.get("section_anchor") or {}

        if not isinstance(anchor, dict):
            excluded["invalid_anchor"] += 1
            continue

        description = " ".join(lines[2:])

        catalogue[cid] = {
            "reference": reference.upper(),
            "description": description,
            "tokens": tokens(description),
            "equipment": str(anchor.get("text", "")).strip()
        }

    return catalogue, excluded


def lookup_intent(question):
    q = normalize(question)

    patterns = [
        r"what is the part number of (?:the )?(.+)",
        r"what is the reference of (?:the )?(.+)",
        r"what component corresponds to part number (.+)",
        r"quel est le numero de reference du (.+)",
        r"quel est le numero de reference de (.+)",
        r"quel composant correspond a la reference (.+)"
    ]

    for pattern in patterns:
        match = re.fullmatch(pattern, q)

        if match:
            return match.group(1)

    return None


def resolve(question, eligible, equipment, catalogue):
    if not isinstance(equipment, str) or not equipment.strip():
        return {"decision": "FALLBACK", "reason": "UNKNOWN_EQUIPMENT", "matches": []}

    target = lookup_intent(question)

    if not target:
        return {
            "decision": "FALLBACK",
            "reason": "UNQUALIFIED_INTENT",
            "matches": []
        }

    pool = {
        cid: catalogue[cid]
        for cid in eligible
        if cid in catalogue
        and catalogue[cid]["equipment"] == equipment
    }

    refs = set(re.findall(
        r"(?<![A-Za-z0-9-])\d{5,}[A-Za-z]?(?![A-Za-z0-9-])",
        question.upper()
    ))

    if len(refs) > 1:
        return {
            "decision": "AMBIGUOUS",
            "reason": "MULTIPLE_REFERENCES",
            "matches": []
        }

    if refs:
        ref = next(iter(refs))

        matches = {
            cid: row
            for cid, row in pool.items()
            if row["reference"] == ref
            and normalize(target) == normalize(ref)
        }

        mode = "EXACT_REFERENCE"

    else:
        target_tokens = tokens(target)

        matches = {
            cid: row
            for cid, row in pool.items()
            if row["tokens"]
            and row["tokens"] == target_tokens
        }

        mode = "COMPLETE_TOKEN_MATCH"

    identities = {
        row["reference"]
        for row in matches.values()
    }

    if len(identities) == 1:
        return {
            "decision": "BYPASS_CANDIDATE",
            "mode": mode,
            "reference": next(iter(identities)),
            "matches": sorted(matches)
        }

    if len(identities) > 1:
        return {
            "decision": "AMBIGUOUS",
            "mode": mode,
            "references": sorted(identities),
            "matches": sorted(matches)
        }

    return {
        "decision": "FALLBACK",
        "mode": mode,
        "matches": []
    }
