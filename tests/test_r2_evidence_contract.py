import hashlib
from pathlib import Path
from types import SimpleNamespace

import pytest

from maintidoc.assistant.context import caption_companion_id
from maintidoc.assistant.r2_evidence_contract import (
    clearly_incomplete, complete_units, coverage_packet, quote_units,
    render_quotes, reviewable_claims, verified_units,
)
from maintidoc.ingestion.model import IngestionError


def evidence(sid,text, raw=None):
    return dict(evidence_id=sid,kind='text',text=text,r2_quote_units=verified_units(raw or text,text))


def answer(*claims):
    return dict(decision='answer',claims=[dict(statement=s,source_id=sid,quote=q) for sid,s,q in claims])


def test_full_table_and_incomplete_secondary_caption_are_distinct():
    table='Feature | Requirement\nData protection | Protected group; RAID level not specified'
    secondary="FIG-03: Educational view of the controller paths. No RAID protection type is prescribed."
    cut="FIG-03: Educational view of the controller paths. No RAID protection type"
    packet=[evidence('S1',table),evidence('S2',cut,secondary)]
    links=quote_units(packet)
    assert len(links)==2 and all(sid=='S1' for sid,_ in links.values())
    valid=answer(('S1','The level is not specified.','@S1.2'))
    assert render_quotes(valid,links)['claims'][0]['quote'].endswith('level not specified')
    with pytest.raises(IngestionError,match='UNSUPPORTED_CITATION'):
        render_quotes(answer(('S2','Incorrect provenance','@S1.2')),links)


def test_pdf_soft_line_wrap_is_not_a_complete_exclusion():
    block=("This warranty does not apply to any equipment found by\n"
           "the maker to have failed after servicing with unapproved parts. "
           "The original coverage period is one year.")
    cut=block.splitlines()[0]
    valid='Servicing with unapproved parts voids this limited warranty.'
    packet=[evidence('S1',valid),evidence('S2',cut,block)]
    assert complete_units(block)[0].endswith('unapproved parts.')
    candidate=answer(('S1','Unapproved parts void the warranty.',valid),
                     ('S2','The coverage exception applies to unapproved parts.',cut))
    assert reviewable_claims(candidate,packet)['claims']==candidate['claims'][:1]


def test_coverage_cannot_use_timing_or_quote_only_claims_for_meaning():
    question='Que signifie le message Installation Failed sur le Searchline Excel ?'
    timing='Le message apparaît lors de la tentative d’initialisation.'
    cause='Cette erreur signifie que les critères du contrôle AAI ne sont pas respectés.'
    only=answer(('S1',timing,cause))
    assert clearly_incomplete(question,only['claims'])
    assert coverage_packet(question,only)=={'question':question,'statements':[timing]}
    assert not clearly_incomplete(question,[dict(statement=cause)])
    assert not clearly_incomplete('Quand apparaît le message ?',only['claims'])


def test_closed_units_keep_complete_clauses_and_reject_cut_edges():
    text='1. The first reading must remain below 1.5 volts.\n2. The next reading must remain above 2.0 volts.'
    assert len(complete_units(text)) == 2
    assert verified_units(text,text[:40])==[]
    assert verified_units('The value requested is not specified.','The value requested is not specified.') == [
        'The value requested is not specified.']


def test_actual_pdf_replay_matches_known_header_caption_and_body():
    import pymupdf
    files=list(Path('data/benchmarks/maintenance').glob('12642_*.pdf'))
    if not files:
        pytest.skip('Local approved PDF not checked into git')
    path=files[0]
    assert hashlib.sha256(path.read_bytes()).hexdigest().startswith('c370dbd7')
    with pymupdf.open(path) as pdf:
        page=pdf[4]
        tp=page.get_textpage(flags=pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES)
        blocks=page.get_text('dict',textpage=tp)['blocks']
    rows=[]
    for i,b in enumerate(blocks):
        if b['type']!=0:
            continue
        text='\n'.join(''.join(sp['text'] for sp in l['spans']) for l in b['lines']).strip()
        if text:
            rows.append(dict(document_id='test',version='v1',generation_id='g1',page=5,
                             element_type='paragraph',element_id=str(i),text=text))
    def observed(prefix):
        return next(e for e in rows if hashlib.sha256(e['text'].encode()).hexdigest().startswith(prefix))
    heading=observed('8ab9420fb')
    body=observed('e5a957058')
    caption=observed('a0a595337')
    question='Where does the Series 3000 MkII manual locate the magnetic interface switches?'
    selected={heading['element_id'],caption['element_id']}
    assert caption_companion_id(SimpleNamespace(payload=heading),rows,question,selected) is None
    assert caption_companion_id(SimpleNamespace(payload=heading),rows,question,selected,include_headers=True) == body['element_id']
    assert any('front of the display module' in s for s in verified_units(body['text'],body['text']))
    assert verified_units(caption['text'],caption['text'])==[]


def test_location_expansion_never_crosses_revision_or_page():
    q='Where is the pressure sensor installed?'
    header=dict(document_id='opaque',version='v1',generation_id='g',page=4,
                element_type='paragraph',element_id='title',text='ENGINE INSTALLATION TECHNICAL MANUAL')
    t='The pressure sensor is installed inside the left equipment panel next to the service connector. Its cable is secured separately.'
    body=dict(header,element_id='body',text=t)
    wrong=dict(body,page=5)
    assert caption_companion_id(SimpleNamespace(payload=header),[wrong],q,{'title'},include_headers=True) is None
    assert caption_companion_id(SimpleNamespace(payload=header),[body],q,{'title'},include_headers=True)=='body'
