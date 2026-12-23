"""P02b (CHG-0461): deterministic equipment consistency of a verified answer.

Project rule (AGENTS.md P3-C1; FROM PDF §8 p5-6, MANDATORY): never mix facts of
different models/equipment; ambiguity or contradiction => clarification. The
independent critic judges whether each quote supports its statement; it does not
check that the cited source concerns the equipment of the question. This gate
does, without a model call, from the authorized corpus snapshots (the extractive
profile of each searched source, already re-verified on every display).

Identity of a source (DERIVED, parents FR-008-019, SEC-003/004):
  * designations: alphanumeric model identifiers of the profile excerpts
    (``PA-100``, ``SAN-LAB 2000``, ``AMBRE-R5``), table cells read apart, scored
    by frequency with bonuses for the first non-table identifier line and for
    title-like lines (family word + identifier);
    codes mentioned less often (alarm ``T201``, another product named in
    passing) are not designations;
  * families: a small FR/EN lexicon read from ``famille`` lines, else from the
    first title-like line (soft signal: an unknown family never removes a claim).
Sources sharing a designation form one equipment unit (manual + table + scan).

Policy on the claims of an answer (any decision):
  * a claim whose statement names a designation absent from the question, from
    its own quote and from its own source unit is removed (unsupported binding);
  * the question names models/families => claims from other units are removed;
    every named target must stay covered (by unit or by a quote naming it);
  * remaining claims span more than one unit not all named => clarification;
  * question names nothing: single unit is kept (the single equipment the
    evidence identifies) unless ``require_named_equipment`` is set and the corpus
    holds more than one unit.
The gate only removes claims or replaces the answer by a fixed clarification; it
never adds text. Out of scope: product names without digits (``Searchline Excel``)
are not designations; such a source is its own unit.
"""
from __future__ import annotations

import re
import unicodedata
from copy import deepcopy

from maintidoc.assistant.grounding import (CLARIFICATION_PREFIXES, EQUIPMENT_AMBIGUOUS, EQUIPMENT_MISMATCH,
                                           EQUIPMENT_UNNAMED, safe_response, sanitize_clarification_detail)

_TOKEN = re.compile(r"[^\s,;:()\[\]{}|/\"«»'’`]+")
_UNIT = re.compile(r"^\d+(?:[.,]\d+)?(?:-\d+(?:[.,]\d+)?)?(?:v|vcc|vdc|vac|ma|a|w|kw|hz|khz|bar|mbar|psi|degc|c|mm|cm|"
                   r"m|km|s|ms|min|h|kg|g|ppm|lel|db|nm|mo|go|gb|mb|kb|ko|x)$", re.I)
_NOT_DESIGNATION = re.compile(r"^(?:fig|figure|tab|table|tableau|p|pp|page|man|rev|issue|version|v|iso|en|iec|ch|"
                              r"sec|section|step|etape|annexe|ref)\b", re.I)
_JOIN_STOP = frozenset('''version issue page pages manual manuel rev revision section chapter chapitre figure fig
table tableau step etape edition annexe appendix iso en iec note case cas code lot dossier numero cabinet tiroir
reference classe class zone type et and de du des la le les pour for the of a au aux sur'''.split())
_FAMILIES = {
    'pump': ('pompe', 'pompes', 'pump', 'pumps'),
    'compressor': ('compresseur', 'compresseurs', 'compressor', 'compressors'),
    'gas_detector': ('detecteur', 'detecteurs', 'detector', 'detectors'),
    'respirator': ('masque', 'masques', 'mask', 'masks', 'respirateur', 'respirateurs', 'respirator', 'respirators'),
    'storage_array': ('baie', 'baies', 'san'),
    'showcase': ('vitrine', 'vitrines', 'showcase'),
    'weighing': ('pesage', 'weighing'),
}
_FAMILY_OF = {word: family for family, words in _FAMILIES.items() for word in words}


def fold(text):
    return ''.join(ch for ch in unicodedata.normalize('NFKD', (text or '').casefold())
                   if not unicodedata.combining(ch)).replace('\u2019', "'")


def key(designation):
    return re.sub(r'[^0-9a-z]', '', fold(designation))


def _components(designation):
    return re.findall(r'[0-9]+|[a-z]+', fold(designation))


def _is_code(token):
    return (2 <= len(token) <= 24 and token[0].isalpha() and any(c.isdigit() for c in token)
            and any(c.isalpha() for c in token) and not _UNIT.match(token) and not _NOT_DESIGNATION.match(token))


def designations(text):
    """Ordered designation candidates of one line, display form (table cells apart)."""
    found = []
    for cell in str(text or '').split('|'):
        found.extend(_cell_designations(cell))
    return found


def _cell_designations(text):
    tokens = [m.group().strip('.-_') for m in _TOKEN.finditer(text or '')]
    found, skip = [], False
    for index, token in enumerate(tokens):
        if skip:
            skip = False
            continue
        following = tokens[index + 1] if index + 1 < len(tokens) else ''
        joinable = (following and (following.isdigit() and 3 <= len(following) <= 5
                                   or (_is_code(following) and len(following) <= 4)))
        word = re.sub(r'[^A-Za-zÀ-ÿ-]', '', token)
        if (joinable and word == token and len(token.replace('-', '')) >= 3 and token[0].isupper()
                and fold(token) not in _JOIN_STOP):
            found.append(f'{token} {following}')
            skip = True
        elif _is_code(token):
            found.append(token)
    return found


def _lines(profile):
    out = []
    for excerpt in (profile or {}).get('excerpts') or []:
        out.extend(line.strip() for line in str(excerpt.get('text', '')).splitlines() if line.strip())
    return out


def _families(text):
    return {_FAMILY_OF[word] for word in re.findall(r'[a-z]+', fold(text)) if word in _FAMILY_OF}


def source_identity(profile):
    """Designations (normalized keys) and families of one source profile."""
    lines = _lines(profile)
    scores, display, title, first = {}, {}, None, None
    for line in lines:
        found = designations(line)
        titled = bool(found) and bool(_families(line))
        if titled and title is None:
            title = line
        # The first identifier line that is not a table row (<= 2 cells) is a heading candidate.
        heading = bool(found) and first is None and line.count('|') <= 1
        if heading:
            first = line
        for item in found:
            k = key(item)
            # Occurrence 2; heading line +3; title-like line (family word + identifier) +4.
            scores[k] = scores.get(k, 0) + 2 + (3 if heading else 0) + (4 if titled else 0)
            display.setdefault(k, item)
    models = set()
    if scores:
        best = max(scores.values())
        models = {k for k, v in scores.items() if v == best}
    declared = [line for line in lines if 'famille' in fold(line) or 'family' in fold(line)]
    family_text = ' '.join(declared or [title or ''])
    return dict(models=frozenset(models), families=frozenset(_families(family_text)),
                display={k: display[k] for k in models})


class EquipmentRegistry:
    def __init__(self, identities):
        self._identity = identities
        parent = {sha: sha for sha in identities}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        owners = {}
        for sha, identity in identities.items():
            for model in identity['models']:
                if model in owners:
                    parent[find(sha)] = find(owners[model])
                else:
                    owners[model] = sha
        self._unit = {sha: find(sha) for sha in identities}
        self._model_units = {m: self._unit[s] for m, s in owners.items()}
        self._aliases = {}
        for sha, identity in identities.items():
            for model, shown in identity['display'].items():
                parts = _components(shown)
                pattern = r'(?<![0-9a-z])' + r'[\s\-_./]*'.join(map(re.escape, parts)) + r'(?![0-9a-z])'
                patterns = [pattern]
                numeric = [p for p in parts if p.isdigit()]
                if len(parts) > 2 and parts[0].isalpha() and numeric:
                    short = [parts[0], *numeric]
                    patterns.append(r'(?<![0-9a-z])' + r'[\s\-_./]*'.join(map(re.escape, short)) + r'(?![0-9a-z])')
                self._aliases[model] = [re.compile(p) for p in patterns]

    @classmethod
    def from_snapshots(cls, snapshots):
        return cls({s['source_sha256']: source_identity(s.get('profile')) for s in snapshots})

    def identity(self, sha):
        return self._identity[sha]

    def unit_of(self, sha):
        return self._unit.get(sha, sha)

    def units(self):
        return set(self._unit.values())

    def named_models(self, text):
        folded = fold(text)
        return {m for m, patterns in self._aliases.items() if any(p.search(folded) for p in patterns)}

    def named_families(self, text):
        known = {f for i in self._identity.values() for f in i['families']}
        return _families(text) & known

    def unit_families(self, unit):
        return {f for sha, u in self._unit.items() if u == unit for f in self._identity[sha]['families']}


def safe_equipment_response(reason):
    return safe_response(reason, False)


def enforce(question, answer, evidence, snapshots, *, require_named_equipment=False):
    """Return (answer, diagnostics). Never adds claims or text."""
    claims = list(answer.get('claims') or [])
    if not snapshots or len(snapshots) < 2:
        return answer, dict(outcome='not_corpus')
    if not claims:
        return answer, dict(outcome='no_claims')
    registry = EquipmentRegistry.from_snapshots(snapshots)
    by_id = {e['evidence_id']: e for e in evidence}
    named_models = registry.named_models(question)
    named_families = registry.named_families(question)
    model_units = {registry._model_units[m] for m in named_models}
    targets = [('model', m, {registry._model_units[m]}) for m in sorted(named_models)]
    for family in sorted(named_families):
        units = {u for u in registry.units() if family in registry.unit_families(u)}
        if units and not units & model_units:
            targets.append(('family', family, units))
    claim_units, dropped = [], []
    for index, claim in enumerate(claims):
        item = by_id.get(claim.get('source_id'))
        sha = item.get('source_sha256') if item else None
        unit = registry.unit_of(sha) if sha else None
        statement_models = registry.named_models(claim.get('statement', ''))
        own = {m for m, u in registry._model_units.items() if u == unit}
        bound = named_models | own | registry.named_models(claim.get('quote', '') or (item or {}).get('text', ''))
        if unit is None or statement_models - bound:
            dropped.append(index)
            claim_units.append(unit)
            continue
        if targets:
            families = registry.unit_families(unit)
            hit = any(unit in units for kind, _, units in targets)
            soft = (not named_models and all(kind == 'family' for kind, _, _ in targets) and not families)
            if not hit and not soft:
                dropped.append(index)
        claim_units.append(unit)
    kept = [i for i in range(len(claims)) if i not in dropped]
    diagnostics = dict(named_models=sorted(named_models), named_families=sorted(named_families),
                       claim_units=[u[:12] if u else None for u in claim_units], dropped=dropped,
                       corpus_units=len(registry.units()))

    def refuse(reason, outcome):
        diagnostics['outcome'] = outcome
        return safe_equipment_response(reason), diagnostics
    if not kept:
        return refuse(EQUIPMENT_MISMATCH if targets or dropped else EQUIPMENT_AMBIGUOUS, 'mismatch')
    kept_units = {claim_units[i] for i in kept}
    if len(kept_units) > 1 and not kept_units <= model_units:
        return refuse(EQUIPMENT_AMBIGUOUS, 'ambiguous')
    if len(targets) > 1:
        for _, label, units in targets:
            covered = any(claim_units[i] in units for i in kept)
            if not covered:
                quoted = ' '.join(claims[i].get('quote', '') or '' for i in kept)
                covered = (label in registry.named_models(quoted) if label in registry._model_units
                           else label in _families(quoted))
            if not covered:
                return refuse(EQUIPMENT_MISMATCH, 'uncovered')
    if not targets and require_named_equipment and len(registry.units()) > 1:
        return refuse(EQUIPMENT_UNNAMED, 'unnamed')
    if not dropped:
        diagnostics['outcome'] = 'kept'
        return answer, diagnostics
    if 'calculation' in answer:
        return refuse(EQUIPMENT_MISMATCH, 'mismatch')
    result = deepcopy(answer)
    result['claims'] = [deepcopy(claims[i]) for i in kept]
    clarification = result.get('clarification') or ''
    for prefix in CLARIFICATION_PREFIXES:
        if clarification.startswith(f'{prefix} — '):
            detail = sanitize_clarification_detail(clarification[len(prefix) + 3:], result['claims'])
            result['clarification'] = f'{prefix} — {detail}' if detail else prefix
    diagnostics['outcome'] = 'filtered'
    return result, diagnostics


EQUIPMENT_PACKING_VARIABLE = 'MAINTIDOC_P02C_EQUIPMENT_PACKING'


def equipment_packing_enabled(environ=None):
    """P02c (CHG-0473) opt-in flag: '0' (default) or '1'."""
    import os
    env = os.environ if environ is None else environ
    value = env.get(EQUIPMENT_PACKING_VARIABLE, '0')
    if value not in {'0', '1'}:
        raise ValueError(f'Invalid setting: {EQUIPMENT_PACKING_VARIABLE}')
    return value == '1'


def named_units(question, registry):
    """Equipment units the question names: models first, else families."""
    units = {registry._model_units[m] for m in registry.named_models(question)}
    if not units:
        for family in registry.named_families(question):
            units |= {u for u in registry.units() if family in registry.unit_families(u)}
    return units


def scope_ranked(question, ranked, snapshots, sha_of):
    """P02c (CHG-0473): keep only passages of the equipment the question names.

    Owner decision CHG-0471: one named equipment => its unit (every manual of
    it); two or more => each named unit, the best passage of each leading in
    rank order; nothing named, single-source corpus or no candidate of a named
    unit => ranking unchanged. Never adds a passage; kept order and scores are
    unchanged otherwise. The answer-side ``enforce`` gate is unchanged.
    """
    if not snapshots or len(snapshots) < 2:
        return ranked, dict(outcome='not_corpus')
    registry = EquipmentRegistry.from_snapshots(snapshots)
    units = named_units(question, registry)
    if not units:
        return ranked, dict(outcome='unnamed')
    known = {s['source_sha256'] for s in snapshots}

    def unit(record):
        sha = sha_of(record)
        return registry.unit_of(sha) if sha in known else None
    kept = [pair for pair in ranked if unit(pair[0]) in units]
    if not kept:
        return ranked, dict(outcome='no_named_candidate', named_units=len(units))
    if len(units) > 1:
        leads = {}
        for pair in kept:
            leads.setdefault(unit(pair[0]), pair)
        heads = list(leads.values())
        kept = heads + [pair for pair in kept if all(pair is not h for h in heads)]
    return kept, dict(outcome='scoped', named_units=len(units), removed=len(ranked) - len(kept))
