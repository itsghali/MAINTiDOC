import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts/phase7/recovery'))
from r2_native_web import finish_comparison  # noqa: E402


def fixture_pair():
    bindings = [('source', 'index', 'generation')]
    document = {'answer': {'decision': 'clarify', 'claims': []}, 'evidence': [], 'budget': {'model': 2}}
    native = {'bindings': bindings, 'policy_revisions': [('source', 1)], 'question': 'Check the limit?',
              'settings': {}, 'retrieval': {}, 'packet': [], 'generation': {}, 'public': document}
    served = {**native}
    browser = {'cases': [{'id': 'check-limit', 'first': 'native', 'question': native['question'],
                          'native': {'session_id': 'local'}, 'web': {**document, 'session_id': 'web'},
                          'browser_visible_ms': 100}]}
    return browser, {'local': native, 'web': served}, bindings


def test_records_completed_pair_and_does_not_assume_deterministic_answers():
    browser, observed, bindings = fixture_pair()
    observed['local']['public'] = {**observed['local']['public'], 'answer': {'decision': 'abstain', 'claims': []}}
    row, = finish_comparison(browser, observed, bindings)
    assert row['settings_match'] and row['ranking_match']
    assert not row['decisions_match']


@pytest.mark.parametrize(('field', 'value', 'message'), [
    ('bindings', [('source', 'index', 'different')], 'Document generation changed'),
    ('policy_revisions', [('source', 2)], 'Authorization policy revision changed'),
    ('question', 'Another question?', 'questions differ'),
])
def test_rejects_unmatched_native_inputs(field, value, message):
    browser, observed, bindings = fixture_pair()
    observed['local'][field] = value
    with pytest.raises(ValueError, match=message):
        finish_comparison(browser, observed, bindings)


def test_rejects_different_browser_publication():
    browser, observed, bindings = fixture_pair()
    browser['cases'][0]['web']['evidence'] = [{'source_sha256': 'outside'}]
    with pytest.raises(ValueError, match='published Web result differs'):
        finish_comparison(browser, observed, bindings)
