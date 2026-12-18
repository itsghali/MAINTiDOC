"""Experimental document-independent corpus ranking.

Dense cosine scores share a collection and a verified encoder. Sparse
relevance is computed over the authorized candidate pool, not compared
across Qdrant per-index lexical scores. Neither agreement nor lexical
coverage establishes that a passage entails the answer.
"""
from collections import Counter
from math import isfinite, log
import re
from maintidoc.assistant.candidate_ranking import lexical_tokens, weighted_rrf
from maintidoc.ingestion.model import IngestionError

# Language function words, not equipment aliases or answer vocabulary.
_STOP = frozenset("""
a an the of to in on at for from by with is are was were be been does do did
what which who when where why how and or not no it its this that these those
can could should would may must has have had as about me you
le la les l un une des du de d au aux en dans sur pour par avec est sont
etre etait et ou ne pas ce cette ces cet se sa son ses quel quelle quels
quelles que qui quoi quand comment pourquoi combien il elle ils elles
peut peux pouvez doit dois doivent je tu nous vous me moi
""".split())
_COMPLEX = frozenset("compare versus comparison comparer comparaison difference differences how why comment pourquoi procedure procedures steps etapes".split())
# Initial candidate bounds; calibrate on independent development/validation data.
MAX_DEEP = 12
MAX_NORMAL = 6
MAX_NARROW = 3


def terms(text):
    tokens = lexical_tokens(text)
    words = {word for token in tokens for word in re.findall(r'[^\W_]+', token)
             if word not in _STOP and (len(word) > 1 or word.isnumeric() or ord(word) > 127)}
    # Keep identifiers as a whole as well as their searchable components.
    return words | {token for token in tokens if any(c.isdigit() for c in token)
                    and any(c in '-.:/' for c in token)}


def plan(question, candidates, retrieved, owners, *, page_banners=None):
    """Return full ranking, neural prefix depth and explicit route reason.

    Use no file title, profile, product taxonomy, fixture ID or expected answer.
    Every candidate stays in the ranking. Keep the conservative deep route
    for weak agreement, multi-document competition, or complex questions.
    """
    by_id = {str(r.id): r for r in candidates}
    if len(by_id) != len(candidates) or set(by_id) != set(owners):
        raise IngestionError('CONSISTENCY_FAILED')
    if not by_id:
        return [], 0, 'empty_pool'
    q = terms(question)
    vocab = {cid: terms(r.payload['text']) for cid, r in by_id.items()}
    banner_terms = {}
    if page_banners:
        for key, text in page_banners.items():
            if text:
                banner_terms[key] = terms(text)
    def _stem(toks):
        return toks | {w[:-1] for w in toks if len(w) > 4 and w.endswith('s')}
    q_match = _stem(q)
    vocab_match = {
        cid: _stem(
            tokens | banner_terms.get((by_id[cid].payload.get('index_id'), by_id[cid].payload.get('page')), set())
        )
        for cid, tokens in vocab.items()
    }
    df = Counter(t for tokens in vocab_match.values() for t in tokens & q_match)
    weights = {t: 1 + log((len(by_id)+1)/(df[t]+1)) for t in sorted(q_match)}
    denominator = sum(weights.values())
    coverage = {cid: sum(weights[t] for t in sorted(tokens & q_match))/denominator
                if denominator else 0.0 for cid, tokens in vocab_match.items()}
    dense = {}
    hybrid = []
    seen = set()
    for source, found in retrieved:
        iid = source['job']['index_id']
        if iid in seen:
            raise IngestionError('CONSISTENCY_FAILED')
        seen.add(iid)
        local = {str(r.id) for r in found['candidates']}
        trace = found.get('trace', {}).get('candidate', {})
        for item in trace.get('dense_ranked', []):
            cid, score = item.get('id'), item.get('score')
            if (cid not in local or cid not in by_id or cid in dense
                    or owners[cid]['job']['index_id'] != iid
                    or type(score) not in (int, float) or not isfinite(score)):
                raise IngestionError('CONSISTENCY_FAILED')
            dense[cid] = score
        head = (trace.get('channels', {}).get('hybrid') or [])[:1]
        if any(cid not in local or cid not in by_id
               or owners[cid]['job']['index_id'] != iid for cid in head):
            raise IngestionError('CONSISTENCY_FAILED')
        hybrid.extend(head)
    dense_order = sorted(dense, key=lambda cid: (-dense[cid], cid))
    lexical = sorted((cid for cid in by_id if coverage[cid] > 0),
                     key=lambda cid: (-coverage[cid], -dense.get(cid, -2), cid))
    channels = {k: v for k, v in [('dense', dense_order), ('lexical', lexical)] if v}
    fused = weighted_rrf(channels, dict.fromkeys(channels, 1)) if channels else []
    # Retain per-index hybrid leaders and all other authorized candidates.
    ordered = list(dict.fromkeys([*fused, *sorted(hybrid), *sorted(by_id)]))
    # Reserve channel leaders before the bounded neural prefix, especially
    # for cross-language questions whose lexical coverage is weak.
    ordered = list(dict.fromkeys([*fused[:2], *dense_order[:2], *lexical[:2], *ordered]))
    from maintidoc.assistant.corpus import _is_header_banner
    substantive = [cid for cid in ordered if not _is_header_banner(by_id[cid].payload)]
    if substantive:
        banners = [cid for cid in ordered if _is_header_banner(by_id[cid].payload)]
        ordered = [*substantive, *banners]
    if not q or not dense_order or not lexical:
        return ordered, min(MAX_DEEP, len(ordered)), 'insufficient_independent_signals'
    leader = dense_order[0]
    leader_is_banner = bool(substantive) and _is_header_banner(by_id[leader].payload)
    # Dense tie-breaking must not manufacture independent lexical agreement.
    lexical_unique = len(lexical) == 1 or coverage[lexical[0]] > coverage[lexical[1]]
    independent = leader == lexical[0] and leader in hybrid and lexical_unique
    other_owner = any(coverage[cid] >= coverage[leader] and
                      owners[cid]['job']['index_id'] != owners[leader]['job']['index_id']
                      for cid in lexical)
    complex_question = bool(_COMPLEX.intersection(lexical_tokens(question)))
    # Strict agreement and full lexical coverage are merely a conservative
    # shortcut hypothesis; all downstream verification remains mandatory.
    if (not leader_is_banner and independent and len(q) >= 3 and q.issubset(vocab[leader])
            and not other_owner and not complex_question):
        return [leader] + [cid for cid in ordered if cid != leader], 0, 'independent_heads_full_coverage'
    if not leader_is_banner and independent and coverage[leader] >= 0.75 and not other_owner and not complex_question:
        return ordered, min(MAX_NARROW, len(ordered)), 'agreement_partial_coverage'
    if complex_question or other_owner or coverage[lexical[0]] < 0.5:
        return ordered, min(MAX_DEEP, len(ordered)), 'complex_or_competing_or_weak_evidence'
    return ordered, min(MAX_NORMAL, len(ordered)), 'bounded_neural_ranking'
