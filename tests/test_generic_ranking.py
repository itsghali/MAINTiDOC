"""Synthetic unit tests for a generic candidate, not product-specific fixtures."""
from types import SimpleNamespace
import pytest

from maintidoc.assistant.generic_ranking import plan
from maintidoc.assistant.corpus import rank_candidate_corpus
from maintidoc.ingestion.model import IngestionError


def corpus_fixture(groups):
    candidates, retrieved, owners = [], [], {}
    for n, rows in enumerate(groups):
        source = dict(job=dict(index_id=str(n)), profile=dict(title=f'random-{n}.pdf'))
        records = [SimpleNamespace(id=f'{n}-{i}', payload={'text':text})
                   for i,(text,score) in enumerate(rows)]
        dense = sorted(zip(records, rows), key=lambda pair:-pair[1][1])
        trace = dict(candidate=dict(
            dense_ranked=[dict(id=r.id,score=row[1]) for r,row in dense],
            channels=dict(hybrid=[r.id for r,_ in dense])))
        retrieved.append((source,dict(candidates=records,trace=trace)))
        candidates.extend(records)
        owners.update({r.id:source for r in records})
    return candidates,retrieved,owners


def test_ranking_uses_passage_content_and_not_filenames():
    args=corpus_fixture([
        [('Equipment identification GX-42.',0.71),('Service schedule every month.',0.35)],
        [('GX-42 operating pressure limit: 12 bar.',0.89),('Warranty is one year.',0.20)],
    ])
    query='GX-42 operating pressure limit'
    ordered,depth,reason=plan(query,*args)
    assert ordered[0]=='1-0' and depth==0
    assert reason=='independent_heads_full_coverage'
    for source,_ in args[1]:
        source['profile']={'title':'Completely unrelated file.pdf','description':query}
    assert plan(query,*args)==(ordered,depth,reason)
    assert set(ordered)==set(args[2])


def test_ambiguity_and_procedure_keep_neural_ranking():
    args=corpus_fixture([
        [('Pump maximum operating pressure is 12 bar.',0.90)],
        [('Pump maximum operating pressure is 18 bar.',0.89)],
    ])
    ordered,depth,reason=plan('pump maximum operating pressure',*args)
    assert depth==2 and reason=='complex_or_competing_or_weak_evidence'
    assert set(ordered)==set(args[2])
    args=corpus_fixture([[('How to replace a cartridge: steps 1, 2, 3.',0.91)],
                         [('Other information.',0.40)]])
    assert plan('how to replace a cartridge',*args)[1]>0


def test_cross_language_dense_leader_preserved_without_lexical_overlap():
    args=corpus_fixture([[('Maximum permitted duration: 3 hours.',0.90)],
                         [('Manuel technique.',0.30)]])
    ordered,depth,reason=plan('Quelle est la durée autorisée ?',*args)
    assert ordered[0]=='0-0' and depth==2
    assert reason=='insufficient_independent_signals'


def test_invalid_channel_identity_is_refused():
    args=corpus_fixture([[('Some evidence.',0.91)]])
    args[1][0][1]['trace']['candidate']['dense_ranked'][0]['id']='foreign'
    with pytest.raises(IngestionError,match='CONSISTENCY_FAILED'):
        plan('some evidence',*args)


def test_generic_neural_call_uses_original_passage_not_filename(tmp_path):
    args=corpus_fixture([[('first source passage',0.8),('second source passage',0.7)]])
    candidates,retrieved,owners=args
    calls=[]
    def worker(index,folder,phase,**kwargs):
        calls.append(kwargs)
        return dict(scores=[float(n) for n in range(len(kwargs['texts']))],execution={})
    app=SimpleNamespace(CANDIDATE_GENERIC_RANKING=True,worker=worker)
    execution={}
    result=rank_candidate_corpus(app,None,tmp_path,'compare the source passages',
        candidates,['fake filename prefix']*2,retrieved,owners,execution)
    assert len(calls)==1
    assert set(calls[0]['texts'])=={r.payload['text'] for r in candidates}
    assert set(r.id for r,_ in result)==set(owners)
    assert execution['candidate_route']=='generic'
    assert execution['candidate_rerank_depth']==2
    assert [(r.id, score) for r, score in result] == [('0-1', 1.0), ('0-0', 0.0)]


def test_unscored_tail_needs_exact_support_and_competing_scored_source_survives():
    from maintidoc.assistant.context import choose_generic_text
    from maintidoc.assistant.query_intent import understand

    def record(eid, document, page, text):
        return SimpleNamespace(id=eid, payload=dict(element_id=eid, document_id=document, version="v",
            generation_id=document, page=page, element_type="paragraph", text=text))

    first = record("a", "doc-a", 1, "The normal operating pressure is 5 bar.")
    other = record("b", "doc-b", 3, "The operating pressure is limited to 6 bar.")
    unrelated = record("c", "doc-c", 1, "This is a lubrication schedule.")
    exact = record("d", "doc-c", 2, "RX-27 operating pressure limit is 8 bar.")
    query = "Compare operating pressure for RX-27"
    ranked = [(first, .91), (other, .87), (unrelated, None), (exact, None)]
    assert choose_generic_text(ranked, query, understand(query), 5) == [
        (first, .91), (exact, None), (other, .87)]
    assert choose_generic_text([(first, None), (unrelated, None)],
                                "What pressure?", understand("What pressure?"), 3) == [(first, None)]


def test_structured_table_matches_rows_and_keeps_only_its_own_header():
    from maintidoc.assistant.context import matching_table_group

    def row(eid, number, cells, parent="table"):
        return dict(element_id=eid, document_id="doc", version="v", generation_id="g", page=2,
                    element_type="paragraph", table_series_id="series", table_parent_id=parent,
                    table_row=number, text=" | ".join(cells), cells=cells,
                    table_header=["Part", "Condition", "Limit"])
    head = row("header", 1, ["Part", "Condition", "Limit"])
    anchor = row("a", 2, ["GX-42", "Standby", "3 bar"])
    rows = [head, anchor, row("b", 3, ["GX-42", "Active", "7 bar"]),
            row("c", 4, ["GX-56", "Standby", "6 bar"]),
            row("foreign", 5, ["GX-42", "Standby", "9 bar"], "other-panel")]
    assert matching_table_group(SimpleNamespace(payload=anchor), lambda: rows, "GX-42 limits") == ["header", "a", "b"]


def test_linked_steps_keep_broken_continuation_and_cross_page_order():
    from maintidoc.assistant.context import linked_procedure_ids

    rows = [
        ("warning", 1, "Warning: disconnect the test fixture first."),
        ("step-a", 1, "1. Check the support. 2."),
        ("step-b", 1, "Measure the clearance in mm."),
        ("step-c", 2, "3. Record the result."),
        ("heading", 2, "Reference values"),
    ]
    records = [dict(element_id=eid, document_id="doc", version="v", generation_id="g",
                    page=page, reading_order=i, element_type="paragraph", text=text,
                    previous_element_id=rows[i-1][0] if i else None,
                    next_element_id=rows[i+1][0] if i+1 < len(rows) else None,
                    chunk_kind="heading" if eid == "heading" else "body")
               for i, (eid, page, text) in enumerate(rows)]
    assert linked_procedure_ids(SimpleNamespace(payload=records[3]), lambda: records) == [
        "warning", "step-a", "step-b", "step-c"]


def test_procedure_title_can_disambiguate_nearly_tied_ranked_heads():
    from maintidoc.assistant.context import procedure_anchor_order

    general = SimpleNamespace(payload={"text": "General workflow", "section_anchor": {"text": "General workflow"}})
    specific = SimpleNamespace(payload={"text": "Check the connector", "section_anchor": {"text": "Perte de pression"}})
    assert procedure_anchor_order([(general, .014), (specific, .013)], "Procedure for pressure loss", ()) == [
        (specific, .013), (general, .014)]


def test_query_preserves_reference_spelling_separately_from_quantities():
    from maintidoc.assistant.query_intent import identifier_matches, understand

    parsed = understand("Compare les modèles GX-42 et Hx-27/B pour une pression de 6 bar.")
    assert parsed.kind == "comparison"
    assert parsed.identifiers == ("GX-42", "Hx-27/B")
    assert parsed.quantities == ("6 bar",)
    assert identifier_matches("Table GX-421 et HX-27/B", parsed.identifiers) == {"Hx-27/B"}


@pytest.mark.parametrize('memory_limit', [True, False])
def test_only_reranker_memory_limit_preserves_verified_fusion(tmp_path, memory_limit):
    from maintidoc.assistant.worker import RerankerMemoryLimit

    candidates, retrieved, owners = corpus_fixture([
        [('Item pressure limit 8 bar.', 0.93)],
        [('Item pressure limit 9 bar.', 0.91)],
    ])
    error = RerankerMemoryLimit() if memory_limit else IngestionError('ENCODING_FAILED')

    def worker(*args, **kwargs):
        raise error

    app = SimpleNamespace(CANDIDATE_GENERIC_RANKING=True, worker=worker)
    execution = {}
    args = (app, None, tmp_path, 'Compare item pressure limits', candidates, [], retrieved, owners, execution)
    if not memory_limit:
        with pytest.raises(IngestionError, match='ENCODING_FAILED'):
            rank_candidate_corpus(*args)
        return
    result = rank_candidate_corpus(*args)
    assert [record.id for record, _ in result] == ['0-0', '1-0']
    assert execution['candidate_rerank_fallback'] == 'reranker_memory_limit'
    assert execution['candidate_rerank_depth'] == 0


def test_long_table_retains_a_complete_matching_row_as_verbatim_evidence():
    from maintidoc.assistant.context_packing import evidence_excerpt
    from maintidoc.assistant.generic_ranking import terms

    text = 'Controller | Nominal current (A)\n' + 'Other controller | 2\n' * 32 + 'DZ-7 | 4 A\nOther controller | 2'
    excerpt = evidence_excerpt(text, 90, terms('nominal current for DZ-7'), table=True)
    assert 'DZ-7 | 4 A' in excerpt
    assert excerpt in text and len(excerpt) <= 90
    assert {'dz-7', '7'} <= terms('DZ-7')


@pytest.mark.parametrize("table", [True, False])
def test_excerpt_preserves_relevant_terms_inside_unbroken_long_span(table):
    from maintidoc.assistant.context_packing import evidence_excerpt
    from maintidoc.assistant.generic_ranking import terms

    relevant = "Module RX-714 nominal current is 6.2 A under the alternate load"
    text = "Inspect the enclosure at scheduled intervals " * 12 + relevant
    text += " Keep the technical log with the equipment" * 4
    excerpt = evidence_excerpt(text, 140, terms("RX-714 nominal current"), table=table)
    assert relevant in excerpt
    assert excerpt in text and len(excerpt) <= 140


def _split_rows():
    scope = dict(document_id='manual-a', version='v1', generation_id='gen-a', page=2,
                 element_type='paragraph', source_char_start=0)
    texts = ['Setting\nIdentifier\nMinimum\nMaximum',
             'Idle\nR-1\n3 bar\n8 bar', 'Active\nR-2\n5 bar\n13 bar',
             'Standby\nR-3\n4 bar\n9 bar']
    return [dict(scope, element_id=f'row-{i}', text=t, bbox=[20, 40+18*i, 260, 52+18*i])
            for i, t in enumerate(texts)]


@pytest.mark.parametrize('anchor_index, question, expected', [
    (1, 'What is the pressure interval for R-1?', ['row-0','row-1']),
    (0, 'Compare Idle and Active maximum pressure', ['row-0','row-1','row-2']),
    (2, 'Compare Idle and Active maximum pressure', ['row-0','row-1','row-2']),
])
def test_split_table_preserves_header_and_matching_rows(anchor_index, question, expected):
    from maintidoc.assistant.context import split_table_context
    rows = _split_rows()
    anchor = SimpleNamespace(payload=rows[anchor_index])
    assert split_table_context(anchor, rows, question) == expected


@pytest.mark.parametrize('change', ['other_source', 'other_page', 'distant', 'no_header', 'no_geometry', 'no_query_overlap'])
def test_split_table_does_not_invent_associations(change):
    from maintidoc.assistant.context import split_table_context
    rows = _split_rows()
    question = 'Compare Idle and Active maximum pressure'
    if change == 'other_source':
        rows[2]['document_id'] = 'manual-b'
        rows.pop()
    elif change == 'other_page':
        rows[2]['page'] = 3
        rows.pop()
    elif change == 'distant':
        rows[2]['bbox'] = [20, 900, 260, 912]
        rows.pop()
    elif change == 'no_header':
        rows.pop(0)
    elif change == 'no_geometry':
        rows[0].pop('bbox')
    else:
        question = 'Where is the serial label?'
    assert split_table_context(SimpleNamespace(payload=rows[0]), rows, question) == []


def test_generic_choose_text_demotes_section_banners_and_prefers_ocr_visual_pages():
    from maintidoc.assistant.corpus import choose_text
    from maintidoc.assistant.a3_quality import documentary_visual_order

    def rec(eid, page, etype, text):
        return SimpleNamespace(
            id=eid,
            payload=dict(
                element_id=eid, document_id='doc-1', version='v1',
                generation_id='gen-1', index_id='idx-1', page=page,
                element_type=etype, text=text,
            ),
        )

    ranked = [
        (rec('b1', 2, 'paragraph', 'System X | Power'), 0.9),
        (rec('b2', 1, 'paragraph', 'System X | Overview'), 0.8),
        (rec('f1', 1, 'paragraph', 'The indicator stays steady during validation.'), 0.7),
        (rec('f2', 1, 'paragraph', 'The register state selects the active branch.'), 0.6),
        (rec('o1', 3, 'ocr_text', 'System X diagram'), 0.5),
    ]
    chosen = choose_text(ranked, pages=3, generic=True)
    assert [r.id for r, _ in chosen[:3]] == ['f1', 'o1', 'f2']

    seeds = [({'job': {'index_id': 'idx-1'}}, rec('v1', 1, 'page', '')),
             ({'job': {'index_id': 'idx-1'}}, rec('v3', 3, 'page', ''))]
    ordered = documentary_visual_order(chosen, seeds)
    assert ordered[0][0].id == 'v3'
    assert ordered[1][0].id == 'v1'

    # When no OCR pages exist in chosen, document relevance order across indexes takes precedence
    # over raw CLIP seed similarity while preserving visual rank within each document.
    native_only = [(rec('f1', 1, 'paragraph', 'Text one.'), 0.8), (rec('f2', 3, 'paragraph', 'Text three.'), 0.7)]
    assert [r.id for r, _ in documentary_visual_order(native_only, seeds)[:2]] == ['v1', 'v3']
    doc2 = SimpleNamespace(
        id='v2-p2',
        payload=dict(element_id='v2-p2', document_id='doc-2', version='v1', generation_id='gen-2',
                     index_id='idx-2', page=2, element_type='page', text=''),
    )
    doc2_text = SimpleNamespace(
        id='f2-p2',
        payload=dict(element_id='f2-p2', document_id='doc-2', version='v1', generation_id='gen-2',
                     index_id='idx-2', page=2, element_type='paragraph', text='Doc 2 panel text.'),
    )
    cross_doc_seeds = [({'job': {'index_id': 'idx-1'}}, rec('v1', 1, 'page', '')), ({'job': {'index_id': 'idx-2'}}, doc2)]
    cross_doc_chosen = [(doc2_text, 0.9), (rec('f1', 1, 'paragraph', 'Text one.'), 0.7)]
    assert [r.id for r, _ in documentary_visual_order(cross_doc_chosen, cross_doc_seeds)[:2]] == ['v2-p2', 'v1']
    two_sources = native_only + [(doc2_text, 0.6)]
    three_figures = seeds + [({'job': {'index_id': 'idx-2'}}, doc2)]
    assert [r.id for r, _ in documentary_visual_order(two_sources, three_figures)[:2]] == ['v1', 'v3']
    assert [r.id for r, _ in documentary_visual_order(
        two_sources, three_figures, compare_sources=True
    )[:2]] == ['v1', 'v2-p2']

    unlinked_seeds = [({'job': {'index_id': 'idx-other'}}, rec('u1', 57, 'page', ''))]
    ocr_chosen = [(rec('o2', 2, 'ocr_text', 'SCAN: JNT-PA-09'), 0.9)]
    assert documentary_visual_order(ocr_chosen, unlinked_seeds)[0][0].id == 'o2'

    from maintidoc.assistant.a3_quality import photo_page_text_ids
    from maintidoc.indexing.model import modality
    elements = [
        dict(document_id='doc-1', version='v1', generation_id='gen-1', page=15, element_type='paragraph',
             element_id='p15-p1', text='15'),
        dict(document_id='doc-1', version='v1', generation_id='gen-1', page=15, element_type='paragraph',
             element_id='p15-p2', text='MODEL 7600 UNIT'),
        dict(document_id='doc-1', version='v1', generation_id='gen-1', page=15, element_type='paragraph',
             element_id='p15-p3', text='Very long maintenance paragraph ' * 15),
        dict(document_id='doc-1', version='v1', generation_id='gen-1', page=15, element_type='paragraph',
             element_id='p15-p4', text='Another long assembly paragraph ' * 15),
    ]
    ids = photo_page_text_ids(elements, rec('v15', 15, 'page', ''), 'Quel modele ?', modality, limit=2)
    assert 'p15-p2' in ids and len(ids) == 2


