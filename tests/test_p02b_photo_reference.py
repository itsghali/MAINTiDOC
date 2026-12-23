"""P02b (CHG-0462): a no-image turn never names a model from an image it does not have."""
import pytest

from maintidoc.assistant.grounding import PHOTO_MISSING, allowed_clarification, safe_response
from maintidoc.assistant.photo_reference import refers_to_attached_image


@pytest.mark.parametrize('question', [
    'Quel mod\u00e8le est visible sur l\u2019image jointe ? Appuie la r\u00e9ponse documentaire sur le manuel.',  # P02 photo-PHOTO01
    'Sur cette photo du panneau du SAN-LAB 2000, le voyant orange est allum\u00e9 : que faut-il en conclure ?',
    'Quel est l\u2019\u00e9quipement sur cette photo et quelle est sa plage d\u2019alimentation \u00e9lectrique ?',
    'Que signifie le voyant sur la photo ci-jointe ?',
    'What model is shown in the attached picture?',
    'Identifie l\u2019\u00e9quipement de la pi\u00e8ce jointe.',
])
def test_image_references_detected(question):
    assert refers_to_attached_image(question)


@pytest.mark.parametrize('question', [
    'Quelles alarmes correspondent \u00e0 un voyant orange sur le SAN-LAB 2000 ?',
    'Comment prendre une photo de la plaque signal\u00e9tique ?',
    'Que montre l\u2019image de la page 5 du manuel ?',
    'Que repr\u00e9sente la photo du manuel en figure 4 ?',
    'niveau de raid san 2000 ?',
    'Plage d\u2019alimentation \u00e9lectrique du Searchline Excel ?',
    # P02b qualification regressions of the first version (q50-Q36, q50-Q50):
    'According to the image of the scanned PA-100 pump sheet, what is the seal reference?',
    'Can the exact cause of an orange SAN light be inferred from the photograph alone?',
    'La photo seule permet-elle de conna\u00eetre la cause du voyant orange ?',
])
def test_documentary_questions_not_flagged(question):
    assert not refers_to_attached_image(question)


def test_photo_missing_is_a_fixed_clarification():
    answer = safe_response(PHOTO_MISSING)
    assert answer['decision'] == 'clarify' and answer['claims'] == [] and allowed_clarification(PHOTO_MISSING)


def test_no_photo_turn_never_reaches_generation(monkeypatch):
    """Graph level: assess() returns 'clarify' before retrieval for a no-image turn that refers to an image."""
    from copy import deepcopy
    from uuid import uuid4
    from maintidoc.assistant.orchestration import Ports, build_graph
    calls = []
    question = 'Quel mod\u00e8le est visible sur l\u2019image jointe ?'

    def assess(request):
        return 'clarify' if (not request.has_photo and refers_to_attached_image(request.query)) else 'ready'
    ports = Ports(authorize=lambda r: True, assess=assess, retrieve=lambda r: calls.append('retrieve') or [],
                  get_equipment_history=lambda r: dict(equipment_id='x', records=[]),
                  generate=lambda r, e: calls.append('generate'), review=lambda r, a, e: calls.append('review'))
    graph = build_graph(ports, documentary_only=True)
    result = graph.invoke(dict(request=dict(user_id='TEST_ONLY', groups=['g'], query=question)),
                          dict(configurable=dict(thread_id=str(uuid4()))))
    assert result['status'] == 'clarify' and calls == [] and result['events'] == ['verifier_acces']
