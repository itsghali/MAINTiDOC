"""P02b (CHG-0466): light in-turn revision check (owner decision) keeps every refusal.

The full corpus authorization keeps running when sources are opened, inside
retrieval and twice at the end of a job; these tests cover the light check that
replaces the in-graph brackets: any change of catalogue, job, index, policy
revision or groups between two steps is refused.
"""
from contextlib import contextmanager, nullcontext
from types import SimpleNamespace

import pytest

from maintidoc.assistant import corpus
from maintidoc.ingestion.model import IngestionError

SHA_A, SHA_B = 'a' * 64, 'b' * 64


class Index:
    def __init__(self, state, sha):
        self.state, self.sha = state, sha
        self.ingestion = SimpleNamespace(database=SimpleNamespace(read_transaction=self.read_transaction))
        self.queries = 0

    @contextmanager
    def read_transaction(self):
        yield

    def _active(self, subject, index_id):
        self.queries += 1
        current = self.state[self.sha]
        if current.get('revoked'):
            raise IngestionError('ACCESS_DENIED')
        return dict(policy_revision=current['revision']), SimpleNamespace(groups=frozenset(current['groups']))


class App:
    SUBJECT = 'TEST_ONLY'

    def __init__(self):
        self.state_by_sha = {SHA_A: dict(revision=3, groups={'g'}, index='ia', generation='ga'),
                             SHA_B: dict(revision=1, groups={'g'}, index='ib', generation='gb')}
        self.catalog = [dict(sha256=SHA_A), dict(sha256=SHA_B)]
        self.indexes = {s: Index(self.state_by_sha, s) for s in self.state_by_sha}

    def documents(self):
        return list(self.catalog)

    def state(self, document):
        s = self.state_by_sha[document['sha256']]
        return dict(status='INDEXED', index_id=s['index'], generation_id=s['generation'])

    def service(self, document):
        return self.indexes[document['sha256']]


def result_for(app):
    return dict(source_sha256=corpus.CORPUS_SHA, evidence=[dict(source_sha256=SHA_A)],
                corpus_sources=[dict(source_sha256=s, index_id=v['index'], generation_id=v['generation'],
                                     policy_revision=v['revision'], groups=sorted(v['groups']))
                                for s, v in app.state_by_sha.items()])


@pytest.fixture(autouse=True)
def _no_phase(monkeypatch):
    monkeypatch.setattr('maintidoc.security.documents.authorization_phase', lambda app: nullcontext())


def test_unchanged_authority_passes_with_one_query_per_source():
    app = App()
    assert corpus.revision_check(app, result_for(app)) is True
    assert [i.queries for i in app.indexes.values()] == [1, 1]


@pytest.mark.parametrize('change', [
    lambda app: app.state_by_sha[SHA_B].update(revision=2),          # policy changed (ACL edit)
    lambda app: app.state_by_sha[SHA_A].update(groups={'other'}),     # groups changed
    lambda app: app.state_by_sha[SHA_A].update(revoked=True),         # live query refuses
    lambda app: app.state_by_sha[SHA_B].update(index='ib2'),          # new active index
    lambda app: app.catalog.pop(),                                    # source removed
])
def test_any_authority_change_between_steps_is_refused(change):
    app = App()
    result = result_for(app)
    change(app)
    with pytest.raises(IngestionError) as error:
        corpus.revision_check(app, result)
    assert error.value.code == 'ACCESS_DENIED'


def test_packet_from_an_unsearched_source_is_refused():
    app = App()
    result = result_for(app)
    result['evidence'] = [dict(source_sha256='c' * 64)]
    with pytest.raises(IngestionError) as error:
        corpus.revision_check(app, result)
    assert error.value.code == 'CONSISTENCY_FAILED'


def test_flag_disables_the_light_check(monkeypatch):
    monkeypatch.setenv('MAINTIDOC_COALESCE_REAUTHORIZATION', '0')
    assert corpus.coalesce_reauthorization_enabled() is False
    monkeypatch.delenv('MAINTIDOC_COALESCE_REAUTHORIZATION')
    assert corpus.coalesce_reauthorization_enabled() is True


def test_end_of_job_full_checks_are_not_coalesced():
    """Source guard: the two end-of-job checks call app.authorize_result directly."""
    from pathlib import Path
    source = Path(corpus.__file__).with_name('live_workflow.py').read_text(encoding='utf-8')
    tail = source[source.index("with span('request.finalize'):"):]
    assert tail.count('app.authorize_result(document,result,index)') == 2
    assert 'revision_check' not in tail
