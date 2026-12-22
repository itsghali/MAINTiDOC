"""Generic deterministic semantic grounding and relationship verification (R7).

Verbatim quote presence alone does NOT prove a claim is semantically supported.
This module validates structural relationships between:
- requested equipment/component vs claimed component (FR and EN)
- technical identifiers / part numbers vs their local row/sentence description
- numeric values, units, and min/max range bounds
- explicit documented absence vs unsubstantiated silence
- negation / prohibition polarity
- pipe-delimited table row co-occurrence

All checks are generic across arbitrary technical manuals: no document names,
page numbers, equipment IDs, or part numbers are hardcoded.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import re
import unicodedata


def fold(text: str) -> str:
    """Case-fold and strip accents/typographic apostrophes without changing digits."""
    return (
        "".join(
            ch
            for ch in unicodedata.normalize("NFKD", (text or "").casefold())
            if not unicodedata.combining(ch)
        )
        .replace("\u2019", "'")
        .replace("\u2013", "-")
        .replace("\u2014", "-")
    )


def _tokens(text: str) -> tuple[str, ...]:
    return tuple(re.findall(r"[a-z0-9]+", fold(text)))


# Compact bilingual technical-concept equivalence groups used ONLY to avoid
# false rejections when answering in French from an English manual (or vice versa).
_CONCEPT_GROUPS: tuple[frozenset[str], ...] = (
    frozenset({"connector", "connecteur", "raccord"}),
    frozenset({"valve", "soupape", "vanne", "clapet"}),
    frozenset({"exhalation", "expiration", "expiratoire"}),
    frozenset({"inhalation", "inspiration", "inspiratoire"}),
    frozenset({"cartridge", "cartouche"}),
    frozenset({"filter", "filtre", "filtrant"}),
    frozenset({"holder", "holders", "support", "supports", "porte"}),
    frozenset({"cover", "capot", "couvercle"}),
    frozenset({"housing", "boitier", "corps", "carter"}),
    frozenset({"gasket", "joint", "oring", "ring", "torique"}),
    frozenset({"lens", "oculaire", "visiere", "lentille"}),
    frozenset({"strap", "sangle", "harnais", "bride"}),
    frozenset({"screw", "vis"}),
    frozenset({"nut", "ecrou"}),
    frozenset({"latch", "loquet", "verrou"}),
    frozenset({"grommet", "passe", "oeillet"}),
    frozenset({"bracket", "etrier", "equerre", "support"}),
    frozenset({"voltage", "tension", "alimentation", "power", "supply"}),
    frozenset({"range", "plage", "intervalle", "gamme"}),
    frozenset({"current", "courant"}),
    frozenset({"pressure", "pression"}),
    frozenset({"temperature", "temp"}),
    frozenset({"disk", "drive", "disque"}),
    frozenset({"array", "baie"}),
    frozenset({"path", "chemin"}),
    frozenset({"alarm", "alarme", "alert", "alerte"}),
    frozenset({"warning", "avertissement", "attention"}),
    frozenset({"error", "erreur", "fault", "defaut", "failure", "failed", "echoue", "echec"}),
    frozenset({"orange", "amber", "ambre"}),
    frozenset({"red", "rouge"}),
    frozenset({"green", "vert"}),
    frozenset({"light", "led", "indicator", "voyant"}),
    frozenset({"width", "wide", "largeur", "large"}),
    frozenset({"height", "high", "hauteur", "haut"}),
    frozenset({"length", "long", "longueur"}),
    frozenset({"weight", "mass", "poids", "masse"}),
    frozenset({"capacity", "capacite"}),
    frozenset({"backup", "sauvegarde"}),
    frozenset({"firmware", "micrologiciel"}),
    frozenset({"serial", "serie"}),
    frozenset({"access", "acces", "autorisation", "autorisations", "authorization"}),
    frozenset({"switch", "interrupteur", "commutateur"}),
    frozenset({"transmitter", "emetteur"}),
    frozenset({"receiver", "recepteur"}),
    frozenset({"alignment", "alignement"}),
    frozenset({"warranty", "garantie"}),
    frozenset({"unspecified", "specifie", "specifiee", "specified", "prescribed", "prescrit", "prescrite"}),
)

_TOKEN_TO_CONCEPT: dict[str, int] = {}
for _cid, _group in enumerate(_CONCEPT_GROUPS):
    for _tok in _group:
        _TOKEN_TO_CONCEPT[_tok] = _cid

_STOPWORDS = frozenset({
    "the", "and", "for", "with", "from", "that", "this", "what", "which", "where",
    "when", "does", "not", "are", "was", "were", "has", "have", "had", "into", "less",
    "part", "number", "reference", "ref", "item", "qty", "description", "piece", "pieces",
    "numero", "les", "des", "une", "pour", "dans", "par", "sur", "avec", "sans", "est",
    "sont", "pas", "plus", "aux", "qui", "que", "quoi", "quel", "quelle", "quels",
    "quelles", "comment", "estce", "modele", "model", "series", "serie", "manual",
    "manuel", "guide", "document", "page", "section", "full", "complete", "spare",
    "replacement", "optional", "rechange", "de", "du", "la", "le", "un", "et", "ou",
    "of", "to", "in", "on", "at", "by", "or", "is", "as", "an", "a", "it",
    "sa", "son", "ses", "leur", "leurs", "ce", "cet", "cette", "ces", "au",
})


def _concept_key(token: str) -> str:
    """Map a token to its bilingual concept ID or light singular stem."""
    if token in _TOKEN_TO_CONCEPT:
        return f"C{_TOKEN_TO_CONCEPT[token]}"
    # Handle hyphen-removed compound 'o-ring' -> 'oring' handled before split.
    if len(token) > 4 and token.endswith("s") and not token.endswith("ss"):
        stem = token[:-1]
        if stem in _TOKEN_TO_CONCEPT:
            return f"C{_TOKEN_TO_CONCEPT[stem]}"
        return stem
    return token


def _content_keys(text: str) -> set[str]:
    prepared = re.sub(r"\bo[\s-]+ring\b", "oring", fold(text))
    return {
        _concept_key(tok)
        for tok in re.findall(r"[a-z]+", prepared)
        if len(tok) >= 3 and tok not in _STOPWORDS
    }


def _keys_match(requested: set[str], available: set[str]) -> bool:
    """Check whether all requested concept keys appear (allowing prefix match on >=5-char stems)."""
    for req in requested:
        if req in available:
            continue
        if req.startswith("C") and req[1:].isdigit():
            return False
        if len(req) >= 5 and any(
            not av.startswith("C") and (av.startswith(req[:5]) or req.startswith(av[:5]))
            for av in available
            if len(av) >= 5
        ):
            continue
        return False
    return True


def _token_present(req: str, available: set[str]) -> bool:
    if req in available:
        return True
    if req.startswith("C") and req[1:].isdigit():
        return False
    return len(req) >= 5 and any(
        not av.startswith("C") and (av.startswith(req[:5]) or req.startswith(av[:5]))
        for av in available
        if len(av) >= 5
    )


# --- Component / part-number lookup detection (EN + FR, generic) ---

_EN_COMPONENT_LOOKUP = re.compile(
    r"^(?:what is|what's|give me|find|show me)\s+(?:the\s+)?(?:part number|part no\.?|p/n|reference|ref\.?)\s+"
    r"(?:of|for)\s+(?:the\s+)?(.+?)(?:\s+(?:for|of|on|in)\s+(?:the\s+)?(.+))?$"
)
_FR_COMPONENT_LOOKUP = re.compile(
    r"^(?:quelle est|quel est|donne(?:-moi)?|indique(?:-moi)?|trouve(?:-moi)?)\s+"
    r"(?:la |le |l')?(?:reference(?: constructeur| piece)?|numero de piece|part number|ref\.?)\s+"
    r"(?:de la |du |des |de l'|d'|de |pour la |pour le |pour l'|pour )(.+?)"
    r"(?:\s+(?:du|de la|des|sur le|sur la|dans le|dans la|pour le|pour la)\s+(.+))?$"
)
_LOOKUP_MODIFIERS = frozenset({"replacement", "spare", "optional", "rechange", "nouveau", "nouvelle"})
_LOOKUP_COMPLEX = frozenset({"and", "or", "versus", "vs", "compare", "comparer", "difference", "different", "et", "ou"})


def parse_component_lookup(question: str) -> tuple[tuple[str, ...], tuple[str, ...]] | None:
    """Parse an explicit single-component reference lookup in English or French."""
    cleaned = " ".join(re.findall(r"[a-z0-9'-]+", fold(question.rstrip("?.! "))))
    if not cleaned:
        return None
    match = _EN_COMPONENT_LOOKUP.fullmatch(cleaned) or _FR_COMPONENT_LOOKUP.fullmatch(cleaned)
    if not match:
        return None
    comp_raw = match.group(1) or ""
    scope_raw = match.group(2) or ""
    # Strip trailing equipment/model qualifiers inside comp_raw when no explicit preposition separated them
    # e.g. "5400 exhalation valve" -> component ("exhalation", "valve"), scope ("5400",)
    comp_tokens = [t for t in re.findall(r"[a-z0-9]+", comp_raw) if t not in _LOOKUP_MODIFIERS]
    scope_tokens = [t for t in re.findall(r"[a-z0-9]+", scope_raw)]
    if comp_tokens and re.fullmatch(r"\d+[a-z]*|[a-z]+-\d+[a-z0-9]*", comp_tokens[0]) and len(comp_tokens) >= 2:
        scope_tokens = [comp_tokens[0], *scope_tokens]
        comp_tokens = comp_tokens[1:]
    if not (1 <= len(comp_tokens) <= 7):
        return None
    if _LOOKUP_COMPLEX.intersection(comp_tokens + scope_tokens):
        return None
    # Require at least one alphabetic noun in the requested component.
    if not any(t.isalpha() and len(t) >= 3 for t in comp_tokens):
        return None
    return tuple(comp_tokens), tuple(scope_tokens)


# --- Reference code & local structural unit extraction ---

# Technical reference / part number token: 4-20 chars, contains at least one digit,
# not a bare year/page-like label or pure measurement handled separately.
_REF_TOKEN = re.compile(
    r"(?<![A-Za-z0-9.,/-])(?=[A-Za-z0-9_-]*\d)[A-Za-z]{0,4}[A-Za-z0-9][A-Za-z0-9_-]{2,18}(?![A-Za-z0-9_-])"
)
_BARE_CALLOUT = re.compile(r"^\d{1,3}$")
_MEASUREMENT_UNIT = r"(?:vdc|vac|mv|kv|v|ma|a|kw|w|kg|g|mm|cm|m|kpa|pa|bar|psi|ms|s|min|h|hz|%|\u00b0[cf])"
_UNIT_AFTER_NUM = re.compile(rf"^\s*{_MEASUREMENT_UNIT}\b", re.I)
_YEAR_OR_REVISION = re.compile(r"^(?:19|20)\d{2}$")
_DOC_CODE_PREFIX = re.compile(r"^(?:fig|tab|page|p|s|d)\d+$", re.I)


def extract_reference_codes(text: str) -> list[str]:
    """Extract plausible part/reference codes (not quantities with units or bare years)."""
    raw = text or ""
    codes: list[str] = []
    for m in _REF_TOKEN.finditer(raw):
        token = m.group(0)
        if len(token) < 4:
            continue
        if _UNIT_AFTER_NUM.match(raw[m.end():]):
            continue
        if _DOC_CODE_PREFIX.fullmatch(token):
            continue
        if _YEAR_OR_REVISION.fullmatch(token):
            continue
        # Exclude pure small numbers that look like quantities in prose without leading zeros
        if token.isdigit() and len(token) == 4 and int(token) < 1000:
            continue
        if re.fullmatch(r"\d+(?:[.,]\d+)?", token) and len(token) < 4:
            continue
        # Require either >=5 digits OR mixed alpha+digit (e.g. N750035, 80843A, AL-01, HX-816).
        has_alpha = any(c.isalpha() for c in token)
        if not has_alpha and len(token) < 5:
            continue
        if token not in codes:
            codes.append(token)
    return codes


def _is_bare_ref_line(line: str) -> bool:
    s = line.strip()
    return (
        bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_./-]{3,20}", s))
        and any(c.isdigit() for c in s)
        and (any(c.isalpha() for c in s) or len(s) >= 5)
    )


def _split_local_units(quote: str) -> list[str]:
    """Split a quote into structural local units (table rows, catalogue entries, or sentences).

    Never mixes separate catalogue records or neighboring paragraphs into one unit.
    """
    text = (quote or "").strip()
    if not text:
        return []
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    # 1. Pipe-delimited table rows: exclude header row from data bindings if identifiable.
    pipe_rows = [line for line in lines if "|" in line]
    if len(pipe_rows) >= 2:
        return pipe_rows
    if len(pipe_rows) == 1:
        return pipe_rows

    # 2. Multi-line parts-list / catalogue layout:
    #    pattern A: callout (1-3 digits) / ref / description
    #    pattern B: ref / description (without callout)
    units: list[str] = []
    i = 0
    found_catalogue = False
    while i < len(lines):
        if (
            i + 2 < len(lines)
            and _BARE_CALLOUT.fullmatch(lines[i])
            and _is_bare_ref_line(lines[i + 1])
            and any(c.isalpha() for c in lines[i + 2])
            and not _is_bare_ref_line(lines[i + 2])
        ):
            units.append(f"{lines[i]} {lines[i + 1]} {lines[i + 2]}")
            found_catalogue = True
            i += 3
            continue
        if (
            i + 1 < len(lines)
            and _is_bare_ref_line(lines[i])
            and any(c.isalpha() for c in lines[i + 1])
            and not _is_bare_ref_line(lines[i + 1])
        ):
            units.append(f"{lines[i]} {lines[i + 1]}")
            found_catalogue = True
            i += 2
            continue
        # Inline numbered catalogue row: "16 770016 Cartridge connector"
        if re.match(r"^(?:\d{1,3}\s+)?[A-Za-z0-9_-]{4,}\s+[A-Za-z]", lines[i]) and extract_reference_codes(lines[i]):
            units.append(lines[i])
            found_catalogue = True
            i += 1
            continue
        units.append(lines[i])
        i += 1
    if found_catalogue:
        return units

    # 3. Prose: split into sentences/paragraphs, keeping each paragraph/sentence separate.
    out: list[str] = []
    for para in re.split(r"\n{2,}", text):
        flat = " ".join(para.split())
        if not flat:
            continue
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\u00c0-\u00dd])", flat)
        out.extend(p.strip() for p in parts if p.strip())
    return out or [text]


# --- Numeric + unit + range extraction ---

_CANON_UNIT = {
    "vdc": "V DC",
    "vac": "V AC",
    "v": "V",
    "mv": "mV",
    "kv": "kV",
    "ma": "mA",
    "a": "A",
    "kw": "kW",
    "w": "W",
    "kg": "kg",
    "g": "g",
    "mm": "mm",
    "cm": "cm",
    "m": "m",
    "kpa": "kPa",
    "pa": "Pa",
    "bar": "bar",
    "psi": "psi",
    "ms": "ms",
    "s": "s",
    "min": "min",
    "h": "h",
    "hz": "Hz",
    "khz": "kHz",
    "mhz": "MHz",
    "%": "%",
    "°c": "°C",
    "°f": "°F",
}

_QTY_UNIT_RE = re.compile(
    r"(?<![A-Za-z0-9.,/-])"
    r"(?P<val>\d+(?:[.,]\d+)?)"
    r"\s*(?P<unit>vdc|vac|mv|kv|v\s*dc|v\s*ac|v|ma|a|kw|w|kg|g|mm|cm|m|kpa|pa|bar|psi|ms|s|min|h|khz|mhz|hz|%|°[cf])"
    r"(?![A-Za-z0-9])",
    re.I,
)
_RANGE_QTY_RE = re.compile(
    r"(?<![A-Za-z0-9.,/-])"
    r"(?P<low>\d+(?:[.,]\d+)?)"
    r"\s*(?:[àa]|et|to|and|[-–—])\s*"
    r"(?P<high>\d+(?:[.,]\d+)?)"
    r"\s*(?P<unit>vdc|vac|mv|kv|v\s*dc|v\s*ac|v|ma|a|kw|w|kg|g|mm|cm|m|kpa|pa|bar|psi|ms|s|min|h|khz|mhz|hz|%|°[cf])"
    r"(?![A-Za-z0-9])",
    re.I,
)


def _norm_num(value: str) -> str:
    s = value.replace(",", ".")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s


def _norm_unit(raw: str) -> str:
    compact = re.sub(r"\s+", "", raw.casefold())
    return _CANON_UNIT.get(compact, compact)


def extract_quantities(text: str) -> set[tuple[str, str]]:
    """Return {(normalized_number, canonical_unit)} pairs including both ends of ranges."""
    clean = (text or "").replace("\u2013", "-").replace("\u2014", "-")
    found: set[tuple[str, str]] = set()
    for m in _RANGE_QTY_RE.finditer(clean):
        unit = _norm_unit(m.group("unit"))
        found.add((_norm_num(m.group("low")), unit))
        found.add((_norm_num(m.group("high")), unit))
    for m in _QTY_UNIT_RE.finditer(clean):
        found.add((_norm_num(m.group("val")), _norm_unit(m.group("unit"))))
    return found


def extract_ranges(text: str) -> set[tuple[str, str, str]]:
    clean = (text or "").replace("\u2013", "-").replace("\u2014", "-")
    return {
        (_norm_num(m.group("low")), _norm_num(m.group("high")), _norm_unit(m.group("unit")))
        for m in _RANGE_QTY_RE.finditer(clean)
    }


def _unit_compatible(claimed_unit: str, source_unit: str) -> bool:
    if claimed_unit == source_unit:
        return True
    # Allow "18–32 V" when source writes "18 to 32 VDC" only if polarity isn't contradicted (DC vs AC).
    if claimed_unit == "V" and source_unit in {"V DC", "V AC"}:
        return True
    return False


# --- Absence & negation cues ---

_ABSENCE_STATEMENT_RE = re.compile(
    r"\b(?:ne specifie pas|n'est pas specifie\w*|non specifie\w*|pas specifie\w*|"
    r"ne precise pas|n'est pas precise\w*|non precise\w*|ne prescrit pas|"
    r"aucun(?:e)?\s+(?:\w+\s+){0,3}(?:prescrit\w*|impose\w*|specifie\w*|defini\w*|indique\w*)|"
    r"ne definit pas|n'est pas defini\w*|not specified|does not specify|unspecified|"
    r"not prescribed|no (?:specific|particular)\s+\w+\s+(?:is )?(?:specified|prescribed|required)|"
    r"absent(?:e)?\s+d(?:e|u|es)\s+(?:la\s+|ce\s+)?(?:source|manuel|document))\b"
)
_ABSENCE_QUOTE_RE = re.compile(
    r"\b(?:non specifie\w*|pas specifie\w*|n'est pas specifie\w*|ne specifie pas|"
    r"aucun(?:e)?\s+(?:\w+\s+){0,3}(?:prescrit\w*|impose\w*|specifie\w*|defini\w*|requis\w*|imposee)|"
    r"not specified|unspecified|not prescribed|does not specify|no specific|no particular|"
    r"non defini\w*|pas defini\w*|non indique\w*|non precise\w*|n'impose pas|ne prescrit pas|"
    r"sans valeur|not defined|not stated|n/a|tbd)\b"
)
_NEGATION_PROHIBITION_RE = re.compile(
    r"\b(?:do not|don't|must not|never|cannot|shall not|prohibited|forbidden|"
    r"ne pas|ne jamais|ne doit pas|interdit\w*|impossible|aucun(?:e)?|sans)\b"
)
_WARNING_PREREQ_RE = re.compile(
    r"\b(?:warning|caution|danger|avant|before|prerequisite|prerequis|must|doit|"
    r"only if|uniquement si|seulement si|maximum|minimum|max\.?|min\.?)\b"
)


@dataclass(frozen=True)
class SemanticIssue:
    claim_index: int
    category: str
    detail: str
    blocking: bool = True

    def to_dict(self) -> dict[str, object]:
        return {
            "claim_index": self.claim_index,
            "category": self.category,
            "detail": self.detail,
            "blocking": self.blocking,
        }


@dataclass
class SemanticReport:
    citation_existence: bool = True
    citation_accuracy: bool = True
    semantic_support: bool = True
    answer_relevance: bool = True
    issues: list[SemanticIssue] = field(default_factory=list)

    @property
    def blocking_issues(self) -> list[SemanticIssue]:
        return [i for i in self.issues if i.blocking]

    @property
    def ok(self) -> bool:
        return not self.blocking_issues

    @property
    def primary_category(self) -> str | None:
        blocking = self.blocking_issues
        if not blocking:
            return None
        priority = (
            "wrong_component",
            "table_row_mismatch",
            "reference_binding_mismatch",
            "numeric_unit_mismatch",
            "unsupported_absence",
            "heading_only_quote",
        )
        for cat in priority:
            if any(i.category == cat for i in blocking):
                return cat
        return blocking[0].category

    def to_dict(self) -> dict[str, object]:
        return {
            "citation_existence": self.citation_existence,
            "citation_accuracy": self.citation_accuracy,
            "semantic_support": self.semantic_support,
            "answer_relevance": self.answer_relevance,
            "ok": self.ok,
            "primary_category": self.primary_category,
            "issues": [i.to_dict() for i in self.issues],
        }


_HEADER_UNIT_RE = re.compile(
    r"\(\s*(?P<unit>vdc|vac|mv|kv|v|ma|a|kw|w|kg|g|mm|cm|m|kpa|pa|bar|psi|ms|s|min|h|khz|mhz|hz|%|°[cf])\s*\)",
    re.I,
)


def _same_page_header_units(source: dict, evidence: list[dict]) -> set[str]:
    """Collect explicit units from same-document, same-page table headers (e.g. 'Valeur (mm)')."""
    sha = source.get("source_sha256")
    doc = source.get("document_id")
    page = source.get("page")
    units: set[str] = set()
    for item in evidence:
        if item.get("kind") != "text":
            continue
        if item.get("page") != page:
            continue
        if sha and item.get("source_sha256") != sha:
            continue
        if not sha and item.get("document_id") != doc:
            continue
        for m in _HEADER_UNIT_RE.finditer(item.get("text", "")):
            units.add(_norm_unit(m.group("unit")))
    return units


def _is_bare_number_in_quote(val: str, quote: str) -> bool:
    escaped = re.escape(val).replace(r"\.", r"[.,]")
    return re.search(rf"(?<![A-Za-z0-9.,/-]){escaped}(?![A-Za-z0-9.,/-])", quote) is not None


def _is_heading_only_quote(statement: str, quote: str) -> bool:
    """Detect a short heading-only quote (e.g. 'Regles prealables') cited for concrete claims."""
    q = " ".join((quote or "").split()).strip()
    if not q or len(q) > 40 or "|" in q or any(c.isdigit() for c in q):
        return False
    if re.search(r"[.!?]", q):
        return False
    stmt_keys = _content_keys(statement)
    quote_keys = _content_keys(q)
    # If the statement adds >= 3 distinct substantive concepts absent from the heading quote,
    # a bare title cannot substantiate them.
    return len(stmt_keys) >= 4 and len(stmt_keys - quote_keys) >= 3


def detect_incomplete_numbered_steps(question: str, answer: dict, evidence: list[dict]) -> tuple[int, int] | None:
    """Detect when a procedure/check question covers < 50% of numbered steps in evidence."""
    if answer.get("decision") != "answer":
        return None
    q_fold = fold(question)
    if not re.search(
        r"\b(?:checks?|steps?|etapes?|procedures?|verifications?|controles?|list\w*|tous|toutes|all|how to|comment)\b",
        q_fold,
    ):
        return None
    # Collect distinct numbered step markers (1..12) from evidence text, including
    # dangling step numbers at the end of a segment whose body continues in the next chunk.
    step_nums: set[int] = set()
    for item in evidence:
        if item.get("kind") != "text":
            continue
        text = item.get("text", "")
        for m in re.finditer(r"(?:^|[\n\s])([1-9]|1[0-2])\.\s+(?:[A-Z\u00c0-\u00dd]|$)", text):
            step_nums.add(int(m.group(1)))
        for m in re.finditer(r"(?:^|[\n\s])([1-9]|1[0-2])\.\s*$", text):
            step_nums.add(int(m.group(1)))
    if len(step_nums) < 3 or step_nums != set(range(1, max(step_nums) + 1)):
        return None
    covered: set[int] = set()
    claims_text = " ".join(c.get("statement", "") + " " + c.get("quote", "") for c in answer.get("claims", []))
    for n in step_nums:
        if re.search(rf"(?:^|[\n\s]){n}\.\s+", claims_text):
            covered.add(n)
    found_count = max(len(covered), len(answer.get("claims", [])))
    if found_count < max(2, (len(step_nums) + 1) // 2):
        return found_count, len(step_nums)
    return None


_STEP_MARKER = re.compile(r"(?:(?<=\s)|^)([1-9]|1[0-2])\.\s+(?=[A-Z\u00c0-\u00dd])")


def numbered_steps(text: str) -> dict[int, str] | None:
    """Exact source segments of one numbered list (1..N), or None when ambiguous."""
    markers = list(_STEP_MARKER.finditer(text or ""))
    steps: dict[int, str] = {}
    for position, marker in enumerate(markers):
        number = int(marker.group(1))
        end = markers[position + 1].start() if position + 1 < len(markers) else len(text)
        segment = text[marker.start():end].strip()
        if number in steps:
            return None  # two lists in one source: do not guess which one is meant
        steps[number] = segment
    if len(steps) < 3 or set(steps) != set(range(1, max(steps) + 1)):
        return None
    return steps


def extractive_step_claims(question: str, answer: dict, evidence: list[dict], *,
                           max_claims: int = 12, max_quote: int = 600,
                           max_statement: int = 280) -> list[dict]:
    """R10: missing numbered steps as purely extractive, mechanically checkable claims.

    Used only after the bounded model regeneration failed to complete a procedure.
    Every quote is a byte-exact substring of one cited source that already backs an
    accepted claim; nothing is paraphrased, translated or inferred.
    """
    if detect_incomplete_numbered_steps(question, answer, evidence) is None:
        return []
    claims = answer.get("claims", [])
    cited = {claim.get("source_id") for claim in claims}
    for item in evidence:
        if item.get("kind") != "text" or item.get("evidence_id") not in cited:
            continue
        steps = numbered_steps(item.get("text", ""))
        if steps is None:
            continue
        quotes = " ".join(fold(claim.get("quote", "")) for claim in claims)
        french = bool(re.search(r"[\u00e0-\u00ff]|\b(?:quelles?|comment|etapes?|procedure)\b", fold(question)))
        additions = []
        for number in sorted(steps):
            segment = steps[number]
            if fold(segment[:40]) in quotes:
                continue
            quote = segment[:max_quote]
            if len(quote) < len(segment):
                quote = quote.rsplit(" ", 1)[0]
            if len(quote) < 12:
                continue
            label = f"Étape {number} : " if french else f"Step {number}: "
            body = re.sub(r"^\d{1,2}\.\s+", "", quote)
            statement = (label + body)[:max_statement]
            additions.append(dict(statement=statement, source_id=item["evidence_id"], quote=quote))
        room = max(0, max_claims - len(claims))
        return additions[:room]
    return _run_step_claims(question, claims, evidence, max_claims=max_claims,
                            max_quote=max_quote, max_statement=max_statement)


def _numbered_step_spans(text: str) -> dict[int, tuple[int, int]] | None:
    """Character spans of one numbered list (1..N) in ``text``; None when ambiguous."""
    markers = list(_STEP_MARKER.finditer(text or ""))
    spans: dict[int, tuple[int, int]] = {}
    for position, marker in enumerate(markers):
        number = int(marker.group(1))
        end = markers[position + 1].start() if position + 1 < len(markers) else len(text)
        if number in spans:
            return None
        spans[number] = (marker.start(), end)
    if len(spans) < 3 or set(spans) != set(range(1, max(spans) + 1)):
        return None
    return spans


_MIN_QUOTE = 12  # grounding.Answer / DocumentaryAnswer quote min_length


def _run_step_claims(question: str, claims: list[dict], evidence: list[dict], *,
                     max_claims: int, max_quote: int, max_statement: int) -> list[dict]:
    """P02 (CHG-0412): a numbered list split across consecutive chunks of one page.

    Consecutive text items with the same source document and page form a run; the
    run must contain a source cited by an accepted claim and hold exactly one
    contiguous list. Each step is cited per chunk fragment, so every quote remains a
    byte-exact substring of the one source it names. Bare step numbers are skipped.
    """
    cited = {claim.get("source_id") for claim in claims}
    runs: list[list[dict]] = []
    current: list[dict] = []
    for item in evidence:
        same = (current and item.get("kind") == "text"
                and (item.get("source_sha256"), item.get("page"))
                == (current[-1].get("source_sha256"), current[-1].get("page")))
        if same:
            current.append(item)
            continue
        if current:
            runs.append(current)
        current = [item] if item.get("kind") == "text" else []
    if current:
        runs.append(current)
    french = bool(re.search(r"[\u00e0-\u00ff]|\b(?:quelles?|comment|etapes?|procedure)\b", fold(question)))
    quoted = [(claim.get("source_id"), fold(claim.get("quote", ""))) for claim in claims]
    for run in runs:
        if len(run) < 2 or not any(item.get("evidence_id") in cited for item in run):
            continue
        parts, spans, cursor = [], [], 0
        for item in run:
            text = item.get("text", "")
            spans.append((cursor, cursor + len(text), item))
            parts.append(text)
            cursor += len(text) + 1
        joined = " ".join(parts)
        steps = _numbered_step_spans(joined)
        if steps is None:
            continue
        additions = []
        for number in sorted(steps):
            start, end = steps[number]
            fragments = []
            for low, high, item in spans:
                a, b = max(start, low), min(end, high)
                if a >= b:
                    continue
                fragment = joined[a:b].strip()
                if not re.sub(r"^\d{1,2}\.\s*", "", fragment):
                    continue
                quote = fragment[:max_quote]
                if len(quote) < _MIN_QUOTE:
                    # Wire schema minimum: extend forward inside the SAME source item to the
                    # next word boundary (still byte-exact); the statement keeps only the
                    # fragment's own words. Too short even then: the fragment is skipped.
                    text = item.get("text", "")
                    start = text.find(fragment)
                    match = re.match(r"(?s).{%d,}?(?=\s|$)" % _MIN_QUOTE, text[start:]) if start >= 0 else None
                    if match is None:
                        continue
                    quote = match.group()
                fragments.append((item, fragment, quote))
            if not fragments:
                continue
            first_item, first_text, _ = fragments[0]
            if any(sid == first_item["evidence_id"] and fold(first_text[:40]) in quote
                   for sid, quote in quoted):
                continue
            for position, (item, fragment, quote) in enumerate(fragments):
                label = (f"Étape {number}" if french else f"Step {number}") + (
                    (" (suite)" if french else " (continued)") if position else "")
                body = re.sub(r"^\d{1,2}\.\s+", "", fragment)
                additions.append(dict(statement=f"{label} : {body}"[:max_statement] if french
                                      else f"{label}: {body}"[:max_statement],
                                      source_id=item["evidence_id"], quote=quote))
        room = max(0, max_claims - len(claims))
        return additions[:room]
    return []


# P02 (CHG-0411): words too generic to identify what a documented absence is about.
_ABSENCE_GENERIC_KEYS = frozenset({
    "niveau", "level", "valeur", "value", "type", "detail", "details", "information",
    "informations", "donnee", "donnees", "data", "precis", "precise", "exact", "exacte",
    "quel", "quelle", "est", "faut", "doit", "utiliser", "use",
})
_ABSENCE_SCOPE_TOKENS = 2  # focus word must sit within two words of the absence marker


def documented_absence_claims(question: str, answer: dict, evidence: list[dict], *,
                              max_claims: int = 2, max_statement: int = 280,
                              max_quote: int = 600) -> list[dict]:
    """P02: extractive claims for an EXPLICIT documented absence the generator skipped.

    Applies only to a no-claim abstention/clarification over text evidence. A local
    unit qualifies when it contains an explicit absence marker (``_ABSENCE_QUOTE_RE``)
    and a non-generic question word within two words of that marker. Every
    alphanumeric identifier of the question must occur in the cited item. All
    qualifying units must come from one source document; otherwise nothing is
    returned (ambiguity is not resolved here). Quotes are byte-exact substrings.
    Silence (no explicit marker) never qualifies. The caller still routes the
    result through the independent critic.
    """
    from maintidoc.assistant.query_intent import identifier_matches, understand

    if answer.get("decision") not in ("abstain", "clarify") or answer.get("claims"):
        return []
    text_items = [e for e in evidence if e.get("kind") == "text" and isinstance(e.get("text"), str)]
    if not text_items or len(text_items) != len(evidence):
        return []
    intent = understand(question)
    codes = [ref for ref in intent.identifiers
             if re.search(r"\d", ref) and re.search(r"[A-Za-z]", ref)]
    identity = set()
    for ref in (*intent.identifiers, *intent.equipment):
        identity |= _content_keys(ref)
    focus = {key for key in _content_keys(question)
             if key not in _ABSENCE_GENERIC_KEYS and key not in identity}
    if not focus:
        return []
    found: list[dict] = []
    for item in text_items:
        text = item["text"]
        if codes and identifier_matches(text, codes) != set(codes):
            continue
        for unit in _split_local_units(text) or [text]:
            if unit not in text:
                continue
            folded = fold(unit)
            tokens = [(m.start(), m.end(), m.group()) for m in re.finditer(r"[a-z0-9']+", folded)]
            near = False
            for marker in _ABSENCE_QUOTE_RE.finditer(folded):
                inside = [i for i, (s, e, _) in enumerate(tokens) if s < marker.end() and e > marker.start()]
                if not inside:
                    continue
                low, high = inside[0] - _ABSENCE_SCOPE_TOKENS, inside[-1] + _ABSENCE_SCOPE_TOKENS
                window = [tok for i, (_, _, tok) in enumerate(tokens) if low <= i <= high and i not in inside]
                if any(_concept_key(tok) in focus for tok in window):
                    near = True
                    break
            if not near:
                continue
            quote = unit[:max_quote]
            found.append(dict(source_sha256=item.get("source_sha256"), claim=dict(
                statement=("Non spécifié dans la documentation : " + quote)[:max_statement],
                source_id=item["evidence_id"], quote=quote)))
    if not found or len({f["source_sha256"] for f in found}) != 1:
        return []
    return [f["claim"] for f in found[:max_claims]]


def apply_documented_absence_rescue(question: str, value: dict, evidence: list[dict], **limits) -> tuple[dict, dict]:
    """Return ``(value, meta)``; ``value`` is a new answer only when claims were found."""
    claims = documented_absence_claims(question, value, evidence, **limits)
    if not claims:
        return value, dict(applied=False)
    rescued = dict(value, decision="answer", claims=claims, clarification="")
    return rescued, dict(applied=True, claims=len(claims), source_ids=[c["source_id"] for c in claims])


def _check_single_claim_bindings(
    idx: int,
    statement: str,
    quote: str,
    source_text: str,
    report: SemanticReport,
    *,
    header_units: set[str] | None = None,
) -> None:
    stmt_fold = fold(statement)
    quote_fold = fold(quote)
    units = _split_local_units(quote)
    header_units = header_units or set()

    # 0. Heading-only quote cannot substantiate a multi-fact concrete claim.
    if _is_heading_only_quote(statement, quote):
        report.citation_accuracy = False
        report.semantic_support = False
        report.issues.append(SemanticIssue(
            idx, "heading_only_quote",
            "Quote is only a short section heading and does not substantiate the concrete facts in the statement.",
        ))

    # 1. Explicit documented absence assertion vs unsubstantiated silence.
    if _ABSENCE_STATEMENT_RE.search(stmt_fold) and not _ABSENCE_QUOTE_RE.search(quote_fold):
        report.semantic_support = False
        report.issues.append(SemanticIssue(
            idx, "unsupported_absence",
            "Statement asserts an unspecified/absent attribute without an explicit absence statement in the quote.",
        ))

    # 2. Numeric value, unit and min/max range verification.
    claimed_ranges = extract_ranges(statement)
    quote_ranges = extract_ranges(quote)
    quote_qtys = extract_quantities(quote)
    for low, high, unit in claimed_ranges:
        # Reject swapped min/max bounds explicitly.
        if any(ql == high and qh == low and ql != qh and _unit_compatible(unit, qu) for ql, qh, qu in quote_ranges):
            report.semantic_support = False
            report.issues.append(SemanticIssue(
                idx, "numeric_unit_mismatch",
                f"Range {low}-{high} {unit} reverses the min/max bounds from the quote.",
            ))
            continue
        if any(ql == low and qh == high and _unit_compatible(unit, qu) for ql, qh, qu in quote_ranges):
            continue
        # Allow citing both ends if quote mentions the two exact values separately (e.g. "min 18 V, max 32 V")
        # and bounds are ordered.
        try:
            ordered = float(low) <= float(high)
        except ValueError:
            ordered = True
        has_low = any(qv == low and _unit_compatible(unit, qu) for qv, qu in quote_qtys)
        has_high = any(qv == high and _unit_compatible(unit, qu) for qv, qu in quote_qtys)
        if not (ordered and has_low and has_high):
            report.semantic_support = False
            report.issues.append(SemanticIssue(
                idx, "numeric_unit_mismatch",
                f"Range {low}-{high} {unit} is not matched with the same bounds and unit in the quote.",
            ))
    claimed_qtys = extract_quantities(statement)
    for val, unit in claimed_qtys:
        if any(qv == val and _unit_compatible(unit, qu) for qv, qu in quote_qtys):
            continue
        # Allow a bare number in a table/catalogue cell when a same-document, same-page
        # table header explicitly declares the matching unit (e.g. "Valeur (mm)").
        if (
            any(_unit_compatible(unit, hu) for hu in header_units)
            and _is_bare_number_in_quote(val, quote)
        ):
            continue
        # Reject DC/AC or V/mV or A/mA mismatch explicitly.
        report.semantic_support = False
        report.issues.append(SemanticIssue(
            idx, "numeric_unit_mismatch",
            f"Quantity {val} {unit} is not matched with the same value and unit in the quote.",
        ))

    # 3. Table row co-occurrence for pipe-delimited tables.
    pipe_rows = [u for u in units if "|" in u]
    if len(pipe_rows) >= 2:
        data_rows = pipe_rows[1:]  # skip header row when multiple rows present
        stmt_codes = extract_reference_codes(statement)
        if stmt_codes:
            # Verify each asserted reference code appears in a row with at least one matching concept/value.
            stmt_keys = _content_keys(statement)
            for code in stmt_codes:
                code_norm = fold(code)
                code_rows = [r for r in data_rows if code_norm in fold(r)]
                if not code_rows:
                    continue
                if stmt_keys and not any(
                    _content_keys(r) & stmt_keys for r in code_rows
                ):
                    report.citation_accuracy = False
                    report.issues.append(SemanticIssue(
                        idx, "table_row_mismatch",
                        f"Reference {code} appears in a table row that does not match the asserted description.",
                    ))
            # If claim combines 2+ distinct reference codes from different rows in a single statement,
            # ensure they are not cross-bound across unrelated rows.
            if len(stmt_codes) >= 2:
                rows_with_any = [r for r in data_rows if any(fold(c) in fold(r) for c in stmt_codes)]
                if len(rows_with_any) >= 2 and not any(
                    all(fold(c) in fold(r) for c in stmt_codes) for r in data_rows
                ):
                    # Multiple codes in one claim: only allow if statement looks like a list/alternative/comparison,
                    # not an attribution ("X is Y").
                    if re.search(r"\b(?:is|est|means|signifie|represente|represents)\b", stmt_fold) and not re.search(
                        r"\b(?:and|or|et|ou|,)\b", stmt_fold
                    ):
                        report.citation_accuracy = False
                        report.issues.append(SemanticIssue(
                            idx, "table_row_mismatch",
                            "Multiple table references from separate rows appear in one attribution claim.",
                        ))

    # 4. Generic technical identifier / part-number binding within local structural unit.
    #    Catches Honeywell-style regression: connector ref 770016 vs nearby O-ring ref 805003.
    if len(units) >= 2:
        stmt_codes = extract_reference_codes(statement)
        stmt_keys = _content_keys(statement)
        # Filter out codes that only appear in the statement as part of a range/year/doc alias.
        for code in stmt_codes:
            code_l = fold(code)
            matching_units = [u for u in units if re.search(rf"(?<![a-z0-9]){re.escape(code_l)}(?![a-z0-9])", fold(u))]
            if not matching_units:
                # Code missing from quote entirely (may be fabricated or from another paragraph).
                if re.search(rf"(?<![a-z0-9]){re.escape(code_l)}(?![a-z0-9])", fold(source_text)):
                    report.citation_accuracy = False
                    report.issues.append(SemanticIssue(
                        idx, "reference_binding_mismatch",
                        f"Reference {code} is in the source text outside the cited quote.",
                    ))
                continue
            # Only enforce local-unit binding when the claim asserts component/attribute terms.
            if not stmt_keys:
                continue
            unit_keys = set().union(*(_content_keys(u) for u in matching_units))
            other_units = [u for u in units if u not in matching_units]
            other_keys = set().union(*(_content_keys(u) for u in other_units)) if other_units else set()
            # If the unit holding `code` shares NO concept key with the statement's component words,
            # while ANOTHER unit inside the same quote DOES match the statement's component words,
            # the model assigned a neighboring unit's reference to this component!
            if unit_keys and not (stmt_keys & unit_keys) and (stmt_keys & other_keys):
                report.semantic_support = False
                report.issues.append(SemanticIssue(
                    idx, "reference_binding_mismatch",
                    f"Reference {code} belongs to a different row/paragraph than the described component in the quote.",
                ))

    # 5. Advisory warning/condition preservation signal (non-blocking).
    if _WARNING_PREREQ_RE.search(quote_fold) and not _WARNING_PREREQ_RE.search(stmt_fold):
        report.issues.append(SemanticIssue(
            idx, "missing_condition_note",
            "Quote contains a condition, warning, prerequisite, or bound not echoed in the statement.",
            blocking=False,
        ))

    # 6. Advisory negation polarity check (non-blocking unless clear prohibition dropped).
    if _NEGATION_PROHIBITION_RE.search(quote_fold) and not _NEGATION_PROHIBITION_RE.search(stmt_fold):
        report.issues.append(SemanticIssue(
            idx, "negation_note",
            "Quote contains a negation/prohibition cue; reviewer must verify polarity is preserved.",
            blocking=False,
        ))


def check_answer_semantics(question: str, answer: dict, evidence: list[dict], *, has_photo: bool = False) -> SemanticReport:
    """Run generic deterministic relationship checks on an answer candidate.

    Never replaces the independent LLM critic or ACL/source checks.
    Returns structured findings split by citation existence, citation accuracy,
    semantic support, and answer relevance.
    """
    report = SemanticReport()
    claims = answer.get("claims") or []
    if not claims or answer.get("decision") != "answer":
        return report

    sources = {item["evidence_id"]: item for item in evidence}
    lookup = None if has_photo else parse_component_lookup(question)
    req_comp_keys = _content_keys(" ".join(lookup[0])) if lookup else set()

    # Track component-lookup relevance across all claims.
    any_quote_matches_requested = False

    for idx, claim in enumerate(claims):
        sid = claim.get("source_id", "")
        source = sources.get(sid)
        statement = claim.get("statement", "")
        quote = claim.get("quote", "")
        if source is None:
            report.citation_existence = False
            report.issues.append(SemanticIssue(idx, "missing_source", f"Unknown source_id {sid}."))
            continue
        if source.get("kind") == "visual":
            continue
        source_text = source.get("text", "")
        if " ".join(quote.split()) not in " ".join(source_text.split()):
            report.citation_existence = False
            report.issues.append(SemanticIssue(idx, "quote_not_in_source", "Quote not found verbatim in source text."))
            continue

        _check_single_claim_bindings(
            idx, statement, quote, source_text, report,
            header_units=_same_page_header_units(source, evidence),
        )

        if req_comp_keys:
            stmt_keys = _content_keys(statement)
            units = _split_local_units(quote)
            # Check if ANY local unit in the quote matches ALL requested component keys
            # AND if the claim assigns a specific code, that SAME unit holds the code!
            stmt_codes = extract_reference_codes(statement)
            if stmt_codes and len(units) >= 1:
                for code in stmt_codes:
                    code_l = fold(code)
                    code_units = [u for u in units if re.search(rf"(?<![a-z0-9]){re.escape(code_l)}(?![a-z0-9])", fold(u))]
                    if code_units:
                        unit_keys = set().union(*(_content_keys(u) for u in code_units))
                        if _keys_match(req_comp_keys, unit_keys):
                            any_quote_matches_requested = True
                        else:
                            report.answer_relevance = False
                            report.semantic_support = False
                            report.issues.append(SemanticIssue(
                                idx, "wrong_component",
                                f"Reference {code} is associated with a different component than requested in the question.",
                            ))
            else:
                if any(_keys_match(req_comp_keys, _content_keys(u)) for u in units):
                    any_quote_matches_requested = True
            # Also reject if statement itself names a sibling component missing a required head noun
            # (e.g. "Exhalation housing cover" for "exhalation valve", or "cartridge and filter holders"
            # for "cartridge connector").
            if stmt_keys and not _keys_match(req_comp_keys, stmt_keys):
                # Allow concise statements that omit words only if the code unit already matched.
                has_exact_code_unit = any(
                    _keys_match(req_comp_keys, _content_keys(u))
                    for code in stmt_codes
                    for u in units
                    if re.search(rf"(?<![a-z0-9]){re.escape(fold(code))}(?![a-z0-9])", fold(u))
                )
                if not has_exact_code_unit:
                    report.answer_relevance = False
                    if not any(i.claim_index == idx and i.category == "wrong_component" for i in report.issues):
                        report.issues.append(SemanticIssue(
                            idx, "wrong_component",
                            "Claim describes a different component than the one requested in the question.",
                        ))

    if req_comp_keys and not any_quote_matches_requested and not any(
        i.category == "wrong_component" for i in report.issues
    ):
        report.answer_relevance = False
        report.issues.append(SemanticIssue(
            0, "wrong_component",
            "No cited passage binds the requested component to a matching reference.",
        ))

    # Procedure / numbered-list completeness check across the evidence packet.
    incomplete = detect_incomplete_numbered_steps(question, answer, evidence)
    if incomplete is not None:
        covered_n, total_n = incomplete
        report.issues.append(SemanticIssue(
            0, "incomplete_list",
            f"Answer covers only {covered_n}/{total_n} numbered steps present in the authorized evidence.",
            blocking=False,
        ))

    return report


def separated_dimensions(
    *,
    answer: dict,
    critique: dict | None,
    semantic: SemanticReport,
) -> dict[str, object]:
    """Expose separated verification dimensions without collapsing them into one boolean."""
    critique = critique or {}
    supported = critique.get("supported")
    coverage = critique.get("answer_coverage")
    return {
        "citation_existence": semantic.citation_existence,
        "citation_accuracy": semantic.citation_accuracy,
        "semantic_support": semantic.semantic_support and (
            all(supported) if isinstance(supported, list) and supported else True
        ),
        "answer_relevance": semantic.answer_relevance and coverage != "unrelated",
        "answer_completeness": coverage if coverage is not None else (
            "complete" if answer.get("decision") == "answer" else "unknown"
        ),
        "contradiction": bool(critique.get("contradiction", False)),
        "safety": not bool(critique.get("outside_documentary_role", False)),
    }


def recovery_hint_for(category: str | None) -> str:
    """Return a concise, generic corrective instruction for one failed assertion category."""
    hints = {
        "wrong_component": (
            "La réponse précédente citait un AUTRE composant ou accessoire voisin. "
            "Réponds uniquement pour le composant EXACTEMENT demandé dans la question. "
            "Si aucune source ne donne ce composant exact, utilise decision=abstain avec "
            "« Les sources retrouvées ne documentent pas cette information. » et claims=[]."
        ),
        "reference_binding_mismatch": (
            "La réponse précédente attribuait une référence technique issue d'une ligne ou "
            "d'un paragraphe voisin à un autre composant. Vérifie que la référence et la "
            "désignation figurent dans la MÊME ligne ou le MÊME enregistrement de la citation."
        ),
        "numeric_unit_mismatch": (
            "La réponse précédente contenait une valeur numérique, une borne min/max ou une unité "
            "absente ou différente de la citation. Recopie exactement les bornes et l'unité "
            "présentes dans la citation."
        ),
        "unsupported_absence": (
            "La réponse précédente affirmait qu'un paramètre n'est pas spécifié sans mention "
            "explicite d'absence dans la citation. Si les sources gardent simplement le silence, "
            "utilise decision=abstain avec « Les sources retrouvées ne documentent pas cette information. » "
            "et claims=[]."
        ),
        "table_row_mismatch": (
            "La réponse précédente mélangeait des colonnes ou valeurs provenant de lignes de tableau "
            "différentes. Associe strictement chaque valeur, code et signification à sa propre ligne."
        ),
        "incomplete_list": (
            "La réponse précédente omettait des étapes ou éléments documentés pourtant présents dans les sources. "
            "Lis TOUS les passages S1..Sn dans l'ordre et fournis un claim distinct pour CHAQUE étape numérotée "
            "ou ligne pertinente (y compris lorsqu'un numéro d'étape termine un passage et que son texte continue "
            "au début du passage suivant)."
        ),
        "unsupported_claim": (
            "La réponse précédente contenait au moins une assertion insuffisamment étayée ou hors sujet. "
            "Conserve uniquement les faits directement prouvés par leur citation exacte et continue."
        ),
    }
    return hints.get(category or "", hints["unsupported_claim"])
