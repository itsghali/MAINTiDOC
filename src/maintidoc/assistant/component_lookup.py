"""Bounded relevance and citation checks for explicit component-reference lookups.

Only previously authorized candidate text and descriptive profiles are used.
Profile matches prioritize evidence; they never establish an answer or exclude
other authorized manuals. Unsupported formulations keep the existing policy.
"""
import re
from maintidoc.assistant.candidate_ranking import lexical_tokens


_LOOKUP = re.compile(
    r"^(?:what is|what's|give me) (?:the )?(?:part number|reference) "
    r"(?:of|for) (?:the )?(.+?) (?:for|of|on|in) (?:the )?(.+)$"
)
_REFERENCE = re.compile(r"\b(?:part number|reference|p/n|part no)\b", re.I)
_MODIFIERS = {"replacement", "spare", "optional"}
_COMPLEX = {"and", "or", "versus", "vs", "compare", "different", "which"}


def explicit_lookup(question):
    """Recognize a narrow, single-component English lookup with explicit scope."""
    match = _LOOKUP.fullmatch(" ".join(lexical_tokens(question)))
    if not match:
        return None
    component, scope = (tuple(part.split()) for part in match.groups())
    while component and component[0] in _MODIFIERS:
        component = component[1:]
    if not (2 <= len(component) <= 7 and 2 <= len(scope) <= 14):
        return None
    if _COMPLEX.intersection(component + scope):
        return None
    return component, scope


def contains_phrase(text, phrase):
    tokens = lexical_tokens(text)
    return any(tokens[i:i+len(phrase)] == phrase for i in range(len(tokens)-len(phrase)+1))


def component_in_text(text, component):
    """Also recognize nearby reversed catalogue labels (e.g. 'nut, outer')."""
    tokens = lexical_tokens(text)
    window = len(component) + 3
    required = set(component)
    return any(required.issubset(tokens[i:i+window]) for i in range(len(tokens)))


def preferred_lookup(question, ids, records, owners, *, limit=3):
    """Reserve a bounded share of the existing shortlist for a matching manual.

    Return (preferred IDs, strong direct matches). Ambiguous or absent document
    scope never forces a document selection. No new search or model call.
    """
    lookup = explicit_lookup(question)
    if lookup is None:
        return [], []
    component, scope = lookup
    profiles = {}
    for cid in ids:
        owner = owners.get(cid)
        if not owner:
            continue
        iid = owner['job']['index_id']
        profiles[iid] = owner.get('profile', {})
    matched = {iid for iid, profile in profiles.items()
               if any(contains_phrase(profile.get(field, ''), scope)
                      for field in ('title', 'description'))}
    if len(matched) != 1:
        return [], []
    chosen_index = next(iter(matched))
    local = [cid for cid in ids if cid in owners and owners[cid]['job']['index_id'] == chosen_index]
    exact = [cid for cid in local if component_in_text(records[cid].payload['text'], component)]
    strong = [cid for cid in exact if (records[cid].payload.get('chunk_kind') == 'catalogue_record'
                                      or _REFERENCE.search(records[cid].payload['text']))]
    preferred = list(dict.fromkeys([*strong, *exact, *local]))[:limit]
    return preferred, [cid for cid in strong if cid in preferred]


def component_citation_supported(question, answer, *, has_photo=False):
    """Reject unsupported component equivalence in precise lookup questions.

    This is an additional lexical refusal gate, not semantic proof. A positive
    check never replaces the exact-quote, model, ACL or independent review gates.
    """
    lookup = explicit_lookup(question)
    if has_photo or lookup is None or answer.get('decision') != 'answer':
        return True
    component, _ = lookup
    claims = answer.get('claims', [])
    # At least one cited excerpt must name the requested component. If a claim
    # explicitly names that component, its own excerpt must also name it.
    matches = [component_in_text(c['quote'], component) for c in claims]
    return any(matches) and all(
        matched or not component_in_text(claim['statement'], component)
        for claim, matched in zip(claims, matches)
    )
