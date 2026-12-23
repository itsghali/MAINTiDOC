"""P02c (CHG-0476): mixed-equipment answers in the final P02c runs (read-only, no GPU, no store).

For every turn with claims, the equipment units of the cited sources are computed with the same
``EquipmentRegistry`` as the live gate, from profiles rebuilt from the source PDFs
(``p02b_equipment_replay.profile``). A "mixed" answer cites more than one unit whose equipment
is not named in the question. Output: ``data/phase7/s2/p02c/equipment-check.json``.
"""
import glob
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'src'), str(Path(__file__).resolve().parent)]
from maintidoc.assistant.equipment_consistency import EquipmentRegistry, named_units  # noqa: E402
from p02b_equipment_replay import find_pdfs, snapshots  # noqa: E402

RUNS = sorted(os.path.basename(p) for p in glob.glob(str(ROOT / 'data/phase7/s2/recovery/p02c-*'))
              if os.path.exists(os.path.join(p, 'summary.json')))
caps = {r: json.loads((ROOT / 'data/phase7/s2/recovery' / r / 'browser-capture.json').read_text(encoding='utf-8'))
        for r in RUNS}
shas = {e['document_id'].removeprefix('ui-') for c in caps.values() for t in c['turns'] for e in t.get('evidence') or []}
pdfs = find_pdfs(shas)
registry = EquipmentRegistry.from_snapshots(snapshots(sorted(shas), pdfs))
rows, answered = [], 0
for run, cap in caps.items():
    for turn in cap['turns']:
        claims = turn.get('claims') or []
        if not claims:
            continue
        answered += 1
        ev = {e['id']: e['document_id'].removeprefix('ui-') for e in turn.get('evidence') or []}
        units = {registry.unit_of(ev[c['source_id']]) for c in claims if c.get('source_id') in ev}
        if len(units) > 1 and not units <= named_units(turn['question'], registry):
            rows.append(dict(run=run, case=turn['case_id'], decision=turn.get('decision'),
                             units=sorted(u[:8] for u in units)))
out = dict(runs=len(RUNS), turns_with_claims=answered, sources=len(shas), profiles_found=len(pdfs),
           mixed_answers=len(rows), cases=rows)
(ROOT / 'data/phase7/s2/p02c/equipment-check.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
print(json.dumps({k: v for k, v in out.items() if k != 'cases'}), rows)
