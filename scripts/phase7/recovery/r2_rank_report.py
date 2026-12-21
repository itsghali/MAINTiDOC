"""R2: where does each gold page sit along the ranking path?

Reads `retrieval_ranks` entries written with MAINTIDOC_RECOVERY_RANK_TRACE=1
(see corpus._capture_recovery_ranks) and a gold manifest:

    {"cases": [{"id": "raid", "question": "...",
                "gold": [{"source_sha256": "<full hash or >= 8-char prefix>", "pages": [2]}]}]}

Questions are matched by UTF-8 SHA-256 only. The report holds case IDs, ranks,
counts and timings: no question or passage text. Ranks are 1-based; None means
the gold page was absent from that stage.

    python scripts/phase7/recovery/r2_rank_report.py --trace quality-r1b.jsonl \
        --manifest cases.json [--out report.json] [--markdown]
"""
import argparse
import hashlib
import json
from pathlib import Path


def _gold_matcher(gold):
    rules = []
    for item in gold:
        sha = str(item['source_sha256']).lower()
        if len(sha) < 8:
            raise ValueError('source_sha256 prefix must have at least 8 characters')
        pages = {int(p) for p in item['pages']}
        if not pages:
            raise ValueError('gold pages must not be empty')
        rules.append((sha, pages))

    def is_gold(hit):
        source = str(hit.get('source_sha256') or '').lower()
        return any(source.startswith(sha) and hit.get('page') in pages for sha, pages in rules)

    def is_gold_source(hit):
        source = str(hit.get('source_sha256') or '').lower()
        return any(source.startswith(sha) for sha, _ in rules)
    return is_gold, is_gold_source


def _page(hit):
    return (hit.get('source_sha256'), hit.get('page'))


def _best(hits, is_gold):
    """Best (lowest) gold rank and the distinct pages/chunks ranked above it."""
    ordered = sorted(hits, key=lambda h: h['rank'])
    for position, hit in enumerate(ordered, 1):
        if is_gold(hit):
            ahead = ordered[:position - 1]
            return dict(rank=position, chunks_ahead=len(ahead),
                        distinct_pages_ahead=len({_page(h) for h in ahead}))
    return dict(rank=None, chunks_ahead=None, distinct_pages_ahead=None)


def _simulate_merge(per_index, is_gold, *, page_dedupe, constant=60):
    """Replay the cross-manual RRF merge from traced per-manual lists.

    Mirrors corpus.rank_candidate_corpus (equal weights, k=60) and
    candidate_ranking.page_first_order. The real merge breaks score ties by
    point ID, which the trace does not carry, so this returns the (best, worst)
    rank the gold page can take within its tie group. The channel shortlist is
    not modeled: treat it as a prediction, and check that merged_rank falls
    inside sim_merged_rank_no_dedupe.
    """
    scores = {}
    for stage in per_index:
        hits = sorted(stage['hits'], key=lambda h: h['rank'])
        if page_dedupe:
            firsts, repeats, seen = [], [], set()
            for hit in hits:
                key = _page(hit) if hit.get('page') is not None else (hit.get('passage_ref'),)
                (repeats if key in seen else firsts).append(hit)
                seen.add(key)
            hits = firsts + repeats
        for rank, hit in enumerate(hits, 1):
            ref = hit.get('passage_ref') or f"{_page(hit)}:{hit['rank']}"
            if ref not in scores:
                scores[ref] = [0.0, hit]
            scores[ref][0] += 1 / (constant + rank)
    gold = [score for score, hit in scores.values() if is_gold(hit)]
    if not gold:
        return None
    best = max(gold)
    higher = sum(1 for score, _ in scores.values() if score > best + 1e-12)
    tied = sum(1 for score, _ in scores.values() if abs(score - best) <= 1e-12)
    return [higher + 1, higher + tied]


def analyze(entry, case):
    is_gold, is_gold_source = _gold_matcher(case['gold'])
    by_name = {}
    per_index = []
    for stage in entry.get('stages', []):
        if stage['stage'] == 'fusion.per_index':
            per_index.append(stage)
        else:
            by_name.setdefault(stage['stage'], stage)
    own = [s for s in per_index if any(is_gold_source(h) for h in s['hits'])]
    own_best = min((_best(s['hits'], is_gold) for s in own),
                   key=lambda r: (r['rank'] is None, r['rank'] or 0),
                   default=dict(rank=None, chunks_ahead=None, distinct_pages_ahead=None))
    ranking = entry.get('ranking', {})
    depth = ranking.get('candidate_rerank_depth')

    def rank_in(name):
        stage = by_name.get(name)
        return None if stage is None else _best(stage['hits'], is_gold)['rank']

    merge_stage = by_name.get('fusion.corpus') or by_name.get('fusion.generic')
    merged = _best(merge_stage['hits'], is_gold) if merge_stage else None
    ordinary = 'fusion.corpus' in by_name
    shortlist = rank_in('fusion.channel_shortlist')
    rerank_input = rank_in('rerank.input')
    rerank = ranking.get('rerank', {})
    return dict(
        case=case['id'],
        manuals=len(per_index),
        own_manual_rank=own_best['rank'],
        own_manual_chunks_ahead=own_best['chunks_ahead'],
        own_manual_distinct_pages_ahead=own_best['distinct_pages_ahead'],
        merged_rank=merged and merged['rank'],
        merged_distinct_pages_ahead=merged and merged['distinct_pages_ahead'],
        merged_size=len(merge_stage['hits']) if merge_stage else None,
        shortlist_rank=shortlist if 'fusion.channel_shortlist' in by_name else (merged and merged['rank']),
        rerank_depth=depth,
        rerank_input_rank=rerank_input,
        in_rerank_input=rerank_input is not None,
        rerank_output_rank=rank_in('rerank.output'),
        selected=rank_in('context.selected') is not None,
        in_prompt=rank_in('context.packed') is not None,
        candidate_count=ranking.get('candidate_count'),
        rerank_seconds=rerank.get('inference_api_seconds', rerank.get('seconds')),
        rerank_pairs=rerank.get('pairs', rerank.get('pair_count')),
        dropped_stages=entry.get('dropped_stages', 0),
        truncated_stages=sorted(s['stage'] for s in entry.get('stages', []) if s.get('dropped')),
        sim_merged_rank_no_dedupe=_simulate_merge(per_index, is_gold, page_dedupe=False) if ordinary else None,
        sim_merged_rank_page_dedupe=_simulate_merge(per_index, is_gold, page_dedupe=True) if ordinary else None,
    )


def report(trace_lines, manifest):
    cases = {hashlib.sha256(c['question'].encode('utf-8')).hexdigest(): c for c in manifest['cases']}
    rows, seen = [], {}
    for line in trace_lines:
        line = line.strip()
        if not line:
            continue
        entry = json.loads(line)
        if entry.get('stage') != 'retrieval_ranks':
            continue
        case = cases.get(entry.get('question_sha256'))
        if case is None:
            continue
        row = analyze(entry, case)
        seen[case['id']] = seen.get(case['id'], 0) + 1
        row['occurrence'] = seen[case['id']]
        rows.append(row)
    missing = sorted(c['id'] for c in manifest['cases'] if c['id'] not in seen)
    return dict(schema='r2-rank-report-v1', rows=rows, missing_cases=missing,
                gold_in_prompt=sum(r['in_prompt'] for r in rows), traced=len(rows))


COLUMNS = ('case', 'occurrence', 'own_manual_rank', 'own_manual_distinct_pages_ahead', 'merged_rank',
           'merged_distinct_pages_ahead', 'shortlist_rank', 'rerank_depth', 'rerank_input_rank',
           'rerank_output_rank', 'in_prompt', 'rerank_seconds')
SIMULATION_COLUMNS = ('case', 'occurrence', 'merged_rank', 'sim_merged_rank_no_dedupe',
                      'sim_merged_rank_page_dedupe', 'rerank_depth')


def _cell(value):
    if value is None:
        return '—'
    if isinstance(value, float):
        return f'{value:.2f}'
    if isinstance(value, list):
        return str(value[0]) if value[0] == value[1] else f'{value[0]}–{value[1]}'
    return str(value)


def _table(rows, columns):
    head = '| ' + ' | '.join(columns) + ' |\n|' + '---|' * len(columns) + '\n'
    return head + ''.join('| ' + ' | '.join(_cell(r[c]) for c in columns) + ' |\n' for r in rows)


def markdown(result, *, simulation=False):
    if simulation:
        return _table(result['rows'], SIMULATION_COLUMNS)
    body = _table(result['rows'], COLUMNS)
    tail = f"\nGold page in prompt: {result['gold_in_prompt']}/{result['traced']} traced"
    if result['missing_cases']:
        tail += f"; not traced: {', '.join(result['missing_cases'])}"
    return body + tail + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--trace', required=True, type=Path)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--markdown', action='store_true')
    parser.add_argument('--simulate', action='store_true',
                        help='print the offline page-dedupe merge prediction table')
    args = parser.parse_args(argv)
    result = report(args.trace.read_text(encoding='utf-8').splitlines(),
                    json.loads(args.manifest.read_text(encoding='utf-8')))
    if args.out:
        args.out.write_text(json.dumps(result, indent=2), encoding='utf-8')
    if args.simulate:
        print(markdown(result, simulation=True))
    else:
        print(markdown(result) if args.markdown else json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
