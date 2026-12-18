"""Resolve optional compact wire-format references to exact source quotations.

The canonical Answer and independent reviewer never receive a quote link.
Only complete, already selected evidence texts of permitted quote length can
be linked. This is a serialization optimization, not a retrieval or authority
cache, nor evidence that a statement is semantically correct.
"""
from copy import deepcopy
from maintidoc.ingestion.model import IngestionError
from maintidoc.assistant.grounding import validate_packet


def quote_links_for(evidence):
    validate_packet(evidence)
    return {
        '@'+item['evidence_id']: (item['evidence_id'], item['text'])
        for item in evidence
        if item['kind']=='text' and 12 <= len(item['text']) <= 450
        and item['text'].strip()
    }


def resolve_quote_links(value, links, *, required=False):
    if not isinstance(value, dict) or not isinstance(value.get('claims'), list):
        raise IngestionError('INVALID_RESPONSE')
    result=deepcopy(value)
    for claim in result['claims']:
        if not isinstance(claim, dict) or not isinstance(claim.get('quote'), str):
            raise IngestionError('INVALID_RESPONSE')
        quote=claim['quote']
        if required and quote not in links:
            raise IngestionError('UNSUPPORTED_CITATION')
        if quote.startswith('@'):
            match=links.get(quote)
            if match is None or claim.get('source_id')!=match[0]:
                raise IngestionError('UNSUPPORTED_CITATION')
            claim['quote']=match[1]
    return result
