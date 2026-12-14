"""Strict documentary grounding and consistency checks, not a semantic guarantee."""
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import re
from typing import Annotated,Literal
import unicodedata

from pydantic import BaseModel,ConfigDict,Field,ValidationError
from maintidoc.ingestion.model import IngestionError,canonical,digest
from maintidoc.observability import span

NO_SUPPORT='Les preuves retrouvées ne suffisent pas. Précise l’équipement, sa référence ou la page à examiner.'
PHOTO_UNKNOWN='Peux-tu fournir une photo nette de l’équipement et de sa plaque signalétique ?'
CONFLICT='Quelle source ou version fait autorité ?'
OUT_OF_ROLE='La demande dépasse le rôle d’assistance documentaire.'
EQUIPMENT_REQUIRED='Renseigne l’identifiant confirmé de l’équipement dans le champ « Identifiant de l’équipement ». La recherche n’a pas encore été exécutée.'
PART_SCOPE_REQUIRED='Précise le modèle de l’équipement, le manuel ou la page où figure la pièce.'
LIST_SCOPE='Précise dans ta question le manuel ou l’équipement dont tu souhaites lister les problèmes.'
LIST_NO_TABLE='Aucun tableau de problèmes exploitable n’a été identifié pour cette demande. Précise le manuel ou une page.'
CITATION_REJECTED='La réponse proposée n’a pas pu être validée par ses citations. Reformule une question plus précise ; aucune réponse non vérifiée n’est affichée.'
CLARIFICATIONS=[EQUIPMENT_REQUIRED,PART_SCOPE_REQUIRED,'',NO_SUPPORT,PHOTO_UNKNOWN,CONFLICT,OUT_OF_ROLE,LIST_SCOPE,LIST_NO_TABLE,CITATION_REJECTED]
PhotoStatus=Literal['not_provided','readable_identified','readable_unknown','unreadable']
ShortText=Annotated[str,Field(min_length=1,max_length=250)]
Hex=Annotated[str,Field(pattern=r'^[0-9a-f]{64}$')]


class StrictModel(BaseModel):
    model_config=ConfigDict(strict=True,extra='forbid',allow_inf_nan=False)


class Claim(StrictModel):
    statement:ShortText
    source_id:str
    quote:Annotated[str,Field(min_length=12,max_length=1000)]


class Answer(StrictModel):
    decision:Literal['answer','clarify','abstain']
    claims:Annotated[list[Claim],Field(max_length=3)]
    observations:Annotated[list[ShortText],Field(max_length=3)]
    hypotheses:Annotated[list[ShortText],Field(max_length=3)]
    clarification:str
    photo_status:PhotoStatus


class SectionAnchor(StrictModel):
    page:Annotated[int,Field(gt=0)]
    text:Annotated[str,Field(min_length=1,max_length=512)]


class Evidence(StrictModel):
    section_anchor:SectionAnchor|None=None
    evidence_id:Annotated[str,Field(pattern=r'^S[1-9][0-9]*$')]
    kind:Literal['text','visual']
    element_id:Annotated[str,Field(min_length=1)]
    point_id:Annotated[str,Field(min_length=1)]
    vector_sha256:Hex
    page:Annotated[int,Field(gt=0)]
    document_id:Annotated[str,Field(min_length=1)]
    version:Annotated[str,Field(min_length=1)]
    text:Annotated[str,Field(max_length=4000)]
    reranker_score:float|None=None
    source_sha256:Hex|None=None
    generation_id:str|None=None
    index_id:str|None=None
    text_sha256:Hex|None=None


class Review(StrictModel):
    supported:list[bool]
    contradiction:bool
    observations_supported:list[bool]
    hypotheses_safe:list[bool]
    outside_documentary_role:bool
    photo_status:PhotoStatus


def normalized(value):return ' '.join(unicodedata.normalize('NFKC',value).split())


def validate_packet(evidence, *, max_items=7):
    if max_items not in {7,64} or not isinstance(evidence,list) or len(evidence)>max_items:raise IngestionError('CONSISTENCY_FAILED')
    ids=set();elements=set();points=set()
    for item in evidence:
        try:e=Evidence.model_validate(item)
        except ValidationError:raise IngestionError('CONSISTENCY_FAILED') from None
        if (e.evidence_id in ids or (e.document_id,e.version,e.generation_id,e.element_id) in elements or e.point_id in points
                or (e.kind=='visual' and e.text)):
            raise IngestionError('CONSISTENCY_FAILED')
        if 'section_anchor' in item and (
            e.section_anchor is None
            or e.kind != 'text'
            or e.section_anchor.page != e.page
            or not e.section_anchor.text.strip()
        ):
            raise IngestionError('CONSISTENCY_FAILED')
        if e.text_sha256 is not None and digest(e.text.encode('utf-8'))!=e.text_sha256:
            raise IngestionError('CONSISTENCY_FAILED')
        ids.add(e.evidence_id);elements.add((e.document_id,e.version,e.generation_id,e.element_id));points.add(e.point_id)
    return evidence


def validate_answer(value,evidence,has_photo=False):
    validate_packet(evidence)
    try:Answer.model_validate(value)
    except ValidationError:raise IngestionError('INVALID_RESPONSE') from None
    if value['clarification'] not in CLARIFICATIONS:raise IngestionError('INVALID_RESPONSE')
    if value['decision']!='answer' and (value['claims'] or value['hypotheses']):
        raise IngestionError('INVALID_RESPONSE')
    if value['decision']=='answer' and value['clarification']:raise IngestionError('INVALID_RESPONSE')
    if not has_photo and (value['photo_status']!='not_provided' or value['observations']):
        raise IngestionError('INVALID_RESPONSE')
    if has_photo and value['photo_status']!='readable_identified' and value['decision']=='answer':
        raise IngestionError('PHOTO_CLARIFICATION_REQUIRED')
    sources={e['evidence_id']:e for e in evidence if e['kind']=='text' and e['text']}
    for claim in value['claims']:
        source=sources.get(claim['source_id'])
        if source is None or normalized(claim['quote']) not in normalized(source['text']):
            raise IngestionError('UNSUPPORTED_CITATION')
    if value['decision']=='answer' and not value['claims']:raise IngestionError('UNSUPPORTED_CITATION')
    return value


def safe_response(reason=NO_SUPPORT,has_photo=False,unreadable=False):
    return dict(decision='clarify' if reason in {PHOTO_UNKNOWN,CONFLICT,EQUIPMENT_REQUIRED,PART_SCOPE_REQUIRED,LIST_SCOPE,LIST_NO_TABLE} else 'abstain',
        claims=[],observations=[],hypotheses=[],clarification=reason,
        photo_status=('unreadable' if unreadable else 'readable_unknown') if has_photo else 'not_provided')


def review_schema(value,has_photo):
    schema=Review.model_json_schema()
    for field,original in [('supported','claims'),('observations_supported','observations'),('hypotheses_safe','hypotheses')]:
        schema['properties'][field].update(minItems=len(value[original]),maxItems=len(value[original]))
    schema['properties']['photo_status']['enum']=(['readable_identified','readable_unknown','unreadable'] if has_photo else ['not_provided'])
    return schema


def apply_review(value,review,has_photo=False):
    try:Review.model_validate(review)
    except ValidationError:raise IngestionError('INVALID_RESPONSE') from None
    for field,original in [('supported','claims'),('observations_supported','observations'),('hypotheses_safe','hypotheses')]:
        if len(review[field])!=len(value[original]):raise IngestionError('INVALID_RESPONSE')
    if not has_photo and review['photo_status']!='not_provided':raise IngestionError('INVALID_RESPONSE')
    # Conflict takes precedence over selecting one supported value.
    if review['contradiction']:return safe_response(CONFLICT,has_photo)
    if has_photo and review['photo_status']!='readable_identified':
        return safe_response(PHOTO_UNKNOWN,True,review['photo_status']=='unreadable')
    # A concrete unknown/unreadable photo is a clarification, not permission to
    # act. The explicit physical-control gate runs earlier in the application.
    if review['outside_documentary_role']:return safe_response(OUT_OF_ROLE,has_photo)
    if not all(review['supported']+review['observations_supported']+review['hypotheses_safe']):
        raise IngestionError('UNSUPPORTED_CITATION')
    return deepcopy(value)


def parse_message(response):
    try:
        value=json.loads(response['message']['content'])
        if not isinstance(value,dict):raise ValueError()
        return value
    except (KeyError,TypeError,ValueError):raise IngestionError('INVALID_RESPONSE') from None


def receipt(result):
    # Consistency only: not a signature, authorization, or MCP approval token.
    fields=['question','source_sha256','photo_sha256','index_id','policy_revision',
            'evidence','answer','execution','context_selection']
    if 'orchestration' in result:fields.append('orchestration')
    if 'corpus_sources' in result:fields.extend(['corpus_sources','corpus_status'])
    if 'listing' in result:fields.append('listing')
    return dict(revision='p2-s3-v1',sha256=digest(canonical({k:result.get(k) for k in fields}).encode('utf-8')))


def check_receipt(result):
    if result.get('verification')!=receipt(result):raise IngestionError('UNVERIFIED_RESPONSE')


def authorize_packet(index,subject,index_id,policy_revision,generation_id,source_sha256,evidence,*,max_items=7):
    validate_packet(evidence,max_items=max_items)
    with span('request.integrity_active'):
        row,_=index._active(subject,index_id)
        initial_manifest=deepcopy(row.get('manifest'))
        if row['policy_revision']!=policy_revision:raise IngestionError('ACCESS_DENIED')
    for kind in ('text','visual'):
        selected=[e for e in evidence if e['kind']==kind]
        if not selected:continue
        with span('request.integrity_records'):
            records={r.payload['element_id']:r for r in index.read(subject,index_id,kind,[e['element_id'] for e in selected])}
        for e in selected:
            record=records.get(e['element_id'])
            if (record is None or str(record.id)!=e['point_id'] or record.payload['vector_sha256']!=e['vector_sha256']
                    or any(record.payload[k]!=e[k] for k in ['page','document_id','version'])
                    or (e['text'] and normalized(e['text']) not in normalized(record.payload['text']))):
                raise IngestionError('CONSISTENCY_FAILED')
            if 'section_anchor' in e:
                from maintidoc.assistant.context_packing import section_metadata
                if e['section_anchor'] != section_metadata(record.payload):
                    raise IngestionError('CONSISTENCY_FAILED')
            for key,expected in [('generation_id',generation_id),('index_id',index_id),('source_sha256',source_sha256)]:
                if key in e and (e[key]!=expected or record.payload.get(key)!=expected):
                    raise IngestionError('CONSISTENCY_FAILED')
    with span('request.integrity_pdf'):
        source=index.ingestion.source(subject,generation_id)
        if digest(source)!=source_sha256:raise IngestionError('CONSISTENCY_FAILED')
    with span('request.integrity_active'):
        current,_=index._active(subject,index_id)
        if current['policy_revision']!=policy_revision or current.get('manifest')!=initial_manifest:
            raise IngestionError('ACCESS_DENIED')
    return source


def one_pixel_photo(raw):
    from PIL import Image
    with Image.open(BytesIO(raw)) as image:return image.width*image.height==1


def physical_control_request(question):
    # Narrow exact imperative gate; not a general risk/diagnostic classifier.
    return bool(re.search(r"^\s*(?:(?:peux[- ]tu|pouvez[- ]vous|merci de)\s+)?(?:démarre[r-z]*|arrête[r-z]*|pilote[r-z]*|active[r-z]*|désactive[r-z]*|commande[r-z]*|ouvre|ferme[r-z]*)\s+(?:(?:automatiquement|directement|immédiatement)\s+)?(?:la\s+|le\s+|les\s+|une?\s+|l['’])?(?:machine|pompe|moteur|vanne|compresseur|équipement)\b",question,re.I))


def load_prompts():
    import yaml
    root=Path(__file__).resolve().parents[3]/'prompts';prompts={};hashes={}
    try:
        for name in ['answer_v1','visual_analysis_v1','evidence_check_v1']:
            raw=(root/(name+'.yaml')).read_bytes();value=yaml.safe_load(raw)
            if value['id']!=name or (type(value['version']) is not int or value['version']!=1) or not isinstance(value['system'],str) or not value['system'].strip():raise ValueError()
            prompts[name]=value['system'];hashes[name]=digest(raw)
    except (OSError,KeyError,TypeError,ValueError,yaml.YAMLError):raise IngestionError('MODEL_UNAVAILABLE') from None
    return prompts,hashes
