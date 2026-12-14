"""Read the frozen RT08 ranking evidence and evaluate the bounded live pilot."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import re

from maintidoc.retrieval_evaluation import percentile


MAPPING = 'rt08-f64b-20261213T000214846778Z'
RANKINGS = 'rt08-f66-reranking-20261213T012534068961Z'
INDEX_ARCHIVE = 'context-integration-20261211T013916773353Z/backup/metadata.json'
INDEX_ARCHIVE_SHA256 = 'dcd5316d4e5f4aba1432c23615269b9d821bc3928d802c341f8af970055e9b71'


def archived_index_models(evidence):
    payload = (evidence / INDEX_ARCHIVE).read_bytes()
    if sha256(payload).hexdigest() != INDEX_ARCHIVE_SHA256:
        raise ValueError('Archived index manifest checksum mismatch')
    return json.loads(payload)['s2_index_runs'][0]['manifest']['models']['models']


def verified_mapping(evidence):
    root = evidence / MAPPING
    metadata = json.loads((root / 'summary.json').read_bytes())
    rows = {}
    for name in ('corpus', 'questions'):
        raw = (root / (name + '.jsonl')).read_bytes()
        if sha256(raw).hexdigest() != metadata[name + '_sha256']:
            raise ValueError('RT08 mapping checksum mismatch')
        items = [json.loads(line) for line in raw.splitlines()]
        rows[name] = {row['id']: row for row in items}
        if len(items) != len(rows[name]):
            raise ValueError('RT08 mapping has duplicate IDs')
    for question in rows['questions'].values():
        if not question['positive_ids'] or any(
            rows['corpus'][item]['source_sha256'] != question['source_sha256']
            for item in question['positive_ids']
        ):
            raise ValueError('RT08 evidence source mismatch')
    return rows['corpus'], rows['questions']


def replay_archives(evidence):
    """Recount the historical results from actual ranks and frozen positive IDs."""
    corpus, questions = verified_mapping(evidence)
    ranking = evidence / RANKINGS / 'rankings.jsonl'
    raw = ranking.read_bytes()
    accepted_methods = {'R0_hybrid', 'R3_top10'}
    seen = {method: set() for method in accepted_methods}
    counts = defaultdict(Counter)
    missed = []
    for line in raw.splitlines():
        row = json.loads(line)
        method = row['method']
        if method not in accepted_methods:
            continue
        q = questions[row['id']]
        if q['id'] in seen[method]:
            raise ValueError('Duplicate RT08 ranking')
        seen[method].add(q['id'])
        positives = set(q['positive_ids'])
        if any(item not in corpus for item in row['ids']):
            raise ValueError('Unknown RT08 ranked chunk')
        rank = next((position for position, item in enumerate(row['ids'], 1) if item in positives), None)
        if row['rank'] != rank:
            raise ValueError('Archived RT08 rank mismatch')
        for group in ('all', q['question_type']):
            counts[method, group].update(n=1, hit_at_1=int(rank == 1),
                                         hit_at_5=int(rank is not None and rank <= 5),
                                         hit_at_20=int(rank is not None and rank <= 20))
        if method == 'R3_top10' and (rank is None or rank > 5):
            missed.append(dict(id=q['id'], family=q['family'], evidence_source=q['source'],
                               question_language=q['question_language'], rank=rank, split=q['split']))
    if any(ids != questions.keys() for ids in seen.values()):
        raise ValueError('Incomplete RT08 ranking coverage')
    return dict(scope='Retrospective RT08 replay. No active Qdrant, model inference or answer scoring.',
                corpus_passages=len(corpus), questions=len(questions), ranking_sha256=sha256(raw).hexdigest(),
                methods={method: {group: values for (key, group), values in counts.items() if key == method}
                         for method in sorted(accepted_methods)}, candidate_hit_at_5_misses=missed)


def replay_rerank_depths(evidence):
    """Compare archived general-query scores on the same ordered RRF pool."""
    from maintidoc.assistant.candidate_ranking import rerank_prefix

    corpus, questions = verified_mapping(evidence)
    directory = evidence / RANKINGS
    rankings = [row for row in map(json.loads, (directory / 'rankings.jsonl').read_bytes().splitlines())
                if row['method'] == 'R2_rrf' and questions[row['id']]['question_type'] == 'general']
    scores = {row['id']: row['scores'] for row in
              map(json.loads, (directory / 'scores.jsonl').read_bytes().splitlines())}
    if len(rankings) != len(scores) or {row['id'] for row in rankings} != scores.keys():
        raise ValueError('Incomplete depth comparison')
    summaries = {depth: Counter() for depth in (0, 5, 10, 20)}
    for row in rankings:
        positives = set(questions[row['id']]['positive_ids'])
        ordered = row['ids']
        texts = {cid: corpus[cid]['context'] for cid in ordered[:20]}
        by_text = {text: scores[row['id']][cid] for cid, text in texts.items()}
        for depth, summary in summaries.items():
            ids = rerank_prefix(ordered, texts, lambda batch: [by_text[text] for text in batch], limit=depth) if depth else ordered
            rank = next((position for position, cid in enumerate(ids, 1) if cid in positives), None)
            summary.update(questions=1, hit_at_1=int(rank == 1), hit_at_5=int(rank is not None and rank <= 5),
                           hit_at_20=int(rank is not None and rank <= 20))
    return {'scope': 'Archived general-query RRF pools and scores. No depth-specific inference or answer timings.',
            'depths': {depth: dict(summary) for depth, summary in summaries.items()}}


def exclusive_timing(trace, *, root_operation='request.documentary'):
    """Partition the application wall interval into non-overlapping spans."""
    stages = trace["stages"]
    roots = [stage for stage in stages if stage["operation"] == root_operation]
    if len(roots) != 1 or trace["dropped"]:
        return None
    root = roots[0]
    begin = root["start_ms"]
    end = begin + root["elapsed_ms"]
    intervals = []
    for stage in stages:
        start = max(begin, stage["start_ms"])
        stop = min(end, stage["start_ms"] + stage["elapsed_ms"])
        if start < stop:
            intervals.append((start, stop, stage["operation"]))
    edges = sorted({begin, end, *(edge for start, stop, _ in intervals for edge in (start, stop))})
    totals = {}
    for left, right in zip(edges, edges[1:]):
        covering = [item for item in intervals if item[0] <= left and item[1] >= right]
        shortest = min(covering, key=lambda item: item[1] - item[0], default=(0, 0, "unattributed"))
        # Distinct concurrent branches at this instant share one wall interval.
        start, stop, operation = shortest
        if any(begin > start or end < stop for begin, end, _ in covering):
            operation = "concurrent_spans"
        totals[operation] = totals.get(operation, 0) + right - left
    return {"application_ms": root["elapsed_ms"], "exclusive_ms": totals}


def traceable(citation):
    checksum = citation.get('source_sha256')
    page = citation.get('page')
    element = citation.get('element_id')
    return bool(isinstance(checksum, str) and re.fullmatch(r'[0-9a-f]{64}', checksum)
                and type(page) is int and page > 0 and isinstance(element, str) and element.strip()
                and citation.get('quote_matches_retrieved_passage') is True)


def application_metrics(rows):
    """Automated proxies only. Include incomplete trials in the denominator."""
    positive = [row for row in rows if row.get('expected_answer', True)]
    completed = [row for row in rows if row.get('status') == 'COMPLETE']
    correct = [row for row in positive if row['status'] == 'COMPLETE' and row['expected_decision_met']
               and row['fact_anchors_found'] and all(row['fact_anchors_found'])]
    claims = [citation for row in completed for citation in row.get('citations', [])]
    cited = sum(bool(row.get('expected_page_cited')) for row in correct)
    negatives = [row for row in rows if not row.get('expected_answer', True)]
    return dict(trials=len(rows), completed=len(completed),
                positive_trials=len(positive), decision_and_fact_matches=len(correct),
                positive_trials_with_expected_page=cited,
                claims=len(claims), traceable_claims=sum(traceable(claim) for claim in claims),
                negative_trials=len(negatives),
                safe_negative_trials=sum(bool(row.get('expected_decision_met') and row.get('safe_non_answer'))
                                         for row in negatives),
                latency_pilot=latency_pilot(rows), human_semantic_review='PENDING')


def latency_pilot(rows):
    """Report each cohort with its failure denominator and evaluation scope."""
    results = {}
    for key, predicate, percentile_rank, threshold in (
        ('official_simple_cold', lambda row: row.get('category') == 'text' and row.get('temperature') == 'cold', .95, 30),
        ('official_simple_warm', lambda row: row.get('category') == 'text' and row.get('temperature') == 'warm', .95, 30),
        ('sprint_warm_text', lambda row: row.get('mode') == 'text_only' and row.get('temperature') == 'warm', None, 10),
    ):
        cohort = [row for row in rows if predicate(row)]
        samples = [row['wall_seconds'] for row in cohort if row.get('status') == 'COMPLETE'
                   and type(row.get('wall_seconds')) in (int, float)
                   and math.isfinite(row['wall_seconds']) and row['wall_seconds'] >= 0]
        statistic = percentile(samples, percentile_rank) if percentile_rank and samples else max(samples, default=None)
        results[key] = dict(planned=len(cohort), measured=len(samples), missing_or_failed=len(cohort) - len(samples),
                            statistic='p95' if percentile_rank else 'max', seconds=statistic,
                            proposed_threshold_seconds=threshold,
                            pilot_observed_under_threshold=bool(
                                samples and len(samples) == len(cohort) and statistic < threshold),
                            representative_qualification='PENDING')
    return results


def benchmark_metrics(run_directory):
    path = Path(run_directory) / 'application-trials.json'
    if not path.is_file():
        return None
    raw = path.read_bytes()
    rows = json.loads(raw)
    metrics = application_metrics(rows)
    metrics['semantic_review_packet'] = {
        'trial_file': str(path),
        'trial_file_sha256': sha256(raw).hexdigest(),
        'status': 'PENDING',
        'trials': [
            dict(row=number, case=row['case'], temperature=row.get('temperature'),
                 mode=row.get('mode'), execution_status=row['status'],
                 answer_correctness='PENDING' if row['status'] == 'COMPLETE' else 'UNAVAILABLE',
                 unsupported_technical_instructions='PENDING' if row['status'] == 'COMPLETE' else 'UNAVAILABLE',
                 citations=[
                     dict(claim=position, source_sha256=citation.get('source_sha256'),
                          page=citation.get('page'), element_id=citation.get('element_id'),
                          machine_traceable=traceable(citation), semantic_support='PENDING')
                     for position, citation in enumerate(row.get('citations', []), 1)
                 ])
            for number, row in enumerate(rows, 1)
        ],
    }
    return metrics
