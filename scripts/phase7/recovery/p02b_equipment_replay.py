"""P02b (CHG-0461): offline replay of the equipment-consistency gate. No GPU, no store.

The gate runs after the critic on the final verified answer, so applying it to the
saved final answers reproduces its own effect exactly. Inputs (read-only):
  * P02 live captures: ``data/phase7/s2/recovery/p02-*/browser-capture.json``
    (final claims + packed evidence, document ids ``ui-<sha>``) and the bound
    AI-agent verdicts in ``data/phase7/s2/p02/reviews``;
  * R9 replay finals ``data/phase7/s2/p02/r9-replay/flow-p02-qwen-run2.json`` with
    the frozen R9 packets.
Profiles are rebuilt from each source PDF (first two pages, PyMuPDF text blocks,
900 characters, the live ``profile()`` budget). They approximate the live
element segmentation; the live requalification uses the real profiles.

Output: ``data/phase7/s2/p02b/equipment-replay.json``.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'src')]

from maintidoc.assistant.equipment_consistency import EquipmentRegistry, enforce  # noqa: E402

RUNS = {  # run directory -> verdict file (P02 valid runs only; excluded runs stay excluded)
    'p02-corpusb-r1b-live-20261222T204323Z': ('corpusb-r1b-live-verdicts.json', 'corpus_b'),
    'p02-r1b-live-20261222T161141Z': ('r1b-live-verdicts.json', 'qual'),
    'p02-q50-20261222T165007Z': ('q50-verdicts.json', 'qual'),
    'p02-holdout-run3-20261222T184806Z': ('holdout-run3-verdicts.json', 'qual'),
    'p02-xdoc-20261222T194517Z': ('xdoc-verdicts.json', 'qual'),
    'p02-fresh-20261222T202115Z': ('fresh-run2-verdicts.json', 'qual'),
    'p02-photoctl-20261222T201318Z': ('photoctl-verdicts.json', 'qual'),
    'p02-photolive-20261222T201627Z': ('photolive-verdicts.json', 'qual'),
}
CORPUS_B = ['eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391',
            'caec09fa5cadf68924ac1c75194498aaa9329d8c5e5cf1071939b3b50002b3f9',
            '33a6a2999c1d8b0b61dc257675472da4573118c40ad3fc8ad1e95f4757435f94',
            'c370dbd7']  # completed from the found PDFs below


def find_pdfs(wanted):
    found = {}
    for root in ('data/benchmarks', 'data/phase6/s4', 'data/phase7/s2/p02/worktree-data', 'data/phase1', 'data/presentation'):
        for path in glob.glob(str(ROOT / root / '**/*.pdf'), recursive=True):
            if os.path.getsize(path) > 80_000_000:
                continue
            sha = hashlib.sha256(Path(path).read_bytes()).hexdigest()
            if (sha in wanted or any(sha.startswith(w) for w in wanted if len(w) < 64)) and sha not in found:
                found[sha] = path
            if len(found) >= len(wanted):
                return found
    return found


def profile(path):
    import pymupdf
    doc = pymupdf.open(path)
    excerpts, remaining = [], 900
    for page in range(min(2, len(doc))):
        for block in doc[page].get_text('blocks'):
            text = block[4].strip()
            if not text or remaining <= 0:
                continue
            excerpts.append(dict(page=page + 1, element_id='replay', text=text[:remaining]))
            remaining -= len(text[:remaining])
    return dict(excerpts=excerpts)


def snapshots(shas, pdfs):
    return [dict(source_sha256=s, profile=profile(pdfs[s])) for s in shas if s in pdfs]


def replay_capture(run, verdict_file, snaps, registry):
    capture = json.loads((ROOT / 'data/phase7/s2/recovery' / run / 'browser-capture.json').read_text(encoding='utf-8'))
    verdicts = json.loads((ROOT / 'data/phase7/s2/p02/reviews' / verdict_file).read_text(encoding='utf-8'))
    rows = []
    for turn in capture['turns']:
        claims = turn.get('claims') or []
        evidence = [dict(evidence_id=e['id'], source_sha256=e['document_id'].removeprefix('ui-'), text=e.get('text', ''))
                    for e in turn.get('evidence') or []]
        value = dict(decision=turn.get('decision'), claims=claims, observations=[], hypotheses=[],
                     clarification=turn.get('clarification') or '', photo_status='not_provided')
        checked, diag = enforce(turn['question'], value, evidence, snaps)
        verdict = (verdicts.get('answers', {}).get(turn['case_id']) or verdicts.get('nonanswers', {}).get(turn['case_id']))
        units = sorted({registry.unit_of(e['source_sha256'])[:8] for c in claims for e in evidence
                        if e['evidence_id'] == c.get('source_id')})
        rows.append(dict(run=run, case=turn['case_id'], question=turn['question'], decision_before=turn.get('decision'),
                         claims_before=len(claims), claim_units_before=units, outcome=diag.get('outcome'),
                         dropped=diag.get('dropped', []), decision_after=checked['decision'],
                         claims_after=len(checked['claims']), clarification_after=checked['clarification'],
                         reviewer_answer_correct=(verdict or {}).get('answer_correct'),
                         reviewer_rationale=(verdict or {}).get('rationale')))
    return rows


def replay_r9(pdfs):
    packets = json.loads((ROOT / 'data/phase7/s2/recovery/r9-model-comparison/packets.json').read_text(encoding='utf-8'))
    packets = {p['case']: p for p in (packets['packets'] if isinstance(packets, dict) else packets)}
    finals = json.loads((ROOT / 'data/phase7/s2/p02/r9-replay/flow-p02-qwen-run2.json').read_text(encoding='utf-8'))
    shas = sorted({e['source_sha256'] for p in packets.values() for e in p['evidence']})
    snaps = snapshots(shas, pdfs)
    fallback = []
    for sha in shas:
        if sha in pdfs:
            continue
        # No PDF on disk (store object only): profile from its packed page <= 2 chunks (approximation).
        seen, excerpts = set(), []
        for item in sorted((e for p in packets.values() for e in p['evidence']
                            if e['source_sha256'] == sha and e['page'] <= 2 and e.get('text')),
                           key=lambda e: (e['page'], e['element_id'])):
            if item['element_id'] not in seen:
                seen.add(item['element_id'])
                excerpts.append(dict(page=item['page'], element_id=item['element_id'], text=item['text']))
        snaps.append(dict(source_sha256=sha, profile=dict(excerpts=excerpts)))
        fallback.append(sha[:8])
    rows = []
    for row in finals['rows']:
        final = row.get('final')
        packet = packets[row['case']]
        if not final:
            rows.append(dict(case=row['case'], outcome='no_final'))
            continue
        checked, diag = enforce(packet['question'], final, packet['evidence'], snaps)
        rows.append(dict(case=row['case'], question=packet['question'], decision_before=final['decision'],
                         claims_before=len(final['claims']), outcome=diag.get('outcome'), dropped=diag.get('dropped', []),
                         decision_after=checked['decision'], claims_after=len(checked['claims']),
                         changed=checked != final))
    registry = EquipmentRegistry.from_snapshots(snaps)
    return dict(corpus_sources=len(snaps), missing_pdfs=[s[:8] for s in shas if s not in pdfs],
                profile_from_packet_evidence=fallback,
                registry={s['source_sha256'][:8]: dict(unit=registry.unit_of(s['source_sha256'])[:8],
                                                       models=sorted(registry.identity(s['source_sha256'])['display'].values()))
                          for s in snaps}, rows=rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, default=ROOT / 'data/phase7/s2/p02b/equipment-replay.json')
    args = parser.parse_args()
    receipt = json.loads((ROOT / 'data/phase7/s2/p02/qual-store/build-receipt.json').read_text(encoding='utf-8'))
    qual = [d['sha256'] for d in receipt['documents']]
    r9_packets = json.loads((ROOT / 'data/phase7/s2/recovery/r9-model-comparison/packets.json').read_text(encoding='utf-8'))
    r9_shas = {e['source_sha256'] for p in (r9_packets['packets'] if isinstance(r9_packets, dict) else r9_packets)
               for e in p['evidence']}
    pdfs = find_pdfs(set(qual) | set(CORPUS_B) | r9_shas)
    corpus_b = [s for s in pdfs if any(s.startswith(c) for c in CORPUS_B)]
    stores = {'qual': snapshots(qual, pdfs), 'corpus_b': snapshots(corpus_b, pdfs)}
    registries = {k: EquipmentRegistry.from_snapshots(v) for k, v in stores.items()}
    p02 = []
    for run, (verdict_file, store) in RUNS.items():
        p02.extend(replay_capture(run, verdict_file, stores[store], registries[store]))
    answered = [r for r in p02 if r['claims_before']]
    summary = dict(
        p02_turns=len(p02), p02_turns_with_claims=len(answered),
        p02_changed=[dict(run=r['run'], case=r['case'], outcome=r['outcome'], reviewer_correct=r['reviewer_answer_correct'])
                     for r in p02 if r['outcome'] in {'mismatch', 'ambiguous', 'uncovered', 'filtered', 'unnamed'}],
        p02_multi_unit_answers_before=sum(1 for r in answered if len(r['claim_units_before']) > 1),
        p02_reviewer_correct_turns_changed=[r['case'] for r in p02 if r['reviewer_answer_correct'] is True
                                            and r['outcome'] in {'mismatch', 'ambiguous', 'uncovered', 'filtered', 'unnamed'}])
    r9 = replay_r9(pdfs)
    summary['r9_rows'] = len(r9['rows'])
    summary['r9_changed'] = [r['case'] for r in r9['rows'] if r.get('changed')]
    registry_view = {k: {s['source_sha256'][:8]: dict(unit=registries[k].unit_of(s['source_sha256'])[:8],
                                                      models=sorted(registries[k].identity(s['source_sha256'])['display'].values()),
                                                      families=sorted(registries[k].identity(s['source_sha256'])['families']))
                         for s in stores[k]} for k in stores}
    out = dict(schema='p02b-equipment-replay-v1', method=__doc__.strip().splitlines()[0], summary=summary,
               registries=registry_view, p02=p02, r9=r9)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
