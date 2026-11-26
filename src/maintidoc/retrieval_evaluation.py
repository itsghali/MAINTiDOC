"""Deterministic, network-free evaluation of canonical chunk rankings."""
import hashlib
import json
import math
from pathlib import Path
from statistics import mean


def ranking_metrics(ranking, relevance):
    if (not isinstance(ranking, list) or any(not isinstance(x, str) or not x for x in ranking)
            or not isinstance(relevance, dict)
            or any(not isinstance(k, str) or type(v) is not int or v not in (0, 1, 2)
                   for k, v in relevance.items())):
        raise ValueError('INVALID_QRELS_OR_RANKING')
    # Stable deduplication. IDs must already include document/version/generation.
    ranked = list(dict.fromkeys(ranking))
    positives = {key for key, grade in relevance.items() if grade > 0}
    if not positives:
        return dict(recall5=None, ndcg5=None, mrr=None, mrr5=None)
    first = next((n for n, key in enumerate(ranked, 1) if key in positives), None)
    dcg = sum((2 ** relevance.get(key, 0)-1)/math.log2(n+1)
              for n, key in enumerate(ranked[:5], 1))
    ideal = sum((2 ** grade-1)/math.log2(n+1)
                for n, grade in enumerate(sorted(relevance.values(), reverse=True)[:5], 1))
    return dict(recall5=len(set(ranked[:5]) & positives)/len(positives), ndcg5=dcg/ideal,
                mrr=1/first if first else 0.0,
                mrr5=1/first if first and first <= 5 else 0.0)


def percentile(values, probability):
    if not values:
        return None
    values = sorted(values)
    return values[max(0, math.ceil(probability*len(values))-1)]


def evaluate(dataset, predictions):
    """Require one result per case, including failures; never drop failures silently."""
    ids = [case['id'] for case in dataset]
    if len(set(ids)) != len(ids) or set(ids) != set(predictions):
        raise ValueError('DATASET_PREDICTIONS_MISMATCH')
    families = {}
    rows = []
    for case in dataset:
        meta = case['metadata']
        # Prevent document-family/translation leakage between dev and control.
        family, split = meta['family'], meta['split']
        if family in families and families[family] != split:
            raise ValueError('DATASET_SPLIT_LEAKAGE')
        families[family] = split
        result = predictions[case['id']]
        latency = result['latency_ms']
        if type(latency) not in (int, float) or not math.isfinite(latency) or latency < 0:
            raise ValueError('INVALID_LATENCY')
        status = result.get('status', 'ok')
        if status not in {'ok', 'error', 'timeout', 'denied'}:
            raise ValueError('INVALID_STATUS')
        if status != 'ok' and result['ranking']:
            raise ValueError('FAILED_RESULT_HAS_RANKING')
        relevance = case['outputs']['relevance']
        metrics = ranking_metrics(result['ranking'], relevance)
        rows.append(dict(id=case['id'], ranking_depth=len(list(dict.fromkeys(result['ranking']))), query_language=case['inputs']['query_language'],
                         document_language=case['inputs']['document_language'], family=family,
                         split=split, latency_ms=latency, status=status, **metrics,
                         no_relevant=not any(relevance.values()),
                         false_positive=not any(relevance.values()) and bool(result['ranking'])))
    def aggregate(selected):
        return dict(n=len(selected), positives=sum(not row['no_relevant'] for row in selected),
                    errors=sum(row['status'] != 'ok' for row in selected),
                    negative_false_positives=sum(row['false_positive'] for row in selected),
                    metrics={key:mean(v) if (v:=[row[key] for row in selected if row[key] is not None]) else None
                             for key in ('recall5','ndcg5','mrr','mrr5')},
                    latency_ms={key:percentile([row['latency_ms'] for row in selected], q)
                                for key,q in [('p50',.5),('p95',.95),('p99',.99)]})
    digest = hashlib.sha256(json.dumps(dataset, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    directions = sorted({row['query_language']+'->'+row['document_language'] for row in rows})
    return dict(dataset_sha256=digest, global_metrics=aggregate(rows),
                directions={direction:aggregate([row for row in rows if
                    row['query_language']+'->'+row['document_language']==direction]) for direction in directions},
                families={family:aggregate([row for row in rows if row['family']==family]) for family in families},
                rows=rows, note='MRR evaluated at supplied ranking depth; synthetic fixtures are not retrieval quality evidence.')


def compare(baseline, candidate):
    if baseline['dataset_sha256'] != candidate['dataset_sha256']:
        raise ValueError('BASELINE_DATASET_MISMATCH')
    return {key:candidate['global_metrics']['metrics'][key]-value if value is not None else None
            for key,value in baseline['global_metrics']['metrics'].items()}


def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, required=True)
    parser.add_argument('--predictions', type=Path, required=True)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args=parser.parse_args()
    dataset=[json.loads(line) for line in args.dataset.read_text(encoding='utf8').splitlines() if line.strip()]
    predictions=json.loads(args.predictions.read_text(encoding='utf8'))
    report=evaluate(dataset,predictions)
    if args.baseline:
        baseline=evaluate(dataset,json.loads(args.baseline.read_text(encoding='utf8')))
        report['baseline_delta']=compare(baseline,report)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


if __name__ == '__main__':
    main()
