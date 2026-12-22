"""Strict documentary grounding and consistency checks, not a semantic guarantee."""
from contextlib import contextmanager
from contextvars import ContextVar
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
from maintidoc.assistant.calculations import Calculation, evaluate

NO_SUPPORT='Les preuves retrouvées ne suffisent pas. Précise l’équipement, sa référence ou la page à examiner.'
NO_DOCUMENTED_FACT='Les sources retrouvées ne documentent pas cette information.'
MORE_CONTEXT_REQUIRED='Précise le contexte ou fournis l’indication qui permet de distinguer les possibilités.'
PHOTO_UNKNOWN='Peux-tu fournir une photo nette de l’équipement et de sa plaque signalétique ?'
CONFLICT='Quelle source ou version fait autorité ?'
OUT_OF_ROLE='La demande dépasse le rôle d’assistance documentaire.'
EQUIPMENT_REQUIRED='Renseigne l’identifiant confirmé de l’équipement dans le champ « Identifiant de l’équipement ». La recherche n’a pas encore été exécutée.'
PART_SCOPE_REQUIRED='Précise le modèle de l’équipement, le manuel ou la page où figure la pièce.'
LIST_SCOPE='Précise dans ta question le manuel ou l’équipement dont tu souhaites lister les problèmes.'
LIST_NO_TABLE='Aucun tableau de problèmes exploitable n’a été identifié pour cette demande. Précise le manuel ou une page.'
CITATION_REJECTED='La réponse proposée n’a pas pu être validée par ses citations. Reformule une question plus précise ; aucune réponse non vérifiée n’est affichée.'
# P02b (CHG-0461/0462): deterministic equipment-consistency and missing-photo gates.
EQUIPMENT_MISMATCH='Les passages retrouvés concernent un autre équipement que celui de la question. Précise le modèle ou le manuel à consulter.'
EQUIPMENT_AMBIGUOUS='Les passages retrouvés concernent plusieurs équipements différents. Précise le modèle ou le manuel à consulter.'
EQUIPMENT_UNNAMED='Plusieurs équipements sont documentés. Précise le modèle ou le manuel concerné.'
PHOTO_MISSING='Aucune image n’est jointe à cette question. Joins une photo nette de l’équipement et de sa plaque signalétique.'
# The model's output schema keeps the original list; the P02b texts are emitted
# only by deterministic server gates, never offered to the model.
MODEL_CLARIFICATIONS=[EQUIPMENT_REQUIRED,PART_SCOPE_REQUIRED,'',NO_SUPPORT,PHOTO_UNKNOWN,CONFLICT,OUT_OF_ROLE,
                      LIST_SCOPE,LIST_NO_TABLE,CITATION_REJECTED,NO_DOCUMENTED_FACT,MORE_CONTEXT_REQUIRED]
CLARIFICATIONS=[*MODEL_CLARIFICATIONS,EQUIPMENT_MISMATCH,EQUIPMENT_AMBIGUOUS,EQUIPMENT_UNNAMED,PHOTO_MISSING]
CLARIFICATION_PREFIXES=(MORE_CONTEXT_REQUIRED,CONFLICT)


def allowed_clarification(text,*,generic_documentary=False):
    if text in CLARIFICATIONS:
        return True
    if not generic_documentary:
        return False
    return any(
        text.startswith(f'{prefix} — ') and len(prefix)+3<len(text)<=len(prefix)+3+220
        for prefix in CLARIFICATION_PREFIXES
    )


_DETAIL_REFERENCE=re.compile(
    r"(?<![\w/.-])(?=[A-Za-z0-9/.-]*\d)(?=[A-Za-z0-9/.-]*[A-Za-z])[A-Za-z0-9]+(?:[-/.][A-Za-z0-9]+)*(?![\w/-])")
_DETAIL_CLAUSE=re.compile(
    r"(?<=[.;!?])\s+|,\s+(?=tandis qu|alors qu|(?:mais|whereas|while|but)\b)",re.I)


def sanitize_clarification_detail(detail,claims):
    """P02 (CHG-0413): the reviewer's free-text detail is unverified prose.

    Keep only clauses whose source labels and alphanumeric identifiers (S4, D2,
    TB1/2, ...) also occur in a retained claim (its source_id, statement or
    quote). A clause that reintroduces a rejected source or identifier is removed;
    a remainder too short to inform is dropped. Never adds text.
    """
    detail=' '.join(unicodedata.normalize('NFKC',detail or '').split()).strip()
    if not detail:
        return ''
    allowed=set()
    for claim in claims or []:
        allowed.add(str(claim.get('source_id','')).casefold())
        for field in ('statement','quote'):
            allowed.update(m.group().casefold() for m in _DETAIL_REFERENCE.finditer(str(claim.get(field,''))))
    kept=[clause for clause in _DETAIL_CLAUSE.split(detail)
          if clause and {m.group().casefold() for m in _DETAIL_REFERENCE.finditer(clause)}<=allowed]
    result=' '.join(clause if clause[-1] in '.!?…;' or index==len(kept)-1 else clause+'.'
                    for index,clause in enumerate(kept)).strip().rstrip(',;')
    if result!=detail and len(result)<25:
        return ''
    if result and result[-1] not in '.!?…':
        result+='.'
    return result


def _with_clarification_detail(base,detail):
    cleaned=' '.join(unicodedata.normalize('NFKC',detail or '').split()).strip()
    if cleaned.startswith(f'{base} — '):
        cleaned=cleaned[len(base)+3:].strip()
    if not cleaned or cleaned==base:
        return base
    if len(cleaned)>220:
        clipped=cleaned[:219].rsplit(' ',1)[0].rstrip(' ,;:')
        cleaned=(clipped+'…') if clipped else cleaned[:220]
    return f'{base} — {cleaned}'
MAX_CLAIMS=12
MAX_STATEMENT_LEN=280
MAX_QUOTE_LEN=1000
MAX_QUOTE_SCHEMA_LEN=600
PhotoStatus=Literal['not_provided','readable_identified','readable_unknown','unreadable']
ShortText=Annotated[str,Field(min_length=1,max_length=MAX_STATEMENT_LEN)]
Hex=Annotated[str,Field(pattern=r'^[0-9a-f]{64}$')]


class StrictModel(BaseModel):
    model_config=ConfigDict(strict=True,extra='forbid',allow_inf_nan=False)


class Claim(StrictModel):
    statement:ShortText
    source_id:str
    quote:Annotated[str,Field(min_length=12,max_length=MAX_QUOTE_LEN)] | Literal['']


class Answer(StrictModel):
    decision:Literal['answer','clarify','abstain']
    claims:Annotated[list[Claim],Field(max_length=MAX_CLAIMS)]
    observations:Annotated[list[ShortText],Field(max_length=3)]
    hypotheses:Annotated[list[ShortText],Field(max_length=3)]
    clarification:str
    photo_status:PhotoStatus


DECISION_CATEGORIES=(
    'direct_answer',
    'documented_absence',
    'documented_alternatives',
    'ambiguous_request',
    'partial_evidence',
    'insufficient_evidence',
    'conflicting_evidence',
    'unsafe_out_of_scope',
)


def decision_category(answer,critique=None):
    """Classify an answer into the documented A-H decision policy."""
    from maintidoc.assistant.semantic_grounding import _ABSENCE_STATEMENT_RE, fold

    critique=critique or {}
    decision=answer.get('decision')
    clarification=answer.get('clarification','') or ''
    claims=answer.get('claims') or []
    coverage=critique.get('answer_coverage')
    if clarification==OUT_OF_ROLE or critique.get('outside_documentary_role'):
        return 'unsafe_out_of_scope'
    if (critique.get('contradiction') or clarification==CONFLICT
            or clarification.startswith(f'{CONFLICT} — ')):
        return 'conflicting_evidence'
    if decision=='abstain':
        return 'insufficient_evidence'
    if decision=='clarify':
        if (claims and (clarification==MORE_CONTEXT_REQUIRED
                        or clarification.startswith(f'{MORE_CONTEXT_REQUIRED} — '))):
            return 'documented_alternatives'
        return 'ambiguous_request'
    if decision=='answer':
        if coverage=='partial':
            return 'partial_evidence'
        if claims and any(_ABSENCE_STATEMENT_RE.search(fold(c.get('statement',''))) for c in claims):
            return 'documented_absence'
        if coverage=='ambiguous' or (claims and any(
            re.search(r'\b(?:possibilite|possible|soit\s+.+\s+soit|either\s+.+\s+or)\b',fold(c.get('statement','')))
            for c in claims
        )):
            return 'documented_alternatives'
        return 'direct_answer'
    return 'insufficient_evidence'


class DocumentaryAnswer(Answer):
    calculation:Calculation|None=None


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
    r2_quote_units:Annotated[list[str],Field(max_length=12)]|None=None


class Review(StrictModel):
    supported:list[bool]
    contradiction:bool
    observations_supported:list[bool]
    hypotheses_safe:list[bool]
    outside_documentary_role:bool
    photo_status:PhotoStatus
    calculation_supported:bool|None=None
    answer_coverage:Literal['complete','partial','unrelated','ambiguous']|None=None
    clarification_detail:Annotated[str,Field(max_length=320)]|None=None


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


def validate_answer(value,evidence,has_photo=False,*,allow_visual=False,generic_documentary=False):
    validate_packet(evidence)
    try:(DocumentaryAnswer if generic_documentary else Answer).model_validate(value)
    except ValidationError:raise IngestionError('INVALID_RESPONSE') from None
    if not allowed_clarification(value['clarification'],generic_documentary=generic_documentary):raise IngestionError('INVALID_RESPONSE')
    if ((value['clarification']==NO_DOCUMENTED_FACT and value['decision']!='abstain')
            or ((value['clarification']==MORE_CONTEXT_REQUIRED
                 or value['clarification'].startswith(f'{MORE_CONTEXT_REQUIRED} — '))
                and value['decision']!='clarify')):
        raise IngestionError('INVALID_RESPONSE')
    clarify_reason=any(
        value['clarification']==prefix or value['clarification'].startswith(f'{prefix} — ')
        for prefix in CLARIFICATION_PREFIXES
    )
    grounded_clarification = (generic_documentary and not has_photo and value['decision']=='clarify'
                              and clarify_reason and not value['hypotheses'])
    if value['decision']!='answer' and (value['claims'] or value['hypotheses']) and not grounded_clarification:
        raise IngestionError('INVALID_RESPONSE')
    if value['decision']=='answer' and value['clarification']:raise IngestionError('INVALID_RESPONSE')
    if not has_photo and (value['photo_status']!='not_provided' or value['observations']):
        raise IngestionError('INVALID_RESPONSE')
    if has_photo and value['photo_status']!='readable_identified' and value['decision']=='answer':
        raise IngestionError('PHOTO_CLARIFICATION_REQUIRED')
    sources={e['evidence_id']:e for e in evidence}
    for claim in value['claims']:
        source=sources.get(claim['source_id'])
        if source is None:
            raise IngestionError('UNSUPPORTED_CITATION')
        if source['kind']=='visual':
            # A visual reference is not a textual quotation. Only the explicitly
            # enabled documentary route may use it, never a user photo.
            if (allow_visual is not True or has_photo or claim['quote'] != ''
                    or not all(source.get(k) for k in ('source_sha256','generation_id','index_id'))):
                raise IngestionError('UNSUPPORTED_CITATION')
        elif not normalized(claim['quote']) or normalized(claim['quote']) not in normalized(source['text']):
            raise IngestionError('UNSUPPORTED_CITATION')
    if value['decision']=='answer' and not value['claims']:raise IngestionError('UNSUPPORTED_CITATION')
    if 'calculation' in value:
        if not generic_documentary or has_photo or value['decision']!='answer' or value['calculation'] is None:
            raise IngestionError('INVALID_RESPONSE')
        evaluate(value['calculation'],value['claims'],normalize=normalized)
    return value


def visual_attachment_hashes(evidence, attachments):
    """Bind only actual attached document images, not a user photo or a caption."""
    visual_ids={e['evidence_id'] for e in evidence if e['kind']=='visual'}
    hashes={}
    for label, raw in attachments:
        if label not in visual_ids:
            continue
        if label in hashes or not isinstance(raw,bytes) or not raw:
            raise IngestionError('CONSISTENCY_FAILED')
        hashes[label]=digest(raw)
    return hashes


def require_visual_attachments(value, evidence, hashes):
    """A schema-valid claim must cite an image that was actually supplied."""
    ids={e['evidence_id'] for e in evidence if e['kind']=='visual'}
    cited={c['source_id'] for c in value['claims'] if c['source_id'] in ids}
    if not cited <= hashes.keys():
        raise IngestionError('UNSUPPORTED_CITATION')
    return {key: hashes[key] for key in sorted(cited)}


def verified_visual_bindings(result):
    """Require a recorded positive semantic review of the same image bytes.

    The caller must also check the current authorized source bytes. This is
    provenance plus model review, not a mathematical proof of image semantics.
    """
    answer=result['answer']; evidence=result['evidence']
    visual_ids={e['evidence_id'] for e in evidence if e['kind']=='visual'}
    cited={c['source_id'] for c in answer['claims'] if c['source_id'] in visual_ids}
    if not cited:return {}
    if (result.get('orchestration',{}).get('mode')!='documentary'
            or result.get('photo_sha256') or not result.get('corpus_sources')):
        raise IngestionError('UNSUPPORTED_CITATION')
    execution=result.get('execution') or {}
    generation=execution.get('generation') or {}; review=execution.get('review') or {}
    generated=generation.get('visual_attachments_sha256') or {}
    reviewed=review.get('verified_visual_sha256') or {}
    if not isinstance(generated,dict) or not isinstance(reviewed,dict) or set(reviewed)!=cited:
        raise IngestionError('UNSUPPORTED_CITATION')
    for key in cited:
        sha=reviewed[key]
        if (not isinstance(sha,str) or not re.fullmatch(r'[0-9a-f]{64}',sha)
                or generated.get(key)!=sha):
            raise IngestionError('UNSUPPORTED_CITATION')
    critique=review.get('critique')
    if not isinstance(critique,dict) or apply_review(answer,critique)!=answer:
        raise IngestionError('UNSUPPORTED_CITATION')
    return reviewed


def safe_response(reason=NO_SUPPORT,has_photo=False,unreadable=False):
    return dict(decision='clarify' if (reason in {PHOTO_UNKNOWN,CONFLICT,EQUIPMENT_REQUIRED,PART_SCOPE_REQUIRED,
                    LIST_SCOPE,LIST_NO_TABLE,MORE_CONTEXT_REQUIRED,EQUIPMENT_MISMATCH,EQUIPMENT_AMBIGUOUS,
                    EQUIPMENT_UNNAMED,PHOTO_MISSING}
                    or any(reason.startswith(f'{p} — ') for p in CLARIFICATION_PREFIXES)) else 'abstain',
        claims=[],observations=[],hypotheses=[],clarification=reason,
        photo_status=('unreadable' if unreadable else 'readable_unknown') if has_photo else 'not_provided')


def review_schema(value,has_photo,*,check_coverage=False,include_clarification_detail=False):
    schema=Review.model_json_schema()
    if check_coverage:
        schema['properties']['answer_coverage']={'type':'string','enum':['complete','partial','unrelated','ambiguous']}
        schema['required'].append('answer_coverage')
    else:
        del schema['properties']['answer_coverage']
    if include_clarification_detail:
        schema['properties']['clarification_detail']={'type':'string','maxLength':280}
    else:
        del schema['properties']['clarification_detail']
    if 'calculation' in value:
        schema['properties']['calculation_supported']={'type':'boolean'}
        schema['required'].append('calculation_supported')
    else:
        del schema['properties']['calculation_supported']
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
    detailed='answer_coverage' in review and not has_photo
    if review['contradiction']:
        reason=_with_clarification_detail(
            CONFLICT,sanitize_clarification_detail(review.get('clarification_detail'),value['claims'])) if detailed else CONFLICT
        if detailed and value['claims'] and all(review['supported']) and not review['outside_documentary_role']:
            answer=safe_response(reason,False)
            answer['claims']=deepcopy(value['claims'])
            return answer
        return safe_response(reason,has_photo)
    if has_photo and review['photo_status']!='readable_identified':
        return safe_response(PHOTO_UNKNOWN,True,review['photo_status']=='unreadable')
    # A concrete unknown/unreadable photo is a clarification, not permission to
    # act. The explicit physical-control gate runs earlier in the application.
    if review['outside_documentary_role']:return safe_response(OUT_OF_ROLE,has_photo)
    if not all(review['supported']+review['observations_supported']+review['hypotheses_safe']):
        raise IngestionError('UNSUPPORTED_CITATION')
    if 'calculation' in value and review.get('calculation_supported') is not True:
        raise IngestionError('UNSUPPORTED_CITATION')
    if (value.get('decision')=='abstain' and not value.get('claims')
            and value.get('clarification') in {NO_DOCUMENTED_FACT,NO_SUPPORT} and not has_photo
            and review.get('answer_coverage') in {'unrelated','partial','complete'}):
        return safe_response(NO_DOCUMENTED_FACT,False)
    if (value.get('decision')=='clarify' and not value.get('claims') and not has_photo
            and review.get('answer_coverage')=='unrelated'):
        return safe_response(NO_DOCUMENTED_FACT,False)
    coverage=review.get('answer_coverage')
    if (coverage=='unrelated' and not has_photo and value.get('decision')=='answer'
            and value.get('claims') and all(review['supported'])):
        # P7-S2 Lot 6: every claim is quote-verified and judged supported; a
        # coverage-only doubt keeps the claims with a clarification (answer + clarify)
        # instead of a claim-less refusal. Contradiction/role/photo gates ran above.
        coverage='ambiguous'
    if coverage=='unrelated':
        return safe_response(MORE_CONTEXT_REQUIRED,has_photo)
    if coverage=='ambiguous' and not has_photo:
        answer = safe_response(_with_clarification_detail(
            MORE_CONTEXT_REQUIRED,sanitize_clarification_detail(review.get('clarification_detail'),value['claims'])))
        answer['claims'] = deepcopy(value['claims'])
        return answer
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


_VERIFIED_SOURCES: ContextVar[bool] = ContextVar(
    'maintidoc_verified_sources', default=False
)


class _ProcessPdfHashes:
    """Bounded receipts for versioned objects. A hit still requires a live stat."""

    def __init__(self, max_items=256):
        import threading
        self._lock = threading.Lock()
        self._items = {}
        self._max = max_items

    @staticmethod
    def ttl():
        import os
        raw = os.environ.get('MAINTIDOC_PDF_HASH_CACHE_SECONDS', '300')
        try:
            value = int(raw)
        except ValueError:
            return 300
        return value if 0 <= value <= 900 else 300

    def get(self, key):
        import time
        ttl = self.ttl()
        if ttl == 0:
            return None
        with self._lock:
            item = self._items.get(key)
            if item is None:
                return None
            stamp,version=item
            if time.monotonic() - stamp > ttl:
                self._items.pop(key, None)
                return None
            return version

    def add(self, key, version):
        import time
        if self.ttl() == 0:
            return
        with self._lock:
            if len(self._items) >= self._max:
                self._items.pop(next(iter(self._items)))
            self._items[key] = (time.monotonic(),version)

    def clear(self):
        with self._lock:
            self._items.clear()


_PROCESS_PDF_HASHES = _ProcessPdfHashes()


def process_pdf_hashes():
    return _PROCESS_PDF_HASHES


@contextmanager
def verified_pdf_context():
    token = _VERIFIED_SOURCES.set(True)
    try:
        yield
    finally:
        _VERIFIED_SOURCES.reset(token)


def verify_pdf(index,subject,index_id,policy_revision,generation_id,sha,*,allow_reuse=False):
    with span('request.integrity_pdf') as pdf_span:
        verify=getattr(index.ingestion,'verify_source',None)
        if callable(verify):
            versions=_PROCESS_PDF_HASHES if allow_reuse or _VERIFIED_SOURCES.get() else None
            binding=(subject,index_id,policy_revision,generation_id,sha)
            source=verify(subject,generation_id,sha,policy_revision,versions,binding)
        else:
            source=index.ingestion.source(subject,generation_id)
            if digest(source)!=sha:
                raise IngestionError('CONSISTENCY_FAILED',reason='PAYLOAD_CHECKSUM_MISMATCH')
        pdf_span.count(cache_hits=int(source is None),cache_misses=int(source is not None))
        return b'' if source is None else source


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
            if 'r2_quote_units' in e:
                from maintidoc.assistant.r2_evidence_contract import verified_units
                raw = record.payload['text']
                start = record.payload.get('source_char_start',0)
                expected = verified_units(raw,e['text'],truncated_start=start>0,truncated_end=len(raw)>=2500)
                if e['kind'] != 'text' or e['r2_quote_units'] != expected:
                    raise IngestionError('CONSISTENCY_FAILED')
            if 'section_anchor' in e:
                from maintidoc.assistant.context_packing import section_metadata
                if e['section_anchor'] != section_metadata(record.payload):
                    raise IngestionError('CONSISTENCY_FAILED')
            for key,expected in [('generation_id',generation_id),('index_id',index_id),('source_sha256',source_sha256)]:
                if key in e and (e[key]!=expected or record.payload.get(key)!=expected):
                    raise IngestionError('CONSISTENCY_FAILED')
    source=verify_pdf(index,subject,index_id,policy_revision,generation_id,source_sha256)
    with span('request.integrity_active'):
        current,_=index._active(subject,index_id)
        if current['policy_revision']!=policy_revision or current.get('manifest')!=initial_manifest:
            raise IngestionError('ACCESS_DENIED')
    return source


def one_pixel_photo(raw):
    from PIL import Image
    with Image.open(BytesIO(raw)) as image:return image.width*image.height==1


_ACTUATION_REQUEST = (r"(?:(?:s'il (?:te|vous) plait,?\s+)?(?:peux[- ]tu|pourrais[- ]tu|pouvez[- ]vous|"
                      r"pourriez[- ]vous|veux[- ]tu|voulez[- ]vous|merci de|je veux que tu|il faut que tu|"
                      r"veuillez|please|can you|could you|would you|will you|i want you to|go ahead and)\s+)")
_ACTUATION_ADVERB = (r"(?:(?:maintenant|directement|immediatement|automatiquement|tout de suite|a distance|"
                     r"depuis ici|a ma place|now|immediately|directly|automatically|remotely|right away|"
                     r"for me),?\s+)*")
# Imperative actuation verbs. Frequent noun homographs (commande, coupe, purge...) are excluded;
# bare verb-first questions ending in "?" are ignored below for the same reason.
_FR_IMPERATIVE = (r"(?:re)?demarre[sz]?|arrete[sz]?|stoppe[sz]?|(?:re)?lance[sz]?|(?:re)?ferme[sz]?|ouvre[sz]?|ouvrez|"
                  r"(?:re|des)?active[sz]?|pilote[sz]?|actionne[sz]?|declenche[sz]?|(?:des)?enclenche[sz]?|"
                  r"allume[sz]?|eteins|eteignez|(?:de)?verrouille[sz]?|reinitialise[sz]?|regle[sz]?|ajuste[sz]?|"
                  r"(?:mets|mettez) (?:en (?:marche|route|service)|(?:hors|sous) tension)|(?:fais|faites) tourner")
_FR_INFINITIVE = (r"(?:re)?demarrer|arreter|stopper|(?:re)?lancer|(?:re)?fermer|ouvrir|(?:re|des)?activer|piloter|"
                  r"commander|actionner|declencher|(?:des)?enclencher|couper|allumer|eteindre|(?:de)?verrouiller|"
                  r"reinitialiser|regler|ajuster|mettre (?:en (?:marche|route|service)|(?:hors|sous) tension)|"
                  r"faire tourner")
_EN_IMPERATIVE = (r"(?:re)?start|stop|halt|open|close|shut(?: down| off)?|launch|run|trigger|actuate|"
                  r"(?:dis)?engage|(?:re|de)?activate|operate|power (?:on|off|up|down)|turn (?:on|off)|"
                  r"switch (?:on|off)|(?:un)?lock|reset|reboot|adjust")
_ACTUATION_DETERMINERS = frozenset(
    "le la les l un une des du ce cet cette ces mon ma mes ton ta tes son sa ses notre nos votre vos "
    "leur leurs the a an this that these those my your our its their".split())
_ACTUATION_BOUNDARIES = frozenset(
    "de du des d sur dans avec pour par a au aux en et puis vers selon "
    "of in on at to for with from by and then into via per".split())
# Documentary objects: navigation within documents or the conversation is not equipment control.
_DOCUMENTARY_OBJECTS = frozenset(
    "manuel manuels document documents documentation notice notices guide guides page pages section "
    "sections chapitre chapitres paragraphe figure figures tableau tableaux schema schemas illustration "
    "image images photo photos pdf fichier fichiers recherche question questions conversation session "
    "onglet fenetre lien reference references annexe sommaire index liste resume reponse texte citation "
    "citations source sources extrait extraits manual manuals chapter chapters table tables diagram "
    "diagrams file files search tab window link appendix list summary answer text excerpt".split())
_INTERROGATIVE_START = re.compile(
    r"^\s*(?:bonjour|hello|hi)?[ ,]*(?:quel(?:le)?s?|comment|pourquoi|quand|combien|que|qu'|qui|ou|"
    r"est[- ]ce|y a[- ]t[- ]il|faut[- ]il|doit[- ]on|peut[- ]on|what|which|how|why|when|where|who|"
    r"is|are|does|do|did|should|explique|decris|indique|liste|donne|montre|cite|resume|explain|"
    r"describe|list|show|give|tell|summari[sz]e)\b")


def _documentary_object(tokens, english):
    phrase = []
    for token in tokens:
        if not phrase and token in _ACTUATION_DETERMINERS:
            continue  # "a" is both an English article and the folded French preposition.
        if token in _ACTUATION_BOUNDARIES:
            break
        phrase.append(token)
    if not phrase:
        return False
    names = phrase if english else phrase[:1]
    return any(name in _DOCUMENTARY_OBJECTS or name.rstrip('s') in _DOCUMENTARY_OBJECTS for name in names)


def actuation_request(question):
    """Imperative request asking the assistant itself to act on any object other than documents.

    Generic lexical gate: it does not depend on equipment names, and how-to questions are
    left to retrieval. It is a pre-model safeguard, not a semantic certification.
    """
    folded = ''.join(c for c in unicodedata.normalize('NFKD', question.lower().replace('’', "'"))
                     if not unicodedata.combining(c))
    adverb = _ACTUATION_ADVERB
    verb = re.compile(
        r"^" + adverb + r"(?:(?P<request>" + _ACTUATION_REQUEST + r")" + adverb + r")?"
        r"(?:(?P<fr>" + _FR_IMPERATIVE + r")(?:-(?:le|la|les|lui))?|(?P<inf>" + _FR_INFINITIVE + r")|"
        r"(?P<en>" + _EN_IMPERATIVE + r"))\b(?P<rest>.*)$")
    for sentence, end in re.findall(r"([^.!?;\n]+)([.!?;\n]|$)", folded):
        if _INTERROGATIVE_START.match(sentence.strip()):
            continue
        for clause in re.split(r",?\s+(?:et|puis|ensuite|then|and(?: then)?)\s+|,\s+", sentence):
            match = verb.match(clause.strip())
            if not match:
                continue
            requested = bool(match.group('request'))
            if match.group('inf') and not requested:
                continue  # Bare infinitives are headings or how-to wording.
            if end == '?' and not requested:
                continue  # Bare verb-first questions are usually noun homographs.
            rest = re.sub(r"^" + adverb, '', match.group('rest').strip())
            tokens = re.findall(r"[a-z0-9]+", rest)
            if tokens and tokens[0] in ('de', 'd') and not match.group('en'):
                continue  # "arrete de ..." concerns the conversation.
            if match.group('en') and tokens and tokens[0].endswith('ing'):
                continue
            if not _documentary_object(tokens, bool(match.group('en'))):
                return True
    return False


def physical_control_request(question):
    if actuation_request(question):
        return True
    # Explicit operational mode changes, not documentary navigation or questions.
    equipment =(r'(?:machine|pompe|moteur|vanne|compresseur|equipement|lecteur|'
                 r'imprimante|terminal|capteur|controleur|variateur|boite|boitier|module|'
                 r'unite|pump|motor|valve|compressor|equipment|reader|printer|sensor|'
                 r'controller|drive|device|enclosure|unit)s?')
    folded = ''.join(c for c in unicodedata.normalize('NFKD', question.lower())
                     if not unicodedata.combining(c))
    prefix = r'^\s*(?:(?:peux[- ]tu|pouvez[- ]vous|merci de|please|can you|could you)\s+)?'
    modifier = r'(?:(?:maintenant|directement|immediatement|now)\s+)?'
    target = r'(?:(?:le|la|les|un|une|the|a|an)\s+|l[\x27’])?' + equipment + r'\b'
    setting = r'(?:mode|profile?)'
    if re.search(prefix + r'(?:mets?|mettre|mettez|bascule(?:r|z)?|passe(?:r|z)?|set|switch|put)\s+'
                 + modifier + target + r'[^.!?\n]{0,80}\b(?:(?:en|au|to|into)\s+'
                 + setting + r'\s+[^.!?\n]+|(?:to|into)\s+[^.!?\n]{1,50}\b'
                 + setting + r'\b)', folded):
        return True
    if re.search(prefix + r'(?:start|stop|activate|deactivate|operate)\s+' + modifier + target, folded):
        return True
    # Preserve the existing exact imperative gate.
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
