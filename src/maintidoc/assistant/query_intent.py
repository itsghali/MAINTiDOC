"""Bounded bilingual retrieval signals. User identifiers stay verbatim."""
from dataclasses import dataclass
import re

from maintidoc.assistant.candidate_ranking import lexical_tokens


_IDENTIFIER = re.compile(
    r"(?<!\w)(?<![A-Za-z0-9][-.:/])(?=[\w./:-]*\d)(?=[\w./:-]*[A-Za-z])"
    r"[A-Za-z0-9]+(?:[-.:/][A-Za-z0-9]+)*(?!\w|[-.:/][A-Za-z0-9])"
)
_MODEL = re.compile(
    r"\b(?:models?|modèles?|series|séries?|equipment|équipement)\s+"
    r"([A-Za-z][A-Za-z0-9-]*(?:[ \t]+\d{2,}[A-Za-z0-9-]*)?)", re.I
)
_REFERENCE = re.compile(r"\b(?:codes?|refs?|references?|références?|part numbers?)\s*[:#]?\s*(\d{3,})\b", re.I)
_QUANTITY = re.compile(r"(?<!\w)\d+(?:[.,]\d+)?\s*(?:°[CF]|mV|kV|VDC|VAC|V|mA|A|"
                       r"kW|W|kg|mm|cm|m|kPa|Pa|bar|psi|ms|s|min|h|Hz|%)(?!\w)", re.I)
_ABBREVIATION = re.compile(r"(?<!\w)(?<![A-Za-z0-9][-.:/])[A-Z]{2,8}(?!\w|[-.:/][A-Za-z0-9])")
_POSSIBLE = re.compile(
    r"\b(?:causes? possibles?|possible causes?|documented causes?|causes? documentees?|"
    r"peut indiquer|peut signifier|peuvent indiquer|peuvent signifier|what (?:can|may|could) .+ (?:indicate|mean))\b"
)
_DIAGNOSIS = re.compile(r"\b(?:exact diagnosis|diagnostic exact|root cause|cause racine|cause exacte|exact cause|"
                        r"what is the cause|quelle est la cause)\b")
_COMPARISON = re.compile(r"\b(?:compare|compares|comparez|comparer|comparison|comparaison|versus|vs|différences?|differences?)\b")
_PROCEDURE = re.compile(r"\b(?:procedures?|steps?|etapes?|prerequisites?|prerequis|sequence|avant de|before|"
                        r"checks? (?:are listed|should|must)|verifications? (?:a effectuer|requises?))\b"
                        r"|\b(?:how (?:to|do|should)|comment)\b")
_TROUBLE = re.compile(
    r"\b(?:troubleshoot\w*|depann\w*|symptoms?|symptomes?|faults?|defauts?|alarms?|alarmes?|"
    r"voyants?|indicateurs?|indicators?|led|messages? d.?erreur|error messages?|affiche(?:-t-il)?)\b"
)
_STATUS_PHRASE = re.compile(
    r"(?<!^)(?<![.!?]\s)\b([A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,}){1,2})\b"
)
_STATUS_CUE = re.compile(
    r"\b(?:fail(?:ed|ure)?|fault|error|alarm|warn(?:ing)?|block(?:ed)?|lost|low|high|"
    r"timeout|offline|invalid|mismatch|overheat|trip|defect|alert|blocked|degraded)\b",
    re.I,
)
_PART = re.compile(r"\b(?:part numbers?|component references?|references?|pieces?|composants?|components?)\b")
_NUMERIC = re.compile(r"\b(?:tension|voltage|pressure|pression|courant|current|duree|duration|temperature|"
                      r"dimensions?|specification|valeur|value|combien|how much)\b")
_ANAPHORA = re.compile(r"^(?:et|and|puis|then|also|aussi)\b|"
                       r"\b(?:its|their|same|meme|precedent\w*|previous)\b|"
                       r"\b(?:it|them|celui-ci|celle-ci|cela|ca)\b|"
                       r"\b(?:sa|son|ses)\s+(?:tension|pression|courant|valeur|dimensions?|reference|parametres?)\b|"
                       r"\b(?:this|that|ce|cette|cet)\s+(?:model|modele|sensor|capteur|device|appareil|"
                       r"equipment|equipement|part|piece|fault|defaut|alarm|alarme|value|valeur)\b")


@dataclass(frozen=True)
class QueryIntent:
    kind: str
    identifiers: tuple[str, ...]
    equipment: tuple[str, ...]
    quantities: tuple[str, ...]
    followup: bool
    visual: bool

    @property
    def extended(self):
        return self.kind in {"procedure", "comparison", "troubleshooting", "possible_causes", "diagnosis"}


def understand(question):
    from maintidoc.assistant.request_router import _VISUAL_REQUEST

    folded = " ".join(lexical_tokens(question))
    numeric = list(_QUANTITY.finditer(question))
    quantities = tuple(m.group() for m in numeric)
    quantity_spans = [m.span() for m in numeric]
    codes = tuple(m.group() for m in _IDENTIFIER.finditer(question)
                  if not any(start <= m.start() and m.end() <= end for start, end in quantity_spans))
    status_phrases = tuple(
        m.group(1) for m in _STATUS_PHRASE.finditer(question)
        if _STATUS_CUE.search(m.group(1))
    )
    models = tuple(m[1] for m in _MODEL.finditer(question) if any(c.isdigit() for c in m[1]))
    bare_refs = tuple(m.group() for m in re.finditer(r"(?<![\w.,/:-])\d{3,}(?![\w.,/:-])", question)
                      if not any(start <= m.start() and m.end() <= end for start, end in quantity_spans))
    identifiers = tuple(dict.fromkeys((*status_phrases, *models, *codes, *_REFERENCE.findall(question), *bare_refs,
                                      *_ABBREVIATION.findall(question))))
    kind = next((name for name, pattern in (
        ("comparison", _COMPARISON), ("diagnosis", _DIAGNOSIS), ("possible_causes", _POSSIBLE),
        ("procedure", _PROCEDURE), ("troubleshooting", _TROUBLE), ("component", _PART),
        ("numeric", _NUMERIC),
    ) if pattern.search(folded)), "numeric" if quantities else "factual")
    return QueryIntent(kind, identifiers, models, quantities, bool(_ANAPHORA.search(folded)),
                       bool(_VISUAL_REQUEST.search(folded)))


def identifier_matches(text, identifiers):
    """Whole identifier tokens or token sequences. No partial part-number matches."""
    normalized = " " + " ".join(lexical_tokens(text)) + " "
    return {ref for ref in identifiers if " " + " ".join(lexical_tokens(ref)) + " " in normalized}


def conversation_equipment(question):
    """Extract model-like labels only. Bare values, codes and prose stay out."""
    intent = understand(question)
    labels = list(intent.equipment)
    if intent.kind not in {"troubleshooting", "possible_causes", "diagnosis", "component"}:
        labels.extend(ref for ref in intent.identifiers
                      if re.fullmatch(r"[A-Z]{2,}[A-Z0-9]*-\d{2,}[A-Z0-9]*", ref)
                      and not re.search(r"\b(?:code|error|fault|defaut|erreur|ref|reference)\s*[:#]?\s*"
                                        + re.escape(ref) + r"\b", question, re.I))
    return tuple(dict.fromkeys(labels))
