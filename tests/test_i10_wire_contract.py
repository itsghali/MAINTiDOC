"""Generic wire-contract controls; no inference or storage dependencies."""
from copy import deepcopy
import re

import pytest
from maintidoc.assistant.wire_contract import documentary_claim_schema, calculation_wire_schema
from maintidoc.assistant.grounding import validate_answer, require_visual_attachments
from maintidoc.ingestion.model import IngestionError
from test_visual_citations_i06 import TEXT, IMAGE, ANSWER

BASE = {'type': 'object', 'properties': {
    'statement': {'type':'string','minLength':1,'maxLength':250},
    'source_id': {'type':'string','enum':['S1','S2']},
    'quote': {'type':'string','minLength':0,'maxLength':450}},
    'required':['statement','source_id','quote'],'additionalProperties':False}


def test_disjoint_modalities_and_nonmutation():
    short = dict(TEXT, evidence_id='S3', text='LABEL')
    hidden = dict(IMAGE, evidence_id='S4')
    original = deepcopy(BASE)
    schema = documentary_claim_schema(BASE,[TEXT, IMAGE, short, hidden],{'S2'})
    assert BASE == original
    text, visual = schema['anyOf']
    assert text['properties']['source_id']['enum'] == ['S1']
    assert text['properties']['quote']['minLength'] == 12
    assert text['properties']['quote']['maxLength'] == 450
    assert visual['properties']['source_id']['enum'] == ['S2']
    assert visual['properties']['quote'] == {'type':'string','enum':['']}
    for branch in (text, visual):
        assert branch['required'] == BASE['required']
        assert branch['additionalProperties'] is False


def test_missing_image_leaves_base_and_visual_only_has_one_alternative():
    assert documentary_claim_schema(BASE,[TEXT, IMAGE],set()) == BASE
    assert len(documentary_claim_schema(BASE,[IMAGE],{'S2'})['anyOf']) == 1


@pytest.mark.parametrize('literal', ['41 W','31 W','4,8 bar','-12 °C','−0.25 V','3','15 min','50%','1.25 kW'])
def test_numeric_wire_literals(literal):
    pattern = calculation_wire_schema()['$defs']['Operand']['properties']['literal']['pattern']
    assert re.fullmatch(pattern,literal)


@pytest.mark.parametrize('literal', ['blue triangle','rectangle','text label','triangle bleu','texte PRINT','1 motor','4.2.1','1e3','NaN',''])
def test_invalid_wire_literals(literal):
    pattern = calculation_wire_schema()['$defs']['Operand']['properties']['literal']['pattern']
    assert not re.fullmatch(pattern,literal)


def test_mixed_claims_still_pass_canonical_validation():
    value = deepcopy(ANSWER)
    value['claims'].insert(0,dict(statement='Original test evidence with a label.',source_id='S1',quote=TEXT['text']))
    assert validate_answer(value,[TEXT,IMAGE],allow_visual=True,generic_documentary=True)==value
    require_visual_attachments(value,[TEXT,IMAGE],{'S2':'a'*64})
    with pytest.raises(IngestionError):
        require_visual_attachments(value,[TEXT,IMAGE],{})


@pytest.mark.parametrize('quote', ['LABEL','A fabricated visual quotation.'])
def test_no_repair_of_invalid_visual_quotations(quote):
    value=deepcopy(ANSWER)
    value['claims'][0]['quote']=quote
    with pytest.raises(IngestionError):
        validate_answer(value,[TEXT,IMAGE],allow_visual=True,generic_documentary=True)
