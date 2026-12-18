"""Page-scoped element reads keep authorization and do not change banner selection (CHG-0327)."""
from types import SimpleNamespace

import pytest

from maintidoc.ingestion.model import IngestionError
from maintidoc.ingestion.service import IngestionService

ELEMENTS = [
    dict(page=1, element_id='p1-paragraph-1', element_type='paragraph', text='MODEL-X'),
    dict(page=1, element_id='p1-paragraph-2', element_type='paragraph', text='Supply voltage is 24 V.'),
    dict(page=2, element_id='p2-paragraph-1', element_type='paragraph', text='MODEL-X'),
    dict(page=3, element_id='p3-paragraph-1', element_type='paragraph', text='Alarm table follows.'),
]


class Database:
    def __init__(self):
        self.reads = []
        self.authorizations = 0

    def authorized(self, generation, groups):
        self.authorizations += 1
        if 'g' not in groups:
            raise IngestionError('ACCESS_DENIED')
        return dict(policy_revision=3, status='EXTRACTED', manifest={})

    def elements(self, generation, *, element_ids=None, pages=None):
        self.reads.append(dict(element_ids=element_ids, pages=pages))
        return [e for e in ELEMENTS
                if (pages is None or e['page'] in pages)
                and (element_ids is None or e['element_id'] in element_ids)]


def service(groups=frozenset({'g'})):
    value = object.__new__(IngestionService)
    value.database = Database()
    value.principal = lambda subject: SimpleNamespace(groups=groups)
    return value


def test_page_scoped_report_reads_only_requested_pages_with_same_authorization():
    ing = service()
    full = ing.report('reader', 'gen')['elements']
    scoped = ing.report('reader', 'gen', pages=[3, 1, 1])['elements']
    assert scoped == [e for e in full if e['page'] in {1, 3}]
    assert ing.database.reads[-1] == dict(element_ids=None, pages=[1, 3])
    assert ing.database.authorizations == 4  # before and after each read


@pytest.mark.parametrize('pages', [[], [0], ['1'], [1.0]])
def test_invalid_page_filter_is_refused_before_any_read(pages):
    ing = service()
    with pytest.raises(IngestionError, match='INVALID_REQUEST'):
        ing.report('reader', 'gen', pages=pages)
    assert ing.database.reads == [] and ing.database.authorizations == 0


def test_page_scoped_report_is_still_denied_without_group():
    ing = service(groups=frozenset({'other'}))
    with pytest.raises(IngestionError, match='ACCESS_DENIED'):
        ing.report('reader', 'gen', pages=[1])
    assert ing.database.reads == []


def test_banners_from_page_scoped_read_match_full_report():
    from maintidoc.assistant import corpus

    ing = service()
    source = dict(index=SimpleNamespace(ingestion=ing), job=dict(index_id='idx', generation_id='gen'))
    candidate = SimpleNamespace(id='c1', payload=dict(ELEMENTS[1], index_id='idx'))
    owners = {'c1': source}
    scoped = corpus._page_banners_for([candidate], owners, {}, subject='reader')
    assert ing.database.reads[-1]['pages'] == [1]
    full = corpus._page_banners_for([candidate], owners, {'idx': list(ELEMENTS)}, subject='reader')
    assert scoped == full
