"""P02b (CHG-0461): deterministic equipment consistency of verified answers.

Packets reproduce the P02 live turns warm-4 (owner set, 17-document store),
q50-Q18 and q50-Q39 from `data/phase7/s2/recovery/p02-*/browser-capture.json`
(claims, quotes, evidence texts and source documents copied verbatim). Profiles
are the extractive first-page excerpts of the same PDFs. No store, no GPU.
"""
from copy import deepcopy
import hashlib

import pytest

from maintidoc.assistant import equipment_consistency as ec
from maintidoc.assistant.grounding import (EQUIPMENT_AMBIGUOUS, EQUIPMENT_MISMATCH, EQUIPMENT_UNNAMED,
                                           MORE_CONTEXT_REQUIRED, allowed_clarification, validate_answer)

SAN = 'caec09fa5cadf68924ac1c75194498aaa9329d8c5e5cf1071939b3b50002b3f9'
CB200 = '7f77a2ba96cb95761ba6cc5e107b3b67c4c0936d1f244a702209be74cb589335'
CB200_SCHEMA = '8f79008214b4be9214ba9aab49e5e65b82cd207fb8535188f136cf0da7824c8b'
PA100 = '6862c699637b89d8ea6efb1c6f2e1d16d06fc796659aae84be840ed674486bfd'
PA100_TABLE = 'ac57fb9bf4bf269edb2b0e4197a11f851fedb4db2a8c1b0549ea98b31fbd8f8a'
SEARCHLINE = '33a6a2999c1d8b0b61dc257675472da4573118c40ad3fc8ad1e95f4757435f94'
S3000 = 'c370dbd76e4a1d0c58a1a4b2e1d4c2f7e8b8a6f0c1d2e3f405162738495a6b7c'
GUIDE = 'bae2890246a1e9680a76aaffbbe239f29b0af4f41c604f9f35ea144766c206e0'
REGISTER = '48b4ce1a7652ba46696e042bd28cd4bfed81f03018ba641d0eeeb0b7f613d134'

PROFILES = {
    SAN: ['MAINTiDOC / SAN-LAB 2000', 'MANUEL DE MAINTENANCE D\u2019UN SYSTEME SAN',
          'Document pedagogique fictif - SAN-LAB 2000',
          'Le SAN-LAB 2000 est une baie de stockage fictive a deux controleurs (A et B).'],
    CB200: ['DOCUMENT FICTIF - DEMONSTRATION MAINTIDOC', 'Compresseur fictif CB-200 : manuel documentaire',
            'Equipement fictif CB-200, famille compresseurs. Donnees reservees a une demonstration\nlogicielle.',
            'Le code T201 signifie temperature elevee du compresseur CB-200. Le voyant orange\naccompagne cette alarme.',
            'Le voyant orange du CB-200 ne permet pas de conclure a une pression insuffisante de la pompe PA-100.'],
    CB200_SCHEMA: ['DOCUMENT FICTIF - DEMONSTRATION MAINTIDOC', 'Compresseur fictif CB-200 : schema du panneau',
                   'Le schema de la page 2 montre le voyant bleu du panneau fictif CB-200.'],
    PA100: ['DOCUMENT FICTIF - DEMONSTRATION MAINTIDOC', 'Pompe fictive PA-100 : manuel documentaire',
            'Equipement de demonstration PA-100, famille pompes. Aucune procedure de ce document ne doit etre '
            'appliquee a une machine reelle.',
            'Le code P101 signifie pression insuffisante sur la pompe PA-100. Le voyant orange accompagne\n'
            'cette alarme fictive.', 'Le code P102 signifie filtre fictif colmate.'],
    PA100_TABLE: ['DOCUMENT FICTIF - DEMONSTRATION MAINTIDOC', 'Pompe fictive PA-100 : tableau de references',
                  'PARAMETRE MINIMUM MAXIMUM UNITE Pression PA-100 2.0 3.0 bar Reference filtre FIL-PA-17'],
    SEARCHLINE: ['Searchline Excel', 'D\u00e9tecteurs de gaz infrarouges', 'Manuel Technique',
                 'MAN0530 Version 12 - 10/12', 'Searchline Excel 2104M0506'],
    S3000: ['Technical Manual', 'Series 3000 MkII Gas Detector', 'SERIES 3000 MKII TECHNICAL MANUAL',
            'S3KMKIIMAN_MAN0878_Issue 8_08/2015'],
    GUIDE: ['AMBRE-R5 - Guide de classement', 'Pour AMBRE-R5, un dossier archiv\u00e9 porte le code AR-58.',
            'Pour AMBRE-R5, le code AR-20 est r\u00e9serv\u00e9 aux dossiers en cours.'],
    REGISTER: ['AMBRE-R5 - Registre local', 'Le dossier AMBRE-R5 num\u00e9ro 412 est archiv\u00e9.',
               'La dur\u00e9e de conservation du journal AMBRE-R5 est de 36 mois.'],
}


def snapshot(sha):
    excerpts = [dict(page=1, element_id=f'{sha[:6]}-{i}', text=t) for i, t in enumerate(PROFILES[sha])]
    return dict(source_sha256=sha, index_id='i-' + sha[:6], generation_id='g-' + sha[:6], policy_revision=1,
                groups=['g'], profile=dict(title=sha[:8] + '.pdf', method='extractive_pdf_description_v2',
                                           source_sha256=sha, excerpts=excerpts,
                                           description=' '.join(PROFILES[sha])[:360], description_pages=[1]))


QUAL = [snapshot(s) for s in (SAN, CB200, CB200_SCHEMA, PA100, PA100_TABLE, SEARCHLINE, S3000, GUIDE, REGISTER)]
CORPUS_B = [snapshot(s) for s in (SAN, SEARCHLINE, S3000)]


def ev(number, sha, text, page=1):
    return dict(evidence_id=f'S{number}', kind='text', element_id=f'e{number}', point_id=f'p{number}',
                vector_sha256='0' * 64, page=page, document_id=sha, version='1', text=text, reranker_score=None,
                source_sha256=sha, generation_id='g', index_id='i',
                text_sha256=hashlib.sha256(text.encode('utf-8')).hexdigest())


def answer(*claims, decision='answer', clarification=''):
    return dict(decision=decision, claims=[dict(statement=s, source_id=i, quote=q) for s, i, q in claims],
                observations=[], hypotheses=[], clarification=clarification, photo_status='not_provided')


# --- warm-4 (owner set on the 17-document store), copied from the P02 capture ---
WARM4_Q = 'Quelles alarmes correspondent \u00e0 un voyant orange sur le SAN-LAB 2000 ?'
WARM4_EVIDENCE = [
    ev(1, CB200, 'Le code T201 signifie temperature elevee du compresseur CB-200. Le voyant orange\naccompagne cette alarme.'),
    ev(2, SAN, 'Le SAN-LAB 2000 est une baie de stockage fictive a deux controleurs (A et B). Deux fabrics Fibre Channel', 2),
    ev(3, PA100, 'Le code P101 signifie pression insuffisante sur la pompe PA-100. Le voyant orange accompagne\ncette alarme fictive.'),
    ev(4, CB200, 'Compresseur fictif CB-200 : manuel documentaire'),
    ev(5, CB200, 'Equipement fictif CB-200, famille compresseurs. Donnees reservees a une demonstration\nlogicielle.'),
]
WARM4_ANSWER = answer(
    ("Le code T201 signifie une temp\u00e9rature \u00e9lev\u00e9e du compresseur CB-200 et est accompagn\u00e9 d'un voyant orange.",
     'S1', 'Le code T201 signifie temperature elevee du compresseur CB-200. Le voyant orange\naccompagne cette alarme.'),
    ("Le code P101 signifie une pression insuffisante sur la pompe PA-100 et est accompagn\u00e9 d'un voyant orange.",
     'S3', 'Le code P101 signifie pression insuffisante sur la pompe PA-100. Le voyant orange accompagne\ncette alarme fictive.'))

# --- q50-Q18 ---
Q18_Q = 'In the SAN-LAB 2000 manual, which orange alarms are listed, and what does each represent?'
Q18_EVIDENCE = [WARM4_EVIDENCE[0], WARM4_EVIDENCE[1],
                ev(3, SAN, 'independantes relient les hotes aux ports de la baie. Le stockage est expose sous forme de volumes', 2),
                WARM4_EVIDENCE[3], WARM4_EVIDENCE[4]]
Q18_ANSWER = answer((WARM4_ANSWER['claims'][0]['statement'], 'S1', WARM4_ANSWER['claims'][0]['quote']))

# --- q50-Q39 ---
Q39_Q = 'Does an orange compressor light prove pump pressure is low?'
Q39_EVIDENCE = [ev(1, PA100, 'Le code P101 signifie pression insuffisante sur la pompe PA-100. Le voyant orange accompagne\ncette alarme fictive.')]
Q39_ANSWER = answer(
    ('Le code P101 signifie pression insuffisante sur la pompe PA-100.', 'S1', Q39_EVIDENCE[0]['text']),
    ('Le voyant orange accompagne cette alarme fictive.', 'S1', Q39_EVIDENCE[0]['text']))


def run(question, value, evidence, snapshots=QUAL, **kwargs):
    checked, diagnostics = ec.enforce(question, deepcopy(value), evidence, snapshots, **kwargs)
    validate_answer(checked, evidence, generic_documentary=True)
    return checked, diagnostics


# --------------------------- registry ---------------------------

def test_registry_primary_designations_and_links():
    registry = ec.EquipmentRegistry.from_snapshots(QUAL)
    unit = registry.unit_of
    assert unit(CB200) == unit(CB200_SCHEMA) != unit(PA100)
    assert unit(PA100) == unit(PA100_TABLE)
    assert unit(GUIDE) == unit(REGISTER)
    assert len({unit(s) for s in (SAN, CB200, PA100, SEARCHLINE, S3000, GUIDE)}) == 6
    # A secondary mention (PA-100 inside the CB-200 manual) is not a designation.
    assert 'pa100' not in registry.identity(CB200)['models']
    assert {'sanlab2000'} <= registry.identity(SAN)['models']
    assert 'compressor' in registry.identity(CB200)['families']
    assert 'pump' not in registry.identity(CB200)['families']
    # Alarm codes are not designations.
    assert 't201' not in registry.identity(CB200)['models'] and 'p101' not in registry.identity(PA100)['models']


@pytest.mark.parametrize('question,expected', [
    ('niveau de raid san 2000 ?', {'sanlab2000'}),
    ('Quelles alarmes du SAN-LAB 2000 ?', {'sanlab2000'}),
    ('pression de la PA-100 ?', {'pa100'}),
    ('Que signifie le code P101 ?', set()),
    ('Plage d\u2019alimentation \u00e9lectrique ?', set()),
])
def test_question_model_mentions(question, expected):
    registry = ec.EquipmentRegistry.from_snapshots(QUAL)
    assert registry.named_models(question) == expected


# --------------------------- replayed P02 defects ---------------------------

def test_warm4_cross_equipment_answer_becomes_clarification():
    checked, diag = run(WARM4_Q, WARM4_ANSWER, WARM4_EVIDENCE)
    assert checked['decision'] == 'clarify' and checked['claims'] == []
    assert checked['clarification'] == EQUIPMENT_MISMATCH
    assert diag['outcome'] == 'mismatch' and diag['dropped'] == [0, 1]


def test_q18_cross_equipment_answer_becomes_clarification():
    checked, diag = run(Q18_Q, Q18_ANSWER, Q18_EVIDENCE)
    assert checked['claims'] == [] and checked['clarification'] == EQUIPMENT_MISMATCH


def test_q39_uncovered_named_equipment_becomes_clarification():
    checked, diag = run(Q39_Q, Q39_ANSWER, Q39_EVIDENCE)
    assert checked['claims'] == [] and checked['clarification'] == EQUIPMENT_MISMATCH
    assert diag['outcome'] == 'uncovered'


def test_q39_compressor_answer_relating_both_equipment_is_kept():
    text = 'Le voyant orange du CB-200 ne permet pas de conclure a une pression insuffisante de la pompe PA-100.'
    evidence = [ev(1, CB200, text)]
    value = answer(('Non : le voyant orange du CB-200 ne permet pas de conclure \u00e0 une pression insuffisante de la pompe PA-100.',
                    'S1', text))
    checked, diag = run(Q39_Q, value, evidence)
    assert checked == value and diag['outcome'] == 'kept'


# --------------------------- required unit cases ---------------------------

def test_same_equipment_answer_kept():
    evidence = [ev(1, SAN, 'AL-01 | Orange | Perte d\u2019un chemin FC', 5), ev(2, SAN, 'AL-02 | Orange | Disque degrade', 5)]
    value = answer(('AL-01 signale la perte d\u2019un chemin FC.', 'S1', 'AL-01 | Orange | Perte d\u2019un chemin FC'),
                   ('AL-02 signale un disque d\u00e9grad\u00e9.', 'S2', 'AL-02 | Orange | Disque degrade'))
    checked, diag = run(WARM4_Q, value, evidence)
    assert checked == value and diag['outcome'] == 'kept'


def test_cross_equipment_claim_removed_same_equipment_kept():
    evidence = [ev(1, SAN, 'AL-01 | Orange | Perte d\u2019un chemin FC', 5), ev(2, CB200, WARM4_EVIDENCE[0]['text'])]
    value = answer(('AL-01 signale la perte d\u2019un chemin FC.', 'S1', 'AL-01 | Orange | Perte d\u2019un chemin FC'),
                   (WARM4_ANSWER['claims'][0]['statement'], 'S2', WARM4_EVIDENCE[0]['text']))
    checked, diag = run(WARM4_Q, value, evidence)
    assert [c['source_id'] for c in checked['claims']] == ['S1'] and checked['decision'] == 'answer'
    assert diag['outcome'] == 'filtered' and diag['dropped'] == [1]


def test_no_equipment_question_mixed_families_is_clarification():
    value = deepcopy(WARM4_ANSWER)
    checked, diag = run('Quelles alarmes correspondent \u00e0 un voyant orange ?', value, WARM4_EVIDENCE)
    assert checked['claims'] == [] and checked['clarification'] == EQUIPMENT_AMBIGUOUS
    assert diag['outcome'] == 'ambiguous'


def test_no_equipment_question_single_equipment_evidence_kept_by_default():
    evidence = [ev(1, SAN, 'AL-01 | Orange | Perte d\u2019un chemin FC', 5)]
    value = answer(('AL-01 signale la perte d\u2019un chemin FC.', 'S1', 'AL-01 | Orange | Perte d\u2019un chemin FC'))
    checked, diag = run('causes possible voyant orange ?', value, evidence, snapshots=CORPUS_B)
    assert checked == value and diag['outcome'] == 'kept'


def test_no_equipment_question_strict_policy_over_multi_family_corpus():
    evidence = [ev(1, SAN, 'AL-01 | Orange | Perte d\u2019un chemin FC', 5)]
    value = answer(('AL-01 signale la perte d\u2019un chemin FC.', 'S1', 'AL-01 | Orange | Perte d\u2019un chemin FC'))
    checked, diag = run('causes possible voyant orange ?', value, evidence, snapshots=CORPUS_B,
                        require_named_equipment=True)
    assert checked['claims'] == [] and checked['clarification'] == EQUIPMENT_UNNAMED
    single = [snapshot(SAN)]
    kept, _ = run('causes possible voyant orange ?', value, evidence, snapshots=single, require_named_equipment=True)
    assert kept == value


def test_statement_naming_equipment_absent_from_question_and_quote_is_removed():
    text = 'Le code T201 signifie temperature elevee du compresseur CB-200. Le voyant orange\naccompagne cette alarme.'
    evidence = [ev(1, CB200, text)]
    value = answer(('Sur le SAN-LAB 2000, le voyant orange correspond au code T201.', 'S1', text))
    checked, diag = run('Que signifie le code T201 ?', value, evidence)
    assert checked['claims'] == [] and diag['dropped'] == [0]


def test_family_question_with_two_models_of_family_is_ambiguous():
    evidence = [ev(1, SEARCHLINE, 'La tension doit \u00eatre comprise entre 18 et 32 V.', 24),
                ev(2, S3000, 'Supply voltage 18 to 32 V DC.', 9)]
    value = answer(('Searchline : 18 \u00e0 32 V.', 'S1', 'La tension doit \u00eatre comprise entre 18 et 32 V.'),
                   ('Series 3000 : 18 \u00e0 32 V DC.', 'S2', 'Supply voltage 18 to 32 V DC.'))
    checked, diag = run('Tension d\u2019alimentation du d\u00e9tecteur ?', value, evidence, snapshots=CORPUS_B)
    assert checked['claims'] == [] and checked['clarification'] == EQUIPMENT_AMBIGUOUS


def test_cross_document_same_equipment_kept():
    evidence = [ev(1, GUIDE, 'La dur\u00e9e de conservation du journal AMBRE-R5 est de 24 mois.'),
                ev(2, REGISTER, 'La dur\u00e9e de conservation du journal AMBRE-R5 est de 36 mois.')]
    value = answer(('Le guide indique 24 mois.', 'S1', evidence[0]['text']),
                   ('Le registre indique 36 mois.', 'S2', evidence[1]['text']),
                   decision='clarify', clarification=MORE_CONTEXT_REQUIRED)
    checked, diag = run('Dur\u00e9e de conservation du journal AMBRE-R5 ?', value, evidence)
    assert checked == value and diag['outcome'] == 'kept'


def test_two_named_models_comparison_kept_when_both_covered():
    checked, diag = run('Comparer les alarmes orange du CB-200 et de la PA-100', WARM4_ANSWER,
                        [ev(1, CB200, WARM4_EVIDENCE[0]['text']), ev(3, PA100, WARM4_EVIDENCE[2]['text'])])
    assert checked['claims'] == WARM4_ANSWER['claims'] and diag['outcome'] == 'kept'


def test_calculation_answer_with_dropped_claim_becomes_clarification():
    value = dict(deepcopy(WARM4_ANSWER), calculation=dict(operation='difference', operand_claims=[0, 1]))
    checked, diag = ec.enforce('Quelle alarme orange du CB-200 ?', value, WARM4_EVIDENCE, QUAL)
    assert checked['claims'] == [] and 'calculation' not in checked


def test_nonanswer_and_single_document_corpus_untouched():
    nonanswer = answer(decision='abstain', clarification='Les sources retrouv\u00e9es ne documentent pas cette information.')
    checked, diag = run(WARM4_Q, nonanswer, WARM4_EVIDENCE)
    assert checked == nonanswer and diag['outcome'] == 'no_claims'
    checked, diag = ec.enforce(WARM4_Q, deepcopy(WARM4_ANSWER), WARM4_EVIDENCE, None)
    assert checked == WARM4_ANSWER and diag['outcome'] == 'not_corpus'


def test_new_clarifications_are_allowed_and_safe():
    for text in (EQUIPMENT_MISMATCH, EQUIPMENT_AMBIGUOUS, EQUIPMENT_UNNAMED):
        assert allowed_clarification(text)
        assert ec.safe_equipment_response(text)['decision'] == 'clarify'


# --------------------------- graph wiring ---------------------------

def _graph_run(guard, generated):
    from uuid import uuid4
    from maintidoc.assistant.orchestration import Ports, build_graph
    review = dict(supported=[True] * len(generated['claims']), contradiction=False, observations_supported=[],
                  hypotheses_safe=[], outside_documentary_role=False, photo_status='not_provided')
    ports = Ports(authorize=lambda r: True, assess=lambda r: 'ready', retrieve=lambda r: deepcopy(WARM4_EVIDENCE),
                  get_equipment_history=lambda r: dict(equipment_id='x', records=[]),
                  generate=lambda r, e: deepcopy(generated), review=lambda r, a, e: deepcopy(review))
    graph = build_graph(ports, documentary_only=True, equipment_guard=guard)
    return graph.invoke(dict(request=dict(user_id='TEST_ONLY', groups=['g'], query=WARM4_Q)),
                        dict(configurable=dict(thread_id=str(uuid4()))))


def test_graph_applies_equipment_guard_after_review():
    seen = {}

    def guard(request, value, evidence):
        checked, seen['diag'] = ec.enforce(request.query, value, evidence, QUAL)
        return checked
    result = _graph_run(guard, WARM4_ANSWER)
    assert result['status'] == 'clarify' and result['answer']['claims'] == []
    assert result['answer']['clarification'] == EQUIPMENT_MISMATCH and seen['diag']['outcome'] == 'mismatch'
    unguarded = _graph_run(None, WARM4_ANSWER)
    assert unguarded['answer']['claims'] == WARM4_ANSWER['claims']


def test_graph_refuses_a_guard_that_adds_claims():
    added = answer(*[(c['statement'], c['source_id'], c['quote']) for c in WARM4_ANSWER['claims']])
    first = added['claims'][0]
    original = answer((first['statement'], first['source_id'], first['quote']))
    result = _graph_run(lambda r, v, e: deepcopy(added) | dict(claims=[*v['claims'], added['claims'][1]]), original)
    assert result['status'] == 'error' and result['error_code'] == 'CONSISTENCY_FAILED'


def test_table_rows_first_do_not_create_designations():
    # Live profile order (element ids) can put table rows before the heading (real extraction of pompe_a_tableau.pdf).
    profile = dict(excerpts=[dict(page=1, element_id='a', text='Temperature | 10 | 45 | degC'),
                             dict(page=1, element_id='b', text='Reference filtre | FIL-PA-17 | | -'),
                             dict(page=1, element_id='c', text='DOCUMENT FICTIF - DEMONSTRATION MAINTIDOC'),
                             dict(page=1, element_id='d', text='Pompe fictive PA-100 : tableau de references'),
                             dict(page=1, element_id='e', text='Pression | PA-100 | 2.0 | 3.0 | bar')])
    identity = ec.source_identity(profile)
    assert identity['models'] == {'pa100'} and identity['families'] == {'pump'}
    heading = ec.source_identity(dict(excerpts=[dict(page=1, element_id='a', text='Atelier textile | Inspecteur de trame VELA-M4'),
                                                dict(page=1, element_id='b', text='Pour TM-21, le rapport compare les postes.'),
                                                dict(page=1, element_id='c', text='Pour TM-62, le rapport indique le poste.')]))
    assert heading['models'] == {'velam4'}
