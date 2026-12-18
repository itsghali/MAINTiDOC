from types import SimpleNamespace
import pytest

from maintidoc.assistant import diagram_reading
from maintidoc.assistant.a3_quality import (photo_page_seeds, photo_page_text_ids,
    prefer_photo_pages, exact_quote_choices, may_retry_generation, distance_quote_choices,
    distance_range_question, frequency_question, validate_distance_citations, validate_frequency_answer)
from maintidoc.assistant.grounding import normalized, validate_answer
from maintidoc.ingestion.model import IngestionError, digest


def rec(iid, page, eid, text=''):
    return SimpleNamespace(id=iid+eid, payload=dict(index_id=iid, document_id=iid,
        version='v1', generation_id='g'+iid, page=page, element_id=eid, text=text))


def path(iid, records, scores):
    source = {'job': {'index_id': iid}}
    return source, {'visual_records': {r.payload['element_id']: r for r in records},
        'trace': {'visual_branches': {'visual_photo': {'ranked': [dict(id=r.id, score=score)
            for r, score in zip(records, scores)]}}}}


def test_photo_seeds_deduplicate_pages_and_keep_competing_index():
    a, a2, a3 = rec('A', 7, 'fig1'), rec('A', 7, 'fig2'), rec('A', 8, 'fig3')
    b = rec('B', 7, 'fig1')
    seeds = photo_page_seeds([path('A', [a,a2,a3], [.98,.97,.91]),path('B',[b],[.95])])
    assert [r for _,r in seeds] == [a,b,a3]
    text = rec('A',7,'paragraph','A source description')
    other = rec('B',7,'paragraph','A different manual')
    unrelated = rec('C',7,'paragraph','Another manual')
    ranked = [(unrelated,.99),(text,.1),(other,.01)]
    result = prefer_photo_pages(ranked,seeds,3)
    assert [r for r,_ in result] == [text,other,unrelated]


def test_photo_page_text_never_crosses_document_or_page():
    visual=rec('A',7,'figure')
    good=rec('A',7,'ok','The pump model and nominal pressure are documented here.')
    wrong_doc=rec('B',7,'wrong_doc','pump model pump model')
    wrong_page=rec('A',8,'wrong_page','pump model pump model')
    blank=rec('A',7,'blank')
    elements=[r.payload for r in (wrong_doc, wrong_page, blank, good)]
    assert photo_page_text_ids(elements,visual,'pump model',lambda _: 'text') == ['ok']


def test_photo_hit_cannot_cross_authorized_index():
    with pytest.raises(IngestionError,match='CONSISTENCY_FAILED'):
        photo_page_seeds([path('A',[rec('B',1,'f')],[.9])])


def test_diagram_reading_requires_an_exact_unique_retrieved_page():
    from io import BytesIO
    from PIL import Image
    import pymupdf
    from maintidoc.security.documents import encode_photo

    question = "Quelle série est écrite au-dessus de cette vue éclatée ? Lis l'image uniquement."
    assert diagram_reading.requested(question)
    assert not diagram_reading.requested(question + " Quel équipement dois-je démarrer ?")
    with pymupdf.open() as pdf:
        for marking in ('7600', '7500', '7600'):
            page = pdf.new_page(width=100, height=160)
            page.insert_text((12, 15), marking)
        raw = pdf.tobytes()
        photo = pdf[0].get_pixmap(matrix=pymupdf.Matrix(2, 2),
                                   clip=pymupdf.Rect(0, 0, 100, 80)).tobytes('png')

    def read_source(subject, generation):
        assert (subject, generation) == ('assessor', 'g1')
        return raw

    index = SimpleNamespace(_active=lambda subject, iid: None,
                            ingestion=SimpleNamespace(source=read_source))
    visual = [rec('A', page, f'page-{page}') for page in range(1, 4)]
    for record in visual:
        record.payload['element_type'] = 'page'

    def retrieval(records):
        source, found = path('A', records, [0.9] * len(records))
        source.update(index=index, document={'sha256': digest(raw)})
        source['job']['generation_id'] = 'g1'
        return source, found

    app = SimpleNamespace(SUBJECT='assessor')
    assert diagram_reading.matching_page(app, [retrieval(visual[:2])], photo)[1] is visual[0]
    with Image.open(BytesIO(photo)) as image:
        clean_photo = encode_photo(image.convert('RGB'))
    assert diagram_reading.matching_page(app, [retrieval(visual[:2])], clean_photo)[1] is visual[0]
    assert diagram_reading.matching_page(app, [retrieval(visual[1:2])], photo) is None
    assert diagram_reading.matching_page(app, [retrieval(visual)], photo) is None


def test_exact_quote_choices_are_verbatim_and_exclude_visuals():
    source='Courte portée : 5 à 40 m.\nMoyenne portée : 20 à 120 m.'
    choices=exact_quote_choices([{'kind':'text','text':source},
                                {'kind':'visual','text':'NOT A TEXTUAL SOURCE'}])
    assert source in choices
    assert 'Courte portée : 5 à 40 m.' in choices
    assert 'Moyenne portée : 20 à 120 m.' in choices
    assert all(12<=len(q)<=450 and q in source for q in choices)
    long=' '.join('word'+str(i) for i in range(250))
    choices=exact_quote_choices([{'kind':'text','text':long}])
    assert choices and all(12<=len(q)<=450 and q in long for q in choices)


def test_range_claim_requires_the_stated_bounds_in_its_quote():
    assert distance_range_question(
        "Quelles distances entre émetteur et récepteur pour les versions courte et moyenne portée ?"
    )
    assert not distance_range_question("Quelle est la tension d’alimentation du détecteur ?")
    passage = "Moyenne portée\t\n20 à 120\xa0m\n(65 à 390 pieds)"
    claim = dict(statement="La moyenne portée est de 20 à 120 m.", quote="Moyenne portée")
    answer = {"claims": [claim]}
    for quote in ("Moyenne portée", "Moyenne portée de 40 à 120 m."):
        claim['quote'] = quote
        with pytest.raises(IngestionError, match='UNSUPPORTED_CITATION'):
            validate_distance_citations(answer)
    choices = distance_quote_choices([{'kind': 'text', 'text': passage}])
    assert normalized(passage) in choices
    assert all(normalized(quote) in normalized(passage) and (
        "20 à 120 m" in normalized(quote) or "65 à 390 pieds" in normalized(quote)
    ) for quote in choices)
    claim['quote'] = normalized(passage)
    validate_distance_citations(answer)


def test_asked_frequency_must_appear_in_the_answer():
    assert frequency_question('Quel voyant clignote et à quelle fréquence ?')
    assert not frequency_question('Quel voyant clignote ?')
    claim = {'statement': 'Le voyant vert clignote.', 'quote': 'The green indicator flashes every second.'}
    answer = {'decision': 'answer', 'claims': [claim]}
    with pytest.raises(IngestionError, match='INVALID_RESPONSE'):
        validate_frequency_answer(answer)
    for statement in ('Le voyant clignote toutes les secondes.', 'La fréquence est de 1 Hz.'):
        claim['statement'] = statement
        validate_frequency_answer(answer)


def test_retry_reserves_review_and_never_retries_unknown_photo_or_access():
    for code in ('UNSUPPORTED_CITATION','INVALID_RESPONSE'):
        assert may_retry_generation(IngestionError(code),SimpleNamespace(model=4),has_quotes=True)
        assert not may_retry_generation(IngestionError(code),SimpleNamespace(model=5),has_quotes=True)
        assert not may_retry_generation(IngestionError(code),None,has_quotes=False)
    for code in ('PHOTO_CLARIFICATION_REQUIRED','ACCESS_DENIED','MODEL_UNAVAILABLE'):
        assert not may_retry_generation(IngestionError(code),None,has_quotes=True)


def test_exact_quote_from_other_source_still_rejected_and_unknown_photo_still_rejected():
    evidence=[]
    for i,text in enumerate(('Short range is 5 to 40 m.','Medium range is 20 to 120 m.'),1):
        evidence.append(dict(evidence_id='S'+str(i),kind='text',element_id='e'+str(i),point_id='p'+str(i),
            vector_sha256='a'*64,page=1,document_id='manual',version='v1',text=text))
    value=dict(decision='answer',claims=[dict(statement='Medium range: 20 to 120 m.',
        source_id='S1',quote=evidence[1]['text'])],observations=[],hypotheses=[],clarification='',photo_status='not_provided')
    with pytest.raises(IngestionError,match='UNSUPPORTED_CITATION'):
        validate_answer(value,evidence)
    value['claims'][0]['source_id']='S2'
    assert validate_answer(value,evidence)==value
    value['photo_status']='readable_unknown'
    with pytest.raises(IngestionError,match='PHOTO_CLARIFICATION_REQUIRED'):
        validate_answer(value,evidence,True)


def test_exact_quote_choices_strips_leading_bullet_control_bytes_as_verbatim_substring():
    bullet_text = 'A\t\n\x07Not for use in atmospheres below 19.5 percent oxygen.\nB\t\n\x07Not for IDLH atmospheres.'
    choices = exact_quote_choices([{'kind': 'text', 'text': bullet_text}], max_per_source=48)
    assert 'Not for use in atmospheres below 19.5 percent oxygen.' in choices
    assert all(q in bullet_text for q in choices)
