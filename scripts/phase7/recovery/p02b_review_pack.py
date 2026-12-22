"""P02b (CHG-0465): human review pack (HTML + CSV) with EMPTY verdict columns.

Rows: every turn of the corpus-B owner set run (12 core questions) plus a seeded
random sample of qualification turns (default 20, seed recorded) drawn from the
listed qualification runs. Each row shows the question, the reference answer of
the frozen case (if any), decision, clarification, every claim with its quote,
the cited source page rendered from the local source PDF (PNG) and the captured
evidence excerpt. Verdict columns are left empty for the owner; the tool never
fills them. Read-only on run evidence; writes only under --out.

    python scripts/phase7/recovery/p02b_review_pack.py --core <run-dir> --core-cases <cases.json>
        --qual <run-dir> <cases.json> [--qual ...] --seed 20261223 --sample 20 --out <dir>
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(__file__).resolve().parent)]

VERDICT_COLUMNS = ['verdict_answer_correct (oui/non/partiel)', 'verdict_citations_ok (oui/non)', 'reviewer_comment']


def load_run(run_dir, cases_path):
    capture = json.loads((run_dir / 'browser-capture.json').read_text(encoding='utf-8-sig'))
    cases = {c['id']: c for c in json.loads(Path(cases_path).read_text(encoding='utf-8'))['cases']}
    return [dict(turn=t, case=cases.get(t['case_id'], {}), run=run_dir.name) for t in capture['turns']]


def render(pdfs, sha, page, out_dir, cache):
    key = (sha, page)
    if key in cache:
        return cache[key]
    path = pdfs.get(sha)
    if not path:
        cache[key] = None
        return None
    import pymupdf
    doc = pymupdf.open(path)
    if not 1 <= page <= len(doc):
        cache[key] = None
        return None
    name = f'{sha[:12]}-p{page}.png'
    target = out_dir / 'pages' / name
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        doc[page - 1].get_pixmap(dpi=90).save(str(target))
    cache[key] = f'pages/{name}'
    return cache[key]


def rows_for(items, pdfs, out_dir, cache, group):
    rows = []
    for item in items:
        turn, case = item['turn'], item['case']
        evidence = {e.get('id'): e for e in turn.get('evidence') or []}
        ref = case.get('reference') or {}
        claims = []
        for index, claim in enumerate(turn.get('claims') or []):
            ev = evidence.get(claim.get('source_id'), {})
            sha = str(ev.get('document_id') or '').removeprefix('ui-')
            claims.append(dict(index=index + 1, statement=claim.get('statement', ''), source_id=claim.get('source_id'),
                               quote=claim.get('quote', ''), document=sha[:12], page=ev.get('page'),
                               excerpt=ev.get('text', ''), render=render(pdfs, sha, int(ev.get('page') or 0), out_dir, cache)
                               if sha and ev.get('page') else None))
        rows.append(dict(group=group, run=item['run'], case=turn['case_id'], question=turn.get('question', ''),
                         expected_decision=case.get('expected_decision'), reference=ref.get('expected_answer') or '',
                         decision=turn.get('decision'), clarification=turn.get('clarification') or '',
                         state=turn.get('state'), error=turn.get('error'), wall_s=turn.get('wall_s'),
                         answer_sha256=hashlib.sha256(json.dumps(dict(decision=turn.get('decision'),
                                                                      claims=turn.get('claims') or [],
                                                                      clarification=turn.get('clarification') or ''),
                                                                 ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
                         claims=claims))
    return rows


def write(rows, meta, out_dir):
    with open(out_dir / 'review-sheet.csv', 'w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.writer(handle, delimiter=';')
        writer.writerow(['group', 'run', 'case', 'question', 'reference_answer', 'expected_decision', 'decision',
                         'clarification', 'claim_no', 'statement', 'quote', 'document_sha12', 'page', 'page_render',
                         'answer_sha256', *VERDICT_COLUMNS])
        for r in rows:
            for c in r['claims'] or [dict(index='', statement='', quote='', document='', page='', render='')]:
                writer.writerow([r['group'], r['run'], r['case'], r['question'], r['reference'], r['expected_decision'],
                                 r['decision'], r['clarification'], c['index'], c['statement'], c['quote'], c['document'],
                                 c['page'], c.get('render') or '', r['answer_sha256'], '', '', ''])
    e = html.escape
    parts = [f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>MAINTiDOC P02b — fiche de revue humaine</title>
<style>body{{font:14px system-ui,sans-serif;margin:24px;max-width:1200px}}table{{border-collapse:collapse;width:100%;margin:8px 0 28px}}
td,th{{border:1px solid #bbb;padding:6px;vertical-align:top}}th{{background:#f0f0f0;text-align:left}}img{{max-width:420px;border:1px solid #ccc}}
.q{{font-weight:600}}.meta{{color:#555;font-size:12px}}.verdict{{background:#fffbe6;min-width:160px}}</style></head><body>
<h1>MAINTiDOC P02b — fiche de revue humaine</h1>
<p class="meta">Généré {e(meta['generated_utc'])}. Échantillon qualification : graine <b>{meta['seed']}</b>, n = {meta['sample']} tirés parmi {meta['qual_population']} tours.
Les colonnes de verdict sont vides : à remplir par le propriétaire. Images de page : rendu du PDF source local (90 dpi).
Données et tickets fictifs ; aucune revue IA n’est reprise ici.</p>"""]
    for r in rows:
        parts.append(f"<h2>{e(r['group'])} — {e(r['case'])}</h2><p class='meta'>run {e(r['run'])} · état {e(str(r['state']))} · "
                     f"{e(str(r['wall_s']))} s · empreinte réponse {e(r['answer_sha256'][:16])}…</p>"
                     f"<p class='q'>{e(r['question'])}</p><p><b>Décision :</b> {e(str(r['decision']))} "
                     f"(attendue : {e(str(r['expected_decision']))})</p>")
        if r['reference']:
            parts.append(f"<p><b>Réponse de référence (cas gelé) :</b> {e(r['reference'])}</p>")
        if r['clarification']:
            parts.append(f"<p><b>Clarification :</b> {e(r['clarification'])}</p>")
        parts.append('<table><tr><th>#</th><th>Affirmation</th><th>Citation</th><th>Extrait capturé</th><th>Page citée</th>'
                     '<th class="verdict">Citation OK ? (oui/non)</th></tr>')
        for c in r['claims']:
            image = f"<img src='{e(c['render'])}' alt='page {c['page']}'>" if c.get('render') else 'rendu indisponible'
            parts.append(f"<tr><td>{c['index']}</td><td>{e(c['statement'])}</td><td>{e(c['quote'])}</td>"
                         f"<td>{e(c['excerpt'])}</td><td>{e(c['document'])} p.{e(str(c['page']))}<br>{image}</td>"
                         f"<td class='verdict'></td></tr>")
        if not r['claims']:
            parts.append("<tr><td colspan='5'>Aucune affirmation (non-réponse).</td><td class='verdict'></td></tr>")
        parts.append("</table><p><b>Réponse correcte ? (oui / non / partiel) :</b> ______ &nbsp; <b>Commentaire :</b> "
                     "______________________________</p>")
    parts.append('</body></html>')
    (out_dir / 'review-sheet.html').write_text('\n'.join(parts), encoding='utf-8')


def main():
    from datetime import datetime, timezone
    from p02b_equipment_replay import find_pdfs
    parser = argparse.ArgumentParser()
    parser.add_argument('--core', type=Path, required=True)
    parser.add_argument('--core-cases', type=Path, required=True)
    parser.add_argument('--qual', nargs=2, action='append', metavar=('RUN_DIR', 'CASES'), default=[])
    parser.add_argument('--seed', type=int, required=True)
    parser.add_argument('--sample', type=int, default=20)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    core = load_run(args.core, args.core_cases)
    population = [item for run, cases in args.qual for item in load_run(Path(run), cases)]
    population.sort(key=lambda i: (i['run'], i['turn']['case_id']))
    sample = random.Random(args.seed).sample(population, min(args.sample, len(population)))
    wanted = {str(e.get('document_id') or '').removeprefix('ui-') for item in core + sample
              for e in item['turn'].get('evidence') or []} - {''}
    pdfs = find_pdfs(wanted)
    args.out.mkdir(parents=True, exist_ok=True)
    cache = {}
    rows = rows_for(core, pdfs, args.out, cache, 'Questions cœur (corpus B)') + \
        rows_for(sample, pdfs, args.out, cache, 'Échantillon qualification')
    meta = dict(schema='p02b-human-review-pack-v1', generated_utc=datetime.now(timezone.utc).isoformat(), seed=args.seed,
                sample=len(sample), qual_population=len(population), core_run=args.core.name,
                qual_runs=[Path(r).name for r, _ in args.qual], sampled=[(i['run'], i['turn']['case_id']) for i in sample],
                verdicts='EMPTY — to be filled by the owner; not an AI review')
    write(rows, meta, args.out)
    (args.out / 'pack-meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: meta[k] for k in ('seed', 'sample', 'qual_population', 'core_run')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
