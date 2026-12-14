"""Combine verified text and visual evidence by provenance, never scalar scores."""
import math
from maintidoc.ingestion.model import IngestionError


def page_key(record):
    p=record.payload
    try:
        key=tuple(p[k] for k in ('document_id','version','generation_id','page'))
        if any(not isinstance(v,str) or not v for v in key[:3]) or type(key[3]) is not int or key[3]<1:
            raise ValueError()
        return key
    except (KeyError,TypeError,ValueError):
        raise IngestionError('CONSISTENCY_FAILED') from None


def select_context(ranked,visual_ranks,visual_records,pages=3,images=1,policy='page_linked'):
    if (type(pages) is not int or not 1<=pages<=5 or type(images) is not int or not 0<=images<=2
            or not isinstance(policy,str) or policy not in {'independent','page_linked'}):
        raise IngestionError('INVALID_REQUEST')
    chosen=[];keys=[];ids=set();scope=None
    for record,score in ranked:
        key=page_key(record)
        if scope is None:scope=key[:3]
        if key[:3]!=scope or str(record.id) in ids or type(score) not in (int,float) or not math.isfinite(score):
            raise IngestionError('CONSISTENCY_FAILED')
        ids.add(str(record.id))
        if key not in keys and len(keys)<pages:
            keys.append(key);chosen.append((record,score))
    selected={str(r.id) for r,_ in chosen}
    for record,score in ranked:
        if len(chosen)<5 and page_key(record) in keys and str(record.id) not in selected:
            chosen.append((record,score));selected.add(str(record.id))
    visual=[];links=[]
    candidates=[]
    for eid,score in visual_ranks.items():
        record=visual_records.get(eid)
        if (record is None or record.payload['element_id']!=eid
                or type(score) not in (int,float) or not math.isfinite(score)):
            raise IngestionError('CONSISTENCY_FAILED')
        key=page_key(record)
        if scope is None or key[:3]!=scope:raise IngestionError('CONSISTENCY_FAILED')
        candidates.append((record,score,key))
    candidates.sort(key=lambda p:((p[2] not in keys) if policy=='page_linked' else False,-p[1],p[0].payload['element_id']))
    seen_pages=set()
    for record,score,key in candidates:
        if len(visual)>=images:break
        if policy=='page_linked' and key in seen_pages:continue
        seen_pages.add(key);visual.append(record)
        links.append(dict(visual_element_id=record.payload['element_id'],page=key[3],
            text_element_ids=[r.payload['element_id'] for r,_ in chosen if page_key(r)==key],
            association='same_source_page' if key in keys else 'independent_visual_observation'))
    return dict(text=chosen,visual=visual,links=links,policy=policy)


def aligned_text_neighbors(anchor, elements):
    """Candidate text columns sharing the anchor's baseline; no semantic row claim.

    Each result remains a distinct, service-verified citation. Require two adjacent
    columns so an ordinary following paragraph is not expanded indiscriminately.
    """
    p=anchor.payload
    bbox=p.get('bbox')
    if p.get('element_type')!='paragraph' or not bbox or len(bbox)!=4:
        return []
    scope=page_key(anchor)
    candidates=[]
    # A caller may defer the authorized report read until it has a usable anchor.
    for e in elements() if callable(elements) else elements:
        if (tuple(e.get(k) for k in ('document_id','version','generation_id','page'))!=scope
            or e.get('element_type')!='paragraph' or len(e.get('text','').strip())<40):
            continue
        box=e.get('bbox')
        if box and len(box)==4 and abs(box[1]-bbox[1])<=2 and box[0]>=bbox[2]+2:
            candidates.append(e)
    candidates.sort(key=lambda e:(e['bbox'][0],e['element_id']))
    return [e['element_id'] for e in candidates[:4]] if len(candidates)>=2 else []
