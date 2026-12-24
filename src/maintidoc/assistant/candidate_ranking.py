"""Ranking helpers for records already returned by authorized retrieval."""

from collections import defaultdict
from math import isfinite
import re
import unicodedata


def weighted_rrf(channels, weights, *, constant=60):
    """Fuse ordered candidate IDs, counting each ID at most once per channel."""
    if constant <= 0 or set(channels) != set(weights):
        raise ValueError("Invalid fusion configuration")
    scores = defaultdict(float)
    for name, ranking in channels.items():
        weight = weights[name]
        if not isfinite(weight) or weight <= 0:
            raise ValueError("Invalid fusion weight")
        for rank, cid in enumerate(dict.fromkeys(ranking), 1):
            scores[cid] += weight / (constant + rank)
    return sorted(scores, key=lambda cid: (-scores[cid], cid))


def discovery_pool(ranking, *additional):
    return list(dict.fromkeys(cid for ids in (ranking, *additional) for cid in ids))


def _page_evidence_representative(ids, by_id, question):
    """Prefer a structured passage that covers more question attributes.

    Model codes locate the entity, not the fact. Preserve ties with useful
    prose. A table covering several matching rows wins over just one row;
    when coverage ties between challengers, use the tighter passage.
    """
    from maintidoc.assistant.generic_ranking import terms

    lead = ids[0]
    if len(ids) < 2:
        return lead
    query_terms = terms(question)
    attributes = set(query_terms)
    identifiers = re.findall(r"\b(?=[\w./:-]*\d)(?=[\w./:-]*[-./:])\w+(?:[-./:]\w+)+", question)
    for identifier in identifiers:
        attributes -= terms(identifier)
    if not attributes:
        return lead
    lead_text = by_id[lead].payload["text"]
    lead_hits = terms(lead_text) & attributes
    if re.match(r"\s*(?:fig(?:ure)?|table(?:au)?|diagram|sch.ma|illustration)(?:[ .:#-]|\d)", lead_text, re.I):
        lead_hits = set()
    best, best_key = lead, (len(lead_hits), 0, 0)
    for cid in ids[1:]:
        payload = by_id[cid].payload
        text = payload["text"]
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if "?" in text or len(lines) < 2 or not (
            payload.get("element_type") == "table"
            or payload.get("chunk_kind") == "catalogue_record"
            or (len(lines) <= 8 and len(lines[0]) <= 96)
        ):
            continue
        vocabulary = terms(text)
        hits = attributes & vocabulary
        if not lead_hits < hits or not (vocabulary - query_terms):
            continue
        matched = {line for line in lines if terms(line) & hits}
        key = (len(hits), len(matched), -len(text))
        if key > best_key:
            best, best_key = cid, key
    return best


def page_first_order(ids, by_id, *, question=None):
    """R2: keep the first chunk of each page in place; move later chunks of the
    same page behind every first chunk. Reorders one manual's list only: no
    candidate is dropped, so same-page chunks stay available for context fill.
    A record without a page is its own group.
    """
    ordered = list(dict.fromkeys(ids))
    groups = {}
    for cid in ordered:
        payload = by_id[cid].payload
        page = payload.get('page')
        key = (cid,) if page is None else (payload.get('index_id'), payload.get('document_id'),
                                           payload.get('version'), payload.get('generation_id'), page)
        groups.setdefault(key, []).append(cid)
    firsts = [_page_evidence_representative(group, by_id, question) if question else group[0]
              for group in groups.values()]
    representatives = set(firsts)
    return firsts + [cid for cid in ordered if cid not in representatives]


def scoped_attribute_rows(question, ids, by_id, owners):
    """Find up to three verified rows about a uniquely named model's attributes.

    Only for the recovery experiment. A compound model identifier must occur
    in a single authorized profile. Identity terms alone cannot select a row.
    """
    from maintidoc.assistant.generic_ranking import terms

    def parts(text):
        return lexical_tokens(re.sub(r"[-_.:/]+", " ", text))

    query = parts(question)
    if set(query).intersection(_COMPLEX_SCOPE):
        return []
    # Prefer a complete compound identifier to a partial model-number match.
    codes = re.findall(r"\b[a-zA-Z]{2,}(?:[-_][a-zA-Z]+)*[-_ ]\d{2,}[a-zA-Z]*\b", question)
    if len(codes) != 1:
        return []
    code = parts(codes[0])
    attributes = terms(question) - terms(codes[0])
    if not attributes:
        return []
    profiles = {owner["job"]["index_id"]: owner.get("profile", {}) for owner in owners.values()}
    matched = []
    for iid, profile in profiles.items():
        fields = [profile.get("title", ""), profile.get("description", "")]
        fields.extend(item.get("text", "") for item in profile.get("excerpts", ()))
        if any(" " + " ".join(code) + " " in " " + " ".join(parts(field)) + " "
               for field in fields if isinstance(field, str)):
            matched.append(iid)
    if len(matched) != 1:
        return []
    rows = []
    seen = set()
    for cid in ids:
        if owners[cid]["job"]["index_id"] != matched[0]:
            continue
        payload = by_id[cid].payload
        text = payload["text"].strip()
        if "?" in text or not text or len(text) > 1200:
            continue
        words = terms(text)
        overlap = attributes & words
        if not overlap or not (words - terms(question)):
            continue
        cells = [cell for cell in re.split(r"[\n|]", text) if cell.strip()]
        if payload.get("element_type") != "table" and len(cells) < 2:
            continue
        normalized = " ".join(text.split()).casefold()
        if normalized not in seen:
            rows.append((cid, len(overlap)))
            seen.add(normalized)
    return [cid for cid, _ in sorted(rows, key=lambda row: -row[1])[:3]]


_COMPLEX_SCOPE = frozenset("versus compare comparer comparaison difference differences between entre".split())


def channel_preserving_order(ids, bilingual_channels, *, limit=20, preferred=()):
    """Candidate shortlist: retain global leaders and per-index bilingual heads.

    Only reorder IDs in the already authorized global pool. Use ranks, never
    compare raw lexical scores across collections. Keep the unscored tail.
    """
    if type(limit) is not int or not 0 < limit <= 40:
        raise ValueError("Invalid shortlist limit")
    ordered = list(dict.fromkeys(ids))
    position = {cid: rank for rank, cid in enumerate(ordered)}
    channels = [list(dict.fromkeys(ranking)) for ranking in bilingual_channels]
    if any(cid not in position for ranking in [preferred, *channels] for cid in ranking):
        raise ValueError("Shortlist contains an unknown candidate")
    if not any(channels) and not preferred:
        return ordered
    # Candidate hypothesis: protect 40% of the reranker budget for the
    # existing global order; reserve remaining capacity for channel recall.
    global_head = ordered[:max(1, 2 * limit // 5)]
    reserved = []
    for rank in range(3):
        tier = [ranking[rank] for ranking in channels if len(ranking) > rank]
        reserved.extend(sorted(tier, key=position.__getitem__))
    head = list(dict.fromkeys([*global_head, *preferred, *reserved, *ordered]))[:limit]
    return head + [cid for cid in ordered if cid not in head]


def rerank_prefix(ids, texts, score, *, limit=10, score_by_id=None):
    """Score distinct input texts once and preserve every candidate and its ID."""
    if type(limit) is not int or not 0 < limit <= 40:
        raise ValueError("Invalid reranking limit")
    ordered = list(dict.fromkeys(ids))
    head = ordered[:limit]
    if not head:
        return ordered
    representations = list(dict.fromkeys(texts[cid] for cid in head))
    scores = score(representations)
    if len(scores) != len(representations) or not all(
        type(value) in (int, float) and isfinite(value) for value in scores
    ):
        raise ValueError("Invalid reranker output")
    by_text = dict(zip(representations, scores))
    if score_by_id is not None:
        score_by_id.update((cid, by_text[texts[cid]]) for cid in head)
    return sorted(head, key=lambda cid: -by_text[texts[cid]]) + ordered[limit:]


def lexical_tokens(text):
    """Fold accents while preserving punctuation internal to part codes."""
    folded = unicodedata.normalize("NFKD", text.casefold())
    folded = "".join(char for char in folded if not unicodedata.combining(char))
    return tuple(re.findall(r"[\w]+(?:[-.:/][\w]+)*", folded))


TERMS = (
    ("joint torique", "o-ring"),
    ("joint torique", "o ring"),
    ("puits de courant", "current sink"),
    ("source de courant", "current source"),
    ("longue portée", "long range"),
    ("cône collecteur", "collecting cone"),
    ("garantie", "warranty"),
    ("norme", "standard"),
    ("immunité", "immunity"),
    ("connecteur", "connector"),
)

EXTENDED_TERMS = (
    ("pictogramme", "icon"),
    ("voyant", "indicator"),
    ("clignote", "flashes"),
    ("clignotement", "flashing"),
    ("mode de surveillance", "monitoring mode"),
    ("mode surveillance", "monitoring mode"),
    ("mode de veille", "standby mode"),
    ("avertissement", "warning"),
    ("défaut", "fault"),
    ("acquittement", "acknowledgement"),
    ("lentille", "lens"),
    ("nomenclature", "parts list"),
)

GENERIC_TERMS = (
    ("soupape", "valve"),
    ("pression", "pressure"),
    ("tension nominale", "nominal voltage"),
    ("micrologiciel", "firmware"),
    ("controle", "check"),
    ("controles", "checks"),
    ("journal", "log"),
    ("chemin", "path"),
    ("perte", "loss"),
    ("inspection", "investigation"),
    ("non intrusif", "non-intrusive"),
    ("consigne", "setpoint"),
    ("jeu", "clearance"),
    ("courant", "current"),
    ("couple de serrage", "tightening torque"),
)


def bilingual_expansions(question, *, limit=4, expanded=True, generic=False):
    """Return a bounded secondary retrieval query, preserving the original query."""
    if type(limit) is not int or not 0 <= limit <= 8 or type(expanded) is not bool:
        raise ValueError("Invalid expansion limit")
    tokens = lexical_tokens(question)
    terms = TERMS + EXTENDED_TERMS if expanded else TERMS
    if generic:
        terms += GENERIC_TERMS
    aliases = sorted(
        ((lexical_tokens(left), lexical_tokens(right))
         for pair in terms for left, right in (pair, pair[::-1])),
        key=lambda pair: -len(pair[0]),
    )
    translated = []
    offset = 0
    while offset < len(tokens) and len(translated) < limit:
        match = next(((src, dst) for src, dst in aliases
                      if tokens[offset:offset + len(src)] == src), None)
        if match is None:
            offset += 1
            continue
        source, target = match
        phrase = " ".join(target)
        if phrase not in translated and not any(
            tokens[i:i + len(target)] == target for i in range(len(tokens))
        ):
            translated.append(phrase)
        offset += len(source)
    return translated


_CATALOGUE = re.compile(
    r"(?:what is (?:the )?(?:part number|reference)|"
    r"(?:what|which) (?:part|component) (?:corresponds|matches|does part number)|"
    r"what does part number|a quoi correspond la reference|"
    r"quelle (?:est la reference|reference|piece correspond)|quel composant correspond)\b"
)
_COMPLEX = re.compile(
    r"\b(?:how|why|replace|install|repair|troubleshoot|compare|and|or|"
    r"comment|pourquoi|remplacer|installer|reparer|comparer|et|ou)\b"
)
_PAGE = re.compile(r"\bpage\s+(\d{1,4})\b")
_PART_WITHOUT_SCOPE = re.compile(
    r"(?:quelle est la reference (?:de la|du|de l)|"
    r"what is the (?:part number|reference) (?:of|for) the) [a-z]+(?: [a-z]+)?"
)


def unscoped_part_lookup(question):
    """Detect a bare part-name lookup with no manual, model, or page qualifier."""
    return _PART_WITHOUT_SCOPE.fullmatch(" ".join(lexical_tokens(question))) is not None


def documentary_focus(question):
    """Build a sparse query from the distinguishing terms in the question."""
    terms = lexical_tokens(question)
    phrase = " " + " ".join(terms) + " "
    if _CATALOGUE.match(phrase.strip()) and any(term.isdecimal() for term in terms):
        components = (("lentille", "lens"), ("ecrou exterieur", "outer nut"))
        return tuple(english for french, english in components
                     if f" {french} " in phrase or f" {english} " in phrase)
    diagram = (("clearance", "espace"), ("cap", "chapeau"), ("beam", "faisceau"))
    terms_in_diagram = tuple(french for english, french in diagram if english in terms)
    if len(terms_in_diagram) >= 2:
        return terms_in_diagram
    ranges = (("courte portee", "courte portée"), ("moyenne portee", "moyenne portée"),
              ("longue portee", "longue portée"))
    range_terms = tuple(label for folded, label in ranges if f" {folded} " in phrase)
    if range_terms and {"emetteur", "recepteur"}.issubset(terms):
        return ("distance", "émetteur", "récepteur", *range_terms)
    return ()


def focused_candidates(question, focus, channels, by_id):
    """Prefer an explicit page or equipment heading, then distinct focused terms."""
    tokens = lexical_tokens(question)
    pages = {int(page) for page in _PAGE.findall(" ".join(tokens))}
    equipment = {token for token in tokens if token.isdecimal() and len(token) >= 3}
    phrases = tuple(f" {' '.join(lexical_tokens(term))} " for term in focus)
    scores = {}
    for channel in channels:
        for rank, cid in enumerate(channel):
            payload = by_id[cid].payload
            text = " " + " ".join(lexical_tokens(payload['text'])) + " "
            coverage = sum(term in text for term in phrases)
            if coverage:
                heading = lexical_tokens((payload.get('section_anchor') or {}).get('text', ''))
                scores[cid] = (payload['page'] in pages, bool(equipment.intersection(heading)), coverage, -rank)
    return sorted(scores, key=scores.__getitem__, reverse=True)[:3]


def route_question(question, references, equipment_aliases, *, visual=False):
    """Route from request text and caller-supplied authorized metadata only.

    References map normalized part codes to authorized equipment identities.
    Aliases map equipment mentions to identities in that same authorized scope.
    A catalogue route selects ranking only. Evidence checks apply to every route.
    """
    if visual:
        return "visual"
    terms = lexical_tokens(question)
    if not terms:
        return "fallback"
    phrase = " " + " ".join(terms) + " "
    codes = set(terms).intersection(references)
    mentioned = {key for alias, keys in equipment_aliases.items()
                 if " " + " ".join(lexical_tokens(alias)) + " " in phrase
                 for key in keys}
    if len(mentioned) > 1 or len(codes) > 1:
        return "fallback"
    if _CATALOGUE.match(phrase.strip()):
        if len(codes) != 1 or _COMPLEX.search(phrase):
            return "fallback"
        owners = set(references[next(iter(codes))])
        if len(owners) == 1 and (not mentioned or mentioned == owners):
            return "catalogue"
        return "fallback"
    return "general" if mentioned else "fallback"
