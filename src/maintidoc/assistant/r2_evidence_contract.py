"""Bounded quote units from authorized text, kept separate from model claims."""

import re
import unicodedata

from maintidoc.assistant.grounding import normalized
from maintidoc.ingestion.model import IngestionError


_CAPTION = re.compile(r"^\s*(?:fig(?:ure)?|table(?:au)?|diagram|sch.ma|illustration)\s*[. #:-]*\d+", re.I)
_END = re.compile(r"[.!?](?=\s+|$)")
_OPEN_TAIL = re.compile(
    r"\b(?:and|or|of|by|from|with|to|the|for|at|in|is|are|was|were|a|an|"
    r"et|ou|de|du|des|par|avec|dans|pour|un|une|le|la|les|est|sont)\s*$", re.I
)
_NUMBERED = re.compile(r"(?m)^\s*\d+[.)][\t ]+\S")
_ARTIFACT = re.compile(r"\.{3}|\u2026")


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold())
                   if not unicodedata.combining(c)).replace("\u2019", "'")


def complete_units(text, *, fragment=False):
    """PDF line breaks are soft; rows and numbered clauses have structural boundaries."""
    if not text or _CAPTION.match(text):
        return []
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    rows = [l for l in lines if l.count("|") >= 1]
    if len(rows) >= 2 or (len(lines) == 1 and rows):
        # Keep intact rows; skip rule lines and rows with empty edge cells.
        units = [l for l in rows if any(c.isalnum() for c in l)
                 and all(cell.strip() for cell in l.split("|"))]
    else:
        marks = [m.start() for m in _NUMBERED.finditer(text)]
        if marks:
            clauses = [text[i:j] for i,j in zip([0]+marks,marks+[len(text)],strict=True) if i < j]
        else:
            clauses = [text]
        units = []
        for clause in clauses:
            start = 0
            for match in _END.finditer(clause):
                chunk = clause[start:match.end()].strip()
                # Protect list numbering, decimal tokens, and short abbreviations.
                if len(chunk) < 12 or re.search(r"(?:\b[A-Za-z]|\b(?:Mr|Dr|No|approx))\.$",chunk):
                    continue
                if fragment and not units:
                    start = match.end()
                    continue
                units.append(chunk)
                start = match.end()
            tail = clause[start:].strip()
            # A single, uncut source block can be a complete table cell or
            # a diagram-free factual phrase even without terminal punctuation.
            if not fragment and start == 0 and tail:
                units.append(tail)
    result = []
    for unit in units:
        s = normalized(unit)
        if (12 <= len(s) <= 480 and not _ARTIFACT.search(s)
                and not s.endswith((",",":",";","-")) and not _OPEN_TAIL.search(s)
                and s not in result):
            result.append(s)
    return result


def verified_units(raw, excerpt, *, truncated_start=False, truncated_end=False):
    """Use source boundaries even when the context packer clipped the excerpt."""
    view = normalized(excerpt)
    units = complete_units(raw, fragment=truncated_start or truncated_end)
    return [u for u in units if u in view][:12]


def quote_units(evidence):
    return {
        f"@{e['evidence_id']}.{i}": (e['evidence_id'], text)
        for e in evidence if e['kind'] == 'text'
        for i,text in enumerate(e.get('r2_quote_units', ()),1)
    }


def render_quotes(candidate, allowed):
    from maintidoc.assistant.quote_links import resolve_quote_links
    # Binding is per request and per source; no literal, unregistered quote survives.
    return resolve_quote_links(candidate, allowed, required=True)


def reviewable_claims(candidate, evidence):
    """Drop only failed spans; never make a new claim or draw a quote elsewhere."""
    eligible = {(source,normalized(text)) for source,text in quote_units(evidence).values()}
    retained=[c for c in candidate["claims"] if (c["source_id"],normalized(c["quote"])) in eligible]
    return dict(candidate,claims=retained)


_MEANING = re.compile(r"(?:\bque signifie\b|\b(?:quelle|quel) est la cause\b|\bpourquoi\b|\bwhat (?:does .+ mean|causes)\b|\bwhy\b)")
_TIME = re.compile(r"(?:\blors de\b|\bau moment\b|\bpendant\b|\bwhen\b|\bduring\b|\bupon\b|\bat startup\b)")
_CAUSE = re.compile(r"(?:\bsignifie\b|\bcar\b|\bparce que\b|\bdu[e]? a\b|\bcorrespond a\b|\bne .*? pas\b|\bbecause\b|\bmeans\b|\bcaused by\b|\bdue to\b|\bfailed to\b)")


def clearly_incomplete(question, claims):
    """Necessary check, not an entailment oracle: timing alone is not a cause."""
    if not claims or not _MEANING.search(fold(question)):
        return False
    statements = [fold(c["statement"]) for c in claims]
    return all(_TIME.search(s) and not _CAUSE.search(s) for s in statements)


def coverage_packet(question, candidate):
    # It is impossible for this call to infer coverage from rejected claims or
    # quote-only facts. It receives no raw source or first-verifier verdict.
    return dict(question=question, statements=[c["statement"] for c in candidate["claims"]])


def require_coverage(value):
    if not isinstance(value, dict) or set(value) != {"answer_coverage"}:
        raise IngestionError("INVALID_RESPONSE")
    result=value["answer_coverage"]
    if result not in ("complete","partial","unrelated","ambiguous"):
        raise IngestionError("INVALID_RESPONSE")
    return result
