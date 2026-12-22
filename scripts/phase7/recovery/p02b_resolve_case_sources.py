"""P02b (CHG-0464): resolve name hints of frozen Web case files to source SHA-256.

The frozen owner set (``r1b-live-cases-v1.json``) names documents by hint
(« san-lab », « searchline »...), while the UI store exposes opaque ``ui-<sha>``
ids, so the strict reporter counted correct citations as MISSING_REQUIRED_SOURCE.
This tool writes a NEW versioned file (``*-v2.json``); the v1 file is left as is.
Each ``required_sources`` entry keeps its hints and gains ``document_sha256``,
resolved through the corpus metadata: catalogue fields (document id, label,
original file name, manufacturer, manual reference) and the equipment
designations of each source profile (``equipment_consistency``). A requirement
is resolved by the first hint that matches exactly one document; otherwise it is
left unresolved (hints only) and listed in ``resolution``.

    python scripts/phase7/recovery/p02b_resolve_case_sources.py --cases <v1.json> --catalogue <catalogue.json> --out <v2.json>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'src'), str(Path(__file__).resolve().parent)]

from maintidoc.assistant.equipment_consistency import EquipmentRegistry, fold  # noqa: E402


def metadata(catalogue_path, profiles):
    catalogue = json.loads(Path(catalogue_path).read_text(encoding='utf-8'))
    registry = EquipmentRegistry.from_snapshots(
        [dict(source_sha256=s, profile=p) for s, p in profiles.items()]) if profiles else None
    docs = {}
    for entry in catalogue['documents']:
        sha = entry['sha256']
        fields = [entry.get(k) or '' for k in ('document_id', 'label', 'original_filename', 'manufacturer',
                                               'manual_reference', 'path')]
        if registry is not None and sha in profiles:
            fields.extend(registry.identity(sha)['display'].values())
            fields.extend(e.get('text', '') for e in profiles[sha].get('excerpts', []))
        docs[sha] = fold(' '.join(map(str, fields)))
    return docs


def resolve(hints, docs):
    for hint in hints:
        needle = fold(hint)
        matches = sorted(sha for sha, text in docs.items() if needle and needle in text)
        if len(matches) == 1:
            return matches, hint
    return [], None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--cases', type=Path, required=True)
    parser.add_argument('--catalogue', type=Path, required=True)
    parser.add_argument('--profiles', type=Path, help='JSON {sha: profile} (optional, from the source PDFs)')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--expect-clarify', nargs='*', default=[], metavar='CASE_ID',
                        help='owner decision: these cases now expect a clarification (writes the next version)')
    parser.add_argument('--owner-note', default='')
    args = parser.parse_args()
    raw = args.cases.read_bytes()
    cases = json.loads(raw)
    profiles = json.loads(args.profiles.read_text(encoding='utf-8')) if args.profiles else {}
    docs = metadata(args.catalogue, profiles)
    resolution = []
    for case in cases['cases']:
        for requirement in case.get('required_sources') or []:
            hints = requirement.get('document_id_contains') or []
            if requirement.get('document_sha256') or all(len(h) == 64 for h in hints):
                continue
            shas, by = resolve(hints, docs)
            if shas:
                requirement['document_sha256'] = shas
            resolution.append(dict(case=case['id'], hints=hints, resolved=shas, by_hint=by))
    version = 2
    for case in cases['cases']:
        if case['id'] in args.expect_clarify:
            # Owner decision (CHG-0464): the clarification is the expected outcome; facts that
            # only an answer can carry are dropped, forbidden facts are kept.
            case.update(expected_decision='clarify', required_facts=[], required_patterns=[], required_sources=[],
                        min_claims=0, owner_decision=args.owner_note)
            version = 3
    cases.update(version=version, derived_from=dict(file=args.cases.name, sha256=hashlib.sha256(raw).hexdigest()),
                 catalogue_sha256=hashlib.sha256(args.catalogue.read_bytes()).hexdigest(), resolution=resolution,
                 note='P02b CHG-0464: name hints resolved to source SHA-256 via corpus metadata; earlier versions unchanged.')
    args.out.write_text(json.dumps(cases, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    unresolved = [r for r in resolution if not r['resolved']]
    print(f'{len(resolution)} requirement(s) resolved by hint, {len(unresolved)} unresolved')
    for r in resolution:
        print(r['case'], r['hints'], '->', [s[:8] for s in r['resolved']], 'by', r['by_hint'])


if __name__ == '__main__':
    main()
