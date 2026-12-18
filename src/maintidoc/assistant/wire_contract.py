"""Candidate wire-format constraints; canonical grounding remains authoritative.

Only attached documentary images use the empty-quote branch. This module
never changes evidence, model output, or authorization decisions.
"""
from copy import deepcopy

from maintidoc.assistant.calculations import Calculation, QUANTITY


def documentary_claim_schema(base, evidence, attached_ids):
    """Build disjoint claim alternatives for text and actual attached images."""
    text_ids = [item['evidence_id'] for item in evidence
                if item['kind'] == 'text' and len(item.get('text', '')) >= 12]
    image_ids = [item['evidence_id'] for item in evidence
                 if item['kind'] == 'visual' and item['evidence_id'] in attached_ids]
    if not image_ids:
        return base
    alternatives = []
    if text_ids:
        text = deepcopy(base)
        text['properties']['source_id']['enum'] = text_ids
        text['properties']['quote']['minLength'] = 12
        alternatives.append(text)
    visual = deepcopy(base)
    visual['properties']['source_id']['enum'] = image_ids
    visual['properties']['quote'] = {'type': 'string', 'enum': ['']}
    alternatives.append(visual)
    return {'anyOf': alternatives}


def calculation_wire_schema():
    """Constrain literal syntax on the wire, not the trusted arithmetic evaluator.

    The evaluator still checks claim indices, exact quantities, citations,
    unit compatibility, supported operations and independent semantic review.
    """
    result = Calculation.model_json_schema()
    pattern = QUANTITY.pattern.replace('(?P<number>', '(?:').replace('(?P<unit>', '(?:')
    # The wire uses ordinary spaces; canonical validation also normalizes text.
    pattern = pattern.replace(r'\s*', ' *')
    result['$defs']['Operand']['properties']['literal']['pattern'] = '^' + pattern + '$'
    return result
