"""P02b (CHG-0469): carry a P02 verdict over only to a byte-identical answer.

For each turn of a new run, a P02 verdict (same case id) is reused when the
decision, clarification, every claim (statement, source id, quote) and the text
and page of every cited evidence item are identical; the verdict judged exactly
that content. Every other turn is listed for a fresh review. Writes a verdict
file in the ``p02_fill_reviews.py`` format with a ``provenance`` map
(``reused:<P02 run>`` or ``pending``); pending entries are omitted, never guessed.

    python scripts/phase7/recovery/p02b_reuse_reviews.py --new <run-dir> --old <p02-run-dir> <p02-verdicts.json> --out <verdicts.json>
"""
import argparse
import json
from pathlib import Path


def fingerprint(turn):
    evidence = {e.get('id'): e for e in turn.get('evidence') or []}
    claims = [(c.get('statement'), c.get('source_id'), c.get('quote'),
               (evidence.get(c.get('source_id')) or {}).get('text'), (evidence.get(c.get('source_id')) or {}).get('page'),
               (evidence.get(c.get('source_id')) or {}).get('document_id')) for c in turn.get('claims') or []]
    return json.dumps([turn.get('decision'), turn.get('clarification') or '', claims], ensure_ascii=False, sort_keys=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--new', type=Path, required=True)
    parser.add_argument('--old', nargs=2, action='append', metavar=('RUN_DIR', 'VERDICTS'), required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    known = {}
    for run, verdict_path in args.old:
        capture = json.loads((Path(run) / 'browser-capture.json').read_text(encoding='utf-8'))
        verdicts = json.loads(Path(verdict_path).read_text(encoding='utf-8'))
        for turn in capture['turns']:
            for section in ('answers', 'nonanswers'):
                if turn['case_id'] in verdicts.get(section, {}):
                    known[(turn['case_id'], fingerprint(turn))] = (section, verdicts[section][turn['case_id']], Path(run).name)
    capture = json.loads((args.new / 'browser-capture.json').read_text(encoding='utf-8'))
    out = dict(reviewer='Claude Opus 5.5 AI agent (P02 verdicts reused for byte-identical answers; P02b session for new ones); '
                        'independent of the answering model; NOT a human review',
               reviewer_type='independent_external', answers={}, nonanswers={}, provenance={})
    pending = []
    for turn in capture['turns']:
        hit = known.get((turn['case_id'], fingerprint(turn)))
        if hit:
            section, verdict, run = hit
            out[section][turn['case_id']] = verdict
            out['provenance'][turn['case_id']] = f'reused:{run}'
        else:
            out['provenance'][turn['case_id']] = 'pending'
            pending.append(turn['case_id'])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(dict(turns=len(capture['turns']), reused=len(capture['turns']) - len(pending), pending=pending),
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
