"""Conservative adaptive-ranking hypothesis for the isolated S4 benchmark.

Agreement is a ranking signal, not a proof of an answer. Never skip authorization,
generation review or reference validation. Do not enable this policy in production
before local source-checked comparisons and owner review.
"""
import re
from maintidoc.assistant.candidate_ranking import lexical_tokens

_GENERIC = frozenset({"manual", "manuel", "guide", "handbook", "notice", "instruction",
                      "instructions", "installation", "maintenance", "operating", "operation",
                      "user", "technical", "document", "reference", "version", "revision",
                      "honeywell", "pour", "avec", "dans", "the", "and", "les", "des"})
_COMPLEX = frozenset({"and", "or", "versus", "compare", "comparison", "et", "ou",
                      "comparer", "comparaison", "difference", "procedure", "steps",
                      "etapes", "how", "comment", "pourquoi", "why"})
_FACTUAL = frozenset({"what", "which", "quel", "quelle", "quels", "quelles", "combien"})


def _scope_pairs(text):
    # Filenames may join equipment names with hyphens/underscores.
    tokens = lexical_tokens(re.sub(r'[-_.:/]+', ' ', text))
    return {(a, b) for a, b in zip(tokens, tokens[1:])
            if a not in _GENERIC and b not in _GENERIC
            and min(len(a), len(b)) >= 3}


def evidence_route(question, ordered, retrieved, owners):
    """Return a routing decision, never an answer or a confidence percentage."""
    terms = lexical_tokens(question)
    if not terms or terms[0] not in _FACTUAL or _COMPLEX.intersection(terms):
        return "deep", "non_simple_question"
    if not ordered:
        return "deep", "no_candidates"
    pairs = _scope_pairs(question)
    scopes = [source["job"]["index_id"] for source, _ in retrieved
              if pairs.intersection(_scope_pairs(source.get("profile", {}).get("title", "")))]
    if len(set(scopes)) != 1:
        return "deep", "scope_not_unique"
    cid = ordered[0]
    owner = owners.get(cid)
    if owner is None or owner["job"]["index_id"] != scopes[0]:
        return "deep", "global_head_scope_mismatch"
    agreements = []
    for source, found in retrieved:
        channels = found.get("trace", {}).get("candidate", {}).get("channels", {})
        dense = channels.get("dense") or []
        lexical = channels.get("normalized") or channels.get("raw") or []
        if dense and lexical and dense[0] == lexical[0]:
            agreements.append((source["job"]["index_id"], dense[0]))
    if agreements != [(scopes[0], cid)]:
        return "deep", "independent_heads_do_not_agree"
    return "fast", "unique_scope_and_independent_head_agreement"
