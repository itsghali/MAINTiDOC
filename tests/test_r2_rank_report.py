"""R2 step 1: rank report over the opt-in rank trace (no model calls)."""
import hashlib
import json
import sys
from pathlib import Path

from maintidoc.assistant.corpus import _capture_recovery_ranks, _ranking_summary
from maintidoc.observability import track_passages

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts/phase7/recovery'))
import r2_rank_report  # noqa: E402

GOLD = 'a' * 64
OTHER = 'b' * 64
QUESTION = 'Que signifie le voyant orange ?'
MANIFEST = {'cases': [{'id': 'orange', 'question': QUESTION,
                       'gold': [{'source_sha256': GOLD[:8], 'pages': [5]}]}]}


def payload(sha, page, n):
    return {'text': f'body {sha[0]}{page}-{n}', 'source_sha256': sha, 'page': page,
            'document_id': f'doc-{sha[0]}', 'version': '1', 'generation_id': 'g',
            'index_id': f'i-{sha[0]}', 'element_id': f'{sha[0]}{page}-{n}'}


def traced(monkeypatch, tmp_path, *, packed_gold):
    lines = []
    app = type('App', (), {'_quality_diagnostic': staticmethod(
        lambda stage, **data: lines.append(json.dumps(dict(stage=stage, **data))))})()
    own = [payload(GOLD, 1, 0), payload(GOLD, 1, 1), payload(GOLD, 2, 0), payload(GOLD, 5, 0)]
    other = [payload(OTHER, p, 0) for p in range(1, 5)]
    merged = [x for pair in zip(own, other) for x in pair]

    @_capture_recovery_ranks
    def prepare(app, sources, result, question):
        track_passages('fusion.per_index', own)
        track_passages('fusion.per_index', other)
        track_passages('fusion.corpus', merged)
        track_passages('rerank.input', merged[:4])
        track_passages('rerank.output', merged, scores=[0.9, 0.5, 0.4, 0.1] + [None] * 4)
        track_passages('context.packed', [own[3]] if packed_gold else [own[0]])
        return dict(evidence=[], execution=dict(
            candidate_count=8, candidate_rerank_depth=4, candidate_route='fallback',
            rerank=dict(inference_api_seconds=1.5, model_loading_seconds=0.0, worker_reused=True),
            timings=dict(retrieval_seconds=0.3), note='must not leak')), []

    monkeypatch.setenv('MAINTIDOC_QUALITY_DIAGNOSTICS_FILE', str(tmp_path / 'q.jsonl'))
    monkeypatch.setenv('MAINTIDOC_RECOVERY_RANK_TRACE', '1')
    prepare(app, [], {}, QUESTION)
    return lines


def test_report_locates_gold_along_the_path(monkeypatch, tmp_path):
    lines = traced(monkeypatch, tmp_path, packed_gold=False)
    result = r2_rank_report.report(lines, MANIFEST)
    row, = result['rows']
    assert row['manuals'] == 2
    assert row['own_manual_rank'] == 4
    assert row['own_manual_chunks_ahead'] == 3 and row['own_manual_distinct_pages_ahead'] == 2
    assert row['merged_rank'] == 7 and row['merged_distinct_pages_ahead'] == 5
    assert row['rerank_depth'] == 4 and not row['in_rerank_input']
    assert row['rerank_output_rank'] == 7 and row['in_prompt'] is False
    assert row['rerank_seconds'] == 1.5 and row['candidate_count'] == 8
    assert result['gold_in_prompt'] == 0 and result['missing_cases'] == []
    assert 'orange' in r2_rank_report.markdown(result)


def test_report_counts_gold_in_prompt_and_untraced_cases(monkeypatch, tmp_path):
    lines = traced(monkeypatch, tmp_path, packed_gold=True)
    manifest = {'cases': MANIFEST['cases'] + [
        {'id': 'raid', 'question': 'RAID ?', 'gold': [{'source_sha256': OTHER, 'pages': [2]}]}]}
    result = r2_rank_report.report(lines + ['', '{"stage": "generate"}'], manifest)
    assert result['gold_in_prompt'] == 1 and result['missing_cases'] == ['raid']


def test_generic_report_uses_generic_fusion_without_simulating_ordinary_rrf(monkeypatch, tmp_path):
    lines = traced(monkeypatch, tmp_path, packed_gold=False)
    entry = json.loads(lines[0])
    next(stage for stage in entry['stages'] if stage['stage'] == 'fusion.corpus')['stage'] = 'fusion.generic'
    row, = r2_rank_report.report([json.dumps(entry)], MANIFEST)['rows']
    assert row['merged_rank'] == 7
    assert row['merged_size'] == 8
    assert row['sim_merged_rank_no_dedupe'] is None
    assert row['sim_merged_rank_page_dedupe'] is None


def test_trace_and_report_carry_no_text(monkeypatch, tmp_path):
    lines = traced(monkeypatch, tmp_path, packed_gold=True)
    blob = '\n'.join(lines)
    for raw in (QUESTION, 'body ', 'doc-a', 'must not leak'):
        assert raw not in blob
    entry = json.loads(lines[0])
    assert entry['question_sha256'] == hashlib.sha256(QUESTION.encode()).hexdigest()
    assert entry['ranking']['rerank'] == {'inference_api_seconds': 1.5, 'model_loading_seconds': 0.0}
    report_blob = json.dumps(r2_rank_report.report(lines, MANIFEST))
    assert QUESTION not in report_blob and 'body ' not in report_blob


def test_ranking_summary_tolerates_unexpected_output():
    assert _ranking_summary(None) == {} and _ranking_summary(({'execution': 3}, [])) == {}


def test_short_prefix_rejected():
    bad = {'cases': [{'id': 'x', 'question': 'q', 'gold': [{'source_sha256': 'abc', 'pages': [1]}]}]}
    entry = json.dumps(dict(stage='retrieval_ranks', question_sha256=hashlib.sha256(b'q').hexdigest(),
                            stages=[]))
    try:
        r2_rank_report.report([entry], bad)
    except ValueError:
        return
    raise AssertionError('short prefix accepted')
