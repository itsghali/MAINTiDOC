"""R2 step 2: per-manual page dedupe before the cross-manual merge (no model calls)."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from maintidoc.assistant.candidate_ranking import page_first_order
from maintidoc.assistant.corpus import _capture_recovery_ranks, rank_candidate_corpus
from maintidoc.assistant.documentary_profile import resolve_documentary_profile
from maintidoc.observability import track_passages

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts/phase7/recovery'))
import r2_rank_report  # noqa: E402

# Gold manual: three pages of two chunks each lead, the gold page is 7th (as
# observed for the orange alarm). Other manuals: eight distinct pages each.
GOLD_PAGES = [1, 1, 3, 3, 4, 4, 5, 6]
GOLD_ID = 'i0-6'


def _record(iid, j, page):
    return SimpleNamespace(id=f'{iid}-{j}', payload={
        'text': f'passage {iid} {j} page {page}', 'index_id': iid, 'element_id': f'{iid}-{j}',
        'page': page, 'document_id': f'doc-{iid}', 'version': '1', 'generation_id': 'g',
        'source_sha256': (iid[-1] * 64)})


def _pool():
    records, owners, retrieved = [], {}, []
    for i in range(4):
        iid = f'i{i}'
        pages = GOLD_PAGES if i == 0 else list(range(1, 9))
        local = [_record(iid, j, p) for j, p in enumerate(pages)]
        source = {'job': {'index_id': iid}, 'profile': {}}
        for record in local:
            owners[str(record.id)] = source
        records.extend(local)
        retrieved.append((source, {'candidates': local}))
    return records, owners, retrieved


def _rank(page_dedupe, depth=20):
    records, owners, retrieved = _pool()
    batches = []

    def worker(*args, texts, **kwargs):
        batches.append(list(texts))
        return {'execution': {'inference_api_seconds': 0.1}, 'scores': [0.0] * len(texts)}

    execution = {}
    ranked = rank_candidate_corpus(
        SimpleNamespace(worker=worker, CANDIDATE_RERANK_DEPTH=depth), None, None,
        'Que signifie le voyant orange ?', records, [r.payload['text'] for r in records],
        retrieved, owners, execution, page_dedupe=page_dedupe)
    return [str(r.id) for r, _ in ranked], batches, execution, records


def test_page_first_order_moves_repeats_behind_and_drops_nothing():
    records, _, _ = _pool()
    by_id = {str(r.id): r for r in records}
    ids = [f'i0-{j}' for j in range(len(GOLD_PAGES))]
    ordered = page_first_order(ids, by_id)
    assert ordered == ['i0-0', 'i0-2', 'i0-4', 'i0-6', 'i0-7', 'i0-1', 'i0-3', 'i0-5']
    assert sorted(ordered) == sorted(ids)
    pageless = SimpleNamespace(id='x', payload={'index_id': 'i0'})
    assert page_first_order(['x', 'i0-0'], {'x': pageless, 'i0-0': by_id['i0-0']}) == ['x', 'i0-0']


def test_gold_page_enters_rerank_window_only_with_dedupe():
    base_ids, base_batches, base_exec, records = _rank(False)
    text = {str(r.id): r.payload['text'] for r in records}
    assert text[GOLD_ID] not in base_batches[0]
    assert 'r2_page_dedupe' not in base_exec
    ids, batches, execution, _ = _rank(True)
    assert text[GOLD_ID] in batches[0] and len(batches[0]) == 20
    assert execution['r2_page_dedupe'] == 'per_manual'
    # Reordered only: the full authorized pool is still returned.
    assert sorted(ids) == sorted(base_ids) == sorted(text)


def test_flag_off_is_identical_to_default():
    records, owners, retrieved = _pool()
    worker = lambda *a, texts, **k: {'execution': {}, 'scores': [0.0] * len(texts)}

    def run(**kwargs):
        return [str(r.id) for r, _ in rank_candidate_corpus(
            SimpleNamespace(worker=worker, CANDIDATE_RERANK_DEPTH=20), None, None, 'q', records,
            [r.payload['text'] for r in records], retrieved, owners, {}, **kwargs)]
    assert run() == run(page_dedupe=False)


def test_profile_fingerprint_changes_only_when_flag_set(tmp_path):
    base = {'MAINTIDOC_DOCUMENTARY_PROFILE': 'interactive', 'MAINTIDOC_MODEL_ROOT': str(tmp_path)}
    default = resolve_documentary_profile(dict(base))
    on = resolve_documentary_profile(dict(base, MAINTIDOC_R2_PAGE_DEDUPE='1'))
    off = resolve_documentary_profile(dict(base, MAINTIDOC_R2_PAGE_DEDUPE='0'))
    assert 'MAINTIDOC_R2_PAGE_DEDUPE' not in dict(default.values)
    assert dict(on.values)['MAINTIDOC_R2_PAGE_DEDUPE'] == '1'
    assert len({default.fingerprint, on.fingerprint, off.fingerprint}) == 3
    with pytest.raises(ValueError):
        resolve_documentary_profile(dict(base, MAINTIDOC_R2_PAGE_DEDUPE='yes'))


def test_simulator_reproduces_merge_and_predicts_dedupe(monkeypatch, tmp_path):
    records, _, _ = _pool()
    lines = []
    app = SimpleNamespace(_quality_diagnostic=lambda stage, **data: lines.append(
        json.dumps(dict(stage=stage, **data))))
    question = 'Que signifie le voyant orange ?'
    ids, _, _, _ = _rank(False)
    by_id = {str(r.id): r for r in records}

    @_capture_recovery_ranks
    def prepare(app, sources, result, question):
        for i in range(4):
            track_passages('fusion.per_index', [r.payload for r in records if r.payload['index_id'] == f'i{i}'])
        track_passages('fusion.corpus', [by_id[cid].payload for cid in ids])
        return {'execution': {}}, []

    monkeypatch.setenv('MAINTIDOC_QUALITY_DIAGNOSTICS_FILE', str(tmp_path / 'q.jsonl'))
    monkeypatch.setenv('MAINTIDOC_RECOVERY_RANK_TRACE', '1')
    prepare(app, [], {}, question)
    manifest = {'cases': [{'id': 'orange', 'question': question,
                           'gold': [{'source_sha256': '0' * 8, 'pages': [5]}]}]}
    row, = r2_rank_report.report(lines, manifest)['rows']
    assert row['own_manual_rank'] == 7
    lo, hi = row['sim_merged_rank_no_dedupe']
    assert lo <= row['merged_rank'] <= hi and lo > 20
    deduped, _, _, _ = _rank(True)
    lo, hi = row['sim_merged_rank_page_dedupe']
    assert lo <= deduped.index(GOLD_ID) + 1 <= hi <= 20
    assert 'sim_merged_rank_page_dedupe' in r2_rank_report.markdown(
        r2_rank_report.report(lines, manifest), simulation=True)
