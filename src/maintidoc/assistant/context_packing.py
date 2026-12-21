"""Version-aware evidence packing without changing source text."""

import re
from bisect import bisect_left, bisect_right
from collections import Counter

from maintidoc.ingestion.model import IngestionError


_NEGATIONS = frozenset({"no", "not", "non", "none", "sans", "aucun", "aucune", "absence", "never", "jamais", "pas", "ni", "without"})


def identity_only_fragment(payload, question):
    """Recognize a short label that repeats the question's identity, not an answer.

    This only affects ranking. The caller retains every verified candidate and
    may still select the fragment when no more informative passage exists.
    Tables, quantities, negations and sentence-like text remain eligible.
    """
    from maintidoc.assistant.generic_ranking import terms
    from maintidoc.assistant.candidate_ranking import lexical_tokens

    if payload.get("element_type", "paragraph") not in {"paragraph", "ocr_text"}:
        return False
    raw = payload.get("text", "")
    if not isinstance(raw, str) or len(raw.strip()) > 90 or not raw.strip():
        return False
    if re.search(r"[.!?;:=]", raw):
        return False
    words = terms(raw)
    if not words or len(words) > 8 or set(lexical_tokens(raw)) & _NEGATIONS:
        return False
    if re.search(r"\d+(?:[.,]\d+)?\s*(?:%|°[CF]|mV|kV|V|mA|A|kW|W|kg|mm|cm|m|kPa|Pa|bar|ms|min|h)\b", raw):
        return False
    question_words = terms(question)
    identity_label = re.match(
        r"\s*(?:equipment|equipement|device|asset|document|manual|manuel)\b",
        raw.casefold(),
    ) is not None
    return bool(words & question_words) and (identity_label or len(words - question_words) <= 2)


def prioritize_informative(ranked, question):
    """Put answer-bearing candidates before identity labels, preserving the tail.

    Keep one leading identity fragment for source orientation. Never add or
    discard a candidate, score, source or page; downstream caps still apply.
    """
    ranked = list(ranked)
    informative = [pair for pair in ranked if not identity_only_fragment(pair[0].payload, question)]
    if not informative:
        return ranked
    labels = [pair for pair in ranked if identity_only_fragment(pair[0].payload, question)]
    if not labels:
        return ranked
    return [*informative[:1], *labels[:1], *informative[1:], *labels[1:]]


def contextual_manifest(manifest):
    from maintidoc.context_index import CONTEXT_SCHEMA
    from maintidoc.chunk_representation import CANDIDATE_POLICY

    config = manifest.get("config", {})

    return (
        config.get("schema_revision") == CONTEXT_SCHEMA
        and config.get("representation_policy") == CANDIDATE_POLICY
    )


def section_metadata(element):
    anchor = element.get("section_anchor")
    page = element.get("page")

    if (
        isinstance(anchor, dict)
        and type(page) is int
        and page > 0
        and type(anchor.get("page")) is int
        and anchor["page"] == page
        and isinstance(anchor.get("text"), str)
        and anchor["text"].strip()
        and len(anchor["text"]) <= 512
    ):
        return {
            "page": page,
            "text": anchor["text"]
        }

    return None


def evidence_excerpt(text, limit, query_terms, *, table=False):
    """Select a contiguous, citable source span around matching text."""
    from maintidoc.assistant.generic_ranking import terms

    if len(text) <= limit or not query_terms:
        return text[:limit]

    # Tables use row boundaries. Keep the column headings when the matching
    # rows fit in the same excerpt. Legacy prose can contain very long lines.
    boundary = r'\n+' if table else r'\n+|(?<=[.!?;])\s+'
    starts = [0, *(match.end() for match in re.finditer(boundary, text)
                   if match.end() < len(text))]
    ends = [*starts[1:], len(text)]
    matches = [query_terms & terms(text[start:end]) for start, end in zip(starts, ends, strict=True)]
    # Repeated column language carries less row-selection information than a
    # label or identifier present on one row. Keep the quoted span contiguous.
    frequencies = Counter(term for row in matches for term in row) if table else {}
    weights = {term: 1 / frequencies.get(term, 1) for term in query_terms}
    best_score, best_start, best_end = 0, 0, limit
    for first, start in enumerate(starts):
        covered = set()
        for last in range(first, len(ends)):
            end = ends[last]
            if end - start > limit:
                break
            covered.update(matches[last])
            score = sum(weights[term] for term in sorted(covered))
            if score > best_score or (score == best_score and start == best_start and end > best_end):
                best_score, best_start, best_end = score, start, end

    # PDF rows and unpunctuated blocks can exceed the budget on their own.
    # Compare word-aligned windows around relevant terms in those spans.
    for start, end, matched in zip(starts, ends, matches, strict=True):
        if end - start <= limit or sum(weights[term] for term in sorted(matched)) <= best_score:
            continue
        words = list(re.finditer(r'\S+', text[start:end]))
        left = [start + word.start() for word in words]
        right = [start + word.end() for word in words]
        seen = set()
        for offset, word in enumerate(words):
            if not matched & terms(word.group()):
                continue
            first = bisect_left(left, right[offset] - limit // 2)
            first = min(first, offset)
            last = bisect_right(right, left[first] + limit) - 1
            if last < offset or (first, last) in seen:
                continue
            seen.add((first, last))
            snippet = text[left[first]:right[last]]
            score = sum(weights[term] for term in sorted(matched & terms(snippet)))
            if score > best_score:
                best_score, best_start, best_end = score, left[first], right[last]
    return text[best_start:best_end].rstrip()


def pack_texts(chosen, budget, adaptive=False, cap=1200, *, question=None, preserve_order=False):
    chosen = list(chosen)

    if not chosen:
        return chosen, []

    if (
        type(budget) is not int or budget <= 0
        or type(cap) is not int or cap <= 0
        or len(chosen) > 5
    ):
        raise IngestionError("INVALID_REQUEST")

    # Preserve structural neighbor order when expansion occurred.
    if adaptive and not preserve_order and all(score is not None for _, score in chosen):
        chosen.sort(key=lambda pair: -pair[1])

    raw = [record.payload["text"] for record, _ in chosen]

    fair = min(cap, budget // len(raw))
    allocations = [min(len(text), fair) for text in raw]

    if adaptive:
        remaining = budget - sum(allocations)

        for i, text in enumerate(raw):
            extra = min(
                remaining,
                min(cap, len(text)) - allocations[i]
            )
            allocations[i] += extra
            remaining -= extra

    if question is None:
        return chosen, [text[:limit] for text, limit in zip(raw, allocations, strict=True)]
    from maintidoc.assistant.generic_ranking import terms

    query_terms = terms(question)
    return chosen, [evidence_excerpt(text, limit, query_terms, table=record.payload.get('element_type') == 'table')
                    for (record, _), text, limit in zip(chosen, raw, allocations, strict=True)]


def section_fields(element, enabled):
    anchor = section_metadata(element) if enabled else None
    return {"section_anchor": anchor} if anchor is not None else {}


def prompt_source(evidence, include_document=False):
    keys = ["evidence_id", "page", "element_id", "text"]

    if include_document or "section_anchor" in evidence:
        keys += ["document_id", "version"]

    result = {key: evidence[key] for key in keys}

    if "section_anchor" in evidence:
        result["section_anchor"] = dict(evidence["section_anchor"])

    return result


from contextlib import contextmanager
from contextvars import ContextVar

_DOCUMENT_TITLES: ContextVar[dict[str, str] | None] = ContextVar('maintidoc_document_titles', default=None)


@contextmanager
def document_titles_context(titles):
    token = _DOCUMENT_TITLES.set(dict(titles) if titles else {})
    try:
        yield
    finally:
        _DOCUMENT_TITLES.reset(token)


def prompt_sources(evidence, *, include_document=False, document_titles=None):
    """Build prompt source dicts preserving section_anchor and multi-doc titles."""
    titles = document_titles if document_titles is not None else (_DOCUMENT_TITLES.get() or {})
    multi_doc = len({(item['document_id'], item['version'], item.get('source_sha256')) for item in evidence}) > 1
    sources = []
    for item in evidence:
        source = prompt_source(item, include_document=include_document)
        if multi_doc:
            title = titles.get(item.get('source_sha256'))
            if isinstance(title, str) and title.strip():
                source['document_title'] = title.strip()[:120]
        sources.append(source)
    return sources


def documentary_prompt_sources(evidence, *, document_titles=None):
    """Compact aliases preserve authorized document/version identity in one packet."""
    documents = {}
    sources = []
    titles = document_titles if document_titles is not None else (_DOCUMENT_TITLES.get() or {})
    multi_doc = len({(item['document_id'], item['version'], item.get('source_sha256')) for item in evidence}) > 1
    for item in evidence:
        key = (item['document_id'], item['version'], item.get('source_sha256'))
        document = documents.setdefault(key, f'D{len(documents) + 1}')
        source = prompt_source(item)
        source.pop('document_id', None)
        source.pop('version', None)
        source['document'] = document
        if multi_doc:
            title = titles.get(item.get('source_sha256'))
            if isinstance(title, str) and title.strip():
                source['document_title'] = title.strip()[:120]
        sources.append(source)
    return sources
