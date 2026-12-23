"""Documentary graph and optional P4-S3 trusted real maintenance adapter."""
from contextlib import ExitStack
from datetime import datetime, timezone
from copy import deepcopy
import json
import os
import sys
from pathlib import Path
import time
from uuid import uuid4

from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.runnables import RunnableLambda
import yaml

from maintidoc.observability import observed, span, correlation_id, track_passages, ACTIVE
from maintidoc.assistant.budget import Budget, scope
# Maximum age of a coalesced graph authorization check (no model/MCP call between).
AUTHORIZATION_COALESCE_SECONDS = 2.0
from maintidoc.assistant.service_bindings import request_service_bindings
from maintidoc.assistant.grounding import (Answer, DocumentaryAnswer, EQUIPMENT_REQUIRED, PART_SCOPE_REQUIRED, PHOTO_MISSING, PHOTO_UNKNOWN,
                                         NO_SUPPORT, OUT_OF_ROLE, CITATION_REJECTED, safe_response, validate_answer)
from maintidoc.assistant.candidate_ranking import unscoped_part_lookup
from maintidoc.assistant.orchestration import Ports, ReviewedSubset, StrictDocumentaryResult, TicketDraft, build_graph
from maintidoc.ingestion.model import IngestionError, digest
from maintidoc.assistant.sessions import SessionStore, draft_digest
from maintidoc.security.artifacts import PRIVATE,write_text,write_bytes


def _runtime_paths(app, *, extra_files=()):
    paths = list(Path(__file__).parent.glob('*.py')) + list((app.ROOT / 'prompts').glob('*.yaml')) + [Path(app.__file__)]
    paths += list((Path(__file__).parent.parent / 'maintenance').glob('*.py'))
    paths += list(extra_files or getattr(app, 'EXTRA_RUNTIME_FILES', ()))
    ui = app.ROOT / 'scripts/phase1/assistant_ui.py'
    if ui.is_file():
        paths.append(ui)
    maintenance_ui = app.ROOT / 'scripts/phase1/maintenance_ui.py'
    if maintenance_ui.is_file():
        paths.append(maintenance_ui)
    return sorted({Path(p).resolve() for p in paths if Path(p).is_file()}, key=str)


def _runtime_code_hashes(paths):
    return {str(p): digest(p.read_bytes()) for p in paths}


def _runtime_identity_payload(app, code_hashes):
    from importlib.metadata import version
    return dict(
        code=code_hashes,
        versions={n: version(n) for n in ['langgraph', 'langchain-core', 'langgraph-checkpoint-sqlite', 'pydantic']},
        vlm=app.MODEL,
        documentary_profile=getattr(app, "DOCUMENTARY_PROFILE_FINGERPRINT", None),
        candidate_retrieval=bool(getattr(app, 'CANDIDATE_RETRIEVAL', False)),
        qwen_first=bool(getattr(app, 'QWEN_FIRST', False)),
    )


class RuntimeIdentitySnapshot:
    """Immutable runtime identity frozen at server/qualification start."""

    def __init__(self, *, runtime_stamp, code_hashes, versions, vlm, candidate_retrieval, qwen_first, captured_at_utc,
                 extra_files=(), inference_fingerprint=None):
        self.runtime_stamp = runtime_stamp
        self.code_hashes = dict(code_hashes)
        self.versions = dict(versions)
        self.vlm = vlm
        self.candidate_retrieval = bool(candidate_retrieval)
        self.qwen_first = bool(qwen_first)
        self.captured_at_utc = captured_at_utc
        self.extra_files = tuple(Path(p).resolve() for p in extra_files)
        self.inference_fingerprint = inference_fingerprint

    def public_summary(self, *, drift_detected=False, changed_files_count=0):
        return {
            'status': 'drift_detected' if drift_detected else 'stable',
            'runtime_stamp': self.runtime_stamp,
            'inference_fingerprint': self.inference_fingerprint,
            'drift_detected': bool(drift_detected),
            'changed_files_count': int(changed_files_count),
            'captured_at_utc': self.captured_at_utc,
            'candidate_retrieval': self.candidate_retrieval,
            'qwen_first': self.qwen_first,
        }


def compute_runtime_identity(app, *, extra_files=()):
    from maintidoc.assistant.sessions import checksum
    paths = _runtime_paths(app, extra_files=extra_files)
    code_hashes = _runtime_code_hashes(paths)
    payload = _runtime_identity_payload(app, code_hashes)
    return RuntimeIdentitySnapshot(
        runtime_stamp=checksum(payload),
        code_hashes=code_hashes,
        versions=payload['versions'],
        vlm=payload['vlm'],
        candidate_retrieval=payload['candidate_retrieval'],
        qwen_first=payload['qwen_first'],
        captured_at_utc=datetime.now(timezone.utc).isoformat(),
        extra_files=extra_files,
        inference_fingerprint=payload['documentary_profile'],
    )


def freeze_runtime_identity(app, *, extra_files=()):
    """Capture an immutable identity snapshot at startup."""
    return compute_runtime_identity(app, extra_files=extra_files)


def check_runtime_drift(snapshot, app):
    """Compare on-disk runtime files against the frozen startup snapshot.

    Never mutates the snapshot; returns explicit drift diagnostics without
    exposing raw file contents or secrets.
    """
    current_paths = _runtime_paths(app, extra_files=snapshot.extra_files)
    current_hashes = _runtime_code_hashes(current_paths)
    all_keys = sorted(set(snapshot.code_hashes) | set(current_hashes))
    changed = [k for k in all_keys if snapshot.code_hashes.get(k) != current_hashes.get(k)]
    drift = bool(changed)
    summary = snapshot.public_summary(drift_detected=drift, changed_files_count=len(changed))
    if drift:
        root = Path(app.ROOT).resolve()
        rel_changed = []
        for item in changed:
            p = Path(item)
            try:
                rel_changed.append(str(p.relative_to(root)).replace('\\', '/'))
            except ValueError:
                rel_changed.append(p.name)
        summary['changed_files'] = rel_changed
    return summary


def runtime_stamp(app):
    frozen = getattr(app, 'RUNTIME_IDENTITY', None)
    if isinstance(frozen, RuntimeIdentitySnapshot):
        return frozen.runtime_stamp
    from importlib.metadata import version
    from maintidoc.assistant.sessions import checksum
    paths=list(Path(__file__).parent.glob('*.py'))+list((app.ROOT/'prompts').glob('*.yaml'))+[Path(app.__file__)]
    paths+=list((Path(__file__).parent.parent/'maintenance').glob('*.py'))
    paths+=list(getattr(app,'EXTRA_RUNTIME_FILES',()))
    ui=app.ROOT/'scripts/phase1/assistant_ui.py'
    if ui.is_file():paths.append(ui)
    maintenance_ui=app.ROOT/'scripts/phase1/maintenance_ui.py'
    if maintenance_ui.is_file():paths.append(maintenance_ui)
    return checksum(dict(code={str(p):digest(p.read_bytes()) for p in paths},
                         versions={n:version(n) for n in ['langgraph','langchain-core','langgraph-checkpoint-sqlite','pydantic']},
                         documentary_profile=getattr(app, "DOCUMENTARY_PROFILE_FINGERPRINT", None),
                         vlm=app.MODEL, candidate_retrieval=bool(getattr(app, 'CANDIDATE_RETRIEVAL', False)),
                         qwen_first=bool(getattr(app, 'QWEN_FIRST', False))))


def session_store(app):return getattr(app,'SESSION_STORE',None) or SessionStore(getattr(app,'SESSION_ROOT',app.ROOT/'data/agentic_sessions'))


def session_guard(app,document,result):
    if result.get('orchestration',{}).get('history_mode')=='REAL_MCP_DEMO':
        from maintidoc.maintenance.workflow import configured_bridge
        if result['orchestration'].get('maintenance_user')!=app.SUBJECT:raise IngestionError('ACCESS_DENIED')
        configured_bridge(app).check_access(result['request']['equipment_id'],
            result['orchestration']['maintenance_epoch'])
    if 'corpus_sources' in result:
        return app.authorize_result(document,result)
    index=app.service(document)
    source=app.authorize_result(document,result,index)
    _,principal=index._active(app.SUBJECT,result['index_id'])
    if sorted(principal.groups)!=result['execution']['subject_groups']:
        raise IngestionError('ACCESS_DENIED')
    return source


def saved_sessions(document,corpus_mode=False,*,app=None):
    if app is None:import assistant_service as app
    from maintidoc.assistant.corpus import CORPUS_SHA
    return session_store(app).list(app.SUBJECT,CORPUS_SHA if corpus_mode else document['sha256'])


@observed('session.load')
def load_session(document,session_id,*,app=None,terminal_read=False):
    ACTIVE.get().session(session_id)
    if app is None:import assistant_service as app
    return session_store(app).load(app.SUBJECT,session_id,
        lambda result:session_guard(app,document,result),runtime_stamp(app),terminal_read=terminal_read)


@observed('session.load')
@request_service_bindings
def load_session_with_sources(document, session_id, *, app=None):
    """Return bytes from the final mandatory session guard for immediate display.

    This is not a cache: every load still runs all store guards, current
    source authority, receipt and checkpoint validation. Never reuse this
    snapshot on another Streamlit rerun or request.
    """
    ACTIVE.get().session(session_id)
    if app is None:
        import assistant_service as app
    source = None

    def guard(result):
        nonlocal source
        source = session_guard(app, document, result)

    result = session_store(app).load(app.SUBJECT, session_id, guard, runtime_stamp(app))
    if source is None:
        raise IngestionError('CONSISTENCY_FAILED')
    return result, source


@observed('session.edit')
def edit_session(document,session_id,revision,draft):
    ACTIVE.get().session(session_id)
    import assistant_service as app
    return session_store(app).change(app.SUBJECT,session_id,revision,
        lambda result:session_guard(app,document,result),runtime_stamp(app),draft=draft)


@observed('session.approve')
def approve_session(document,session_id,revision,expected_digest):
    ACTIVE.get().session(session_id)
    import assistant_service as app
    return session_store(app).change(app.SUBJECT,session_id,revision,
        lambda result:session_guard(app,document,result),runtime_stamp(app),approve_digest=expected_digest)


def unavailable_history(request):
    raise IngestionError('HISTORY_UNAVAILABLE')


@observed('request.documentary')
@request_service_bindings
def ask_workflow(document, question, visual_query='', photo_sha=None, pages=3, images=1,
                 context=4096, progress=lambda _: None, *, equipment_id=None,
                 history_provider=None, history_mode='UNAVAILABLE', documentary_only=False, corpus_mode=False,
                 maintenance_bridge=None, ticket_requested=True, conversation_context=None, app=None):
    # Import only after the existing application has initialized its local paths.
    if app is None:import assistant_service as app
    if (type(corpus_mode) is not bool or (corpus_mode and not documentary_only and maintenance_bridge is None)
        or type(ticket_requested) is not bool or type(documentary_only) is not bool or not isinstance(question,str) or not question.strip() or len(question)>2000
        or not isinstance(visual_query,str) or len(visual_query)>500
        or type(pages) is not int or not 1<=pages<=5 or type(images) is not int or not 0<=images<=2
        or context not in {4096,6144,8192} or (photo_sha and images<1)
        or (equipment_id is not None and not isinstance(equipment_id,str))
        or (conversation_context is not None and (not isinstance(conversation_context,str) or len(conversation_context)>600))):
        raise IngestionError('INVALID_REQUEST')
    if maintenance_bridge is not None:
        from maintidoc.maintenance.workflow import Bridge
        if (not isinstance(maintenance_bridge,Bridge) or documentary_only or history_provider is not None
            or maintenance_bridge.user_id!=app.SUBJECT):raise IngestionError('INVALID_REQUEST')
        history_provider=maintenance_bridge.history
        history_mode='REAL_MCP_DEMO'
    sources=None;corpus_status=None
    if corpus_mode:
        from maintidoc.assistant.corpus import open_sources, CORPUS_SHA
        # Reactive local UI prewarms and initializes stores before the form is
        # enabled. Still read and authorize the current corpus on every turn.
        # Do not run docker compose up / initialize schema on each question.
        if app is sys.modules.get('assistant_service') and os.environ.get('MAINTIDOC_REACTIVE_UI') == '1':
            sources,corpus_status=open_sources(app,start_stores=False)
        else:
            sources,corpus_status=open_sources(app)
        first=sources[0];document=first['document'];job=first['job'];index=first['index']
        row=first['row'];principal=first['principal'];session_source=CORPUS_SHA
        folder=Path(getattr(app,'EXECUTION_ROOT',app.ROOT/'data/presentation/corpus_runs'))/uuid4().hex
    else:
        document=app.current_document(document)
        job=app.state(document)
        if not job or job.get('status')!='INDEXED':
            raise IngestionError('DOCUMENT_NOT_INDEXED')
        index=app.ready_service(document)
        row,principal=index._active(app.SUBJECT,job['index_id'])
        session_source=document['sha256']
        folder=app.job_directory(document)/'agentic_runs'/uuid4().hex
    started=time.monotonic()
    folder.mkdir(parents=True)
    if not PRIVATE.get():
        import shutil
        snapshot=folder/'code';snapshot.mkdir()
        for path in [Path(__file__),Path(__file__).with_name('orchestration.py'),
                     Path(__file__).with_name('budget.py'),Path(__file__).with_name('grounding.py'),Path(__file__).with_name('sessions.py'),
                     Path(app.__file__),app.ROOT/'scripts/phase1/assistant_ui.py']:
            if path.is_file():shutil.copy2(path,snapshot/path.name)
    budget=Budget(); prepared={}; attachments=[]; generation={}; verification={}
    if ACTIVE.get() is not None:
        ACTIVE.get().tag(route='photo' if photo_sha else ('documentary' if documentary_only else 'maintenance'))
    generic_documentary = (corpus_mode and documentary_only
                           and getattr(app, 'CANDIDATE_GENERIC_RANKING', False) is True)
    part_scope_required = (not generic_documentary and corpus_mode and documentary_only and not photo_sha and not visual_query.strip()
                           and not (equipment_id or '').strip() and unscoped_part_lookup(question))
    # P02b (CHG-0462): a question about an attached image with no image attached is
    # clarified before retrieval; no model or equipment is named from the documents.
    from maintidoc.assistant.photo_reference import refers_to_attached_image
    photo_missing = not photo_sha and documentary_only and refers_to_attached_image(question)
    result=dict(correlation_id=correlation_id(),question=question,source_sha256=session_source,photo_sha256=photo_sha,
                index_id=job['index_id'],policy_revision=row['policy_revision'],evidence=[],
                request=dict(visual_query=visual_query,pages=pages,images=images,context=context,
                             equipment_id=equipment_id,documentary_only=documentary_only),status='RUNNING')
    if corpus_mode:
        from maintidoc.assistant.corpus import manifest
        result.update(corpus_sources=manifest(sources),corpus_status=corpus_status)
        result['request']['corpus_mode']=True
    stack=ExitStack(); gpu_started=False
    prompt_path=app.ROOT/'prompts/ticket_draft_v1.yaml'
    with span('request.prompt_config'):
        prompt_bytes=prompt_path.read_bytes(); prompt_hash=digest(prompt_bytes)
        config=yaml.safe_load(prompt_bytes)
        if (config.get('id')!='ticket_draft_v1' or type(config.get('version')) is not int or config['version']!=1
            or config.get('mode')!='deterministic' or config.get('description_template')!='{statements}'
            or config.get('title')!='Demande de revue documentaire maintenance'):
            raise IngestionError('MODEL_UNAVAILABLE')
    write_bytes(folder/prompt_path.name,prompt_bytes)
    template=PromptTemplate.from_template(config['description_template'])
    parser=PydanticOutputParser(pydantic_object=TicketDraft)
    last_authorization = {'key': None, 'at': 0.0}
    @observed('request.authorization')
    def authorize(request):
        from maintidoc.assistant.grounding import verified_pdf_context
        if request.user_id!=app.SUBJECT or set(request.groups)!=set(principal.groups):return False
        # R10: the graph checks authority before and after every node. A node's
        # post-check and the next node's pre-check are back to back: when no
        # model/MCP call ran and the evidence packet is unchanged since the last
        # full check (bounded age), that check still holds. Checks bracketing
        # every model call, retrieval and persistence remain full live checks.
        key = (budget.model, budget.mcp, len(result.get('evidence') or ()),
               tuple(e.get('evidence_id') for e in result.get('evidence') or ()),
               bool(maintenance_bridge is not None and (equipment_id or '').strip()))
        if (key == last_authorization['key']
                and time.monotonic() - last_authorization['at'] <= AUTHORIZATION_COALESCE_SECONDS):
            ACTIVE.get().count(cache_hits=1)
            return True
        from maintidoc.assistant.corpus import coalesce_reauthorization_enabled, revision_check
        if corpus_mode and coalesce_reauthorization_enabled():
            # P02b (CHG-0466, owner decision): sources were fully verified when opened
            # and the packet inside retrieval; in-graph brackets re-read live authority
            # only. Both end-of-job full checks and the display check are unchanged.
            revision_check(app,result)
        else:
            with verified_pdf_context():
                app.authorize_result(document,result,index)
        if maintenance_bridge is not None and (equipment_id or '').strip():
            maintenance_bridge.check_access(equipment_id,maintenance_bridge.epoch)
        last_authorization.update(key=key, at=time.monotonic())
        return True
    def assess(request):
        if app.physical_control_request(question):return 'refused'
        if part_scope_required or photo_missing:return 'clarify'
        if photo_sha:
            entry=next((p for p in app.registered_images() if p['sha256']==photo_sha),None)
            if entry is None:raise IngestionError('ACCESS_DENIED')
            if app.one_pixel_photo(app.read_registered_image(entry)):return 'clarify'
        return 'ready'
    def retrieve(request):
        nonlocal attachments,prepared
        if corpus_mode:
            from maintidoc.assistant.corpus import prepare
            from maintidoc.assistant import issue_catalogue
            for_listing=not generic_documentary and not photo_sha and issue_catalogue.requested(question)
            retrieval_query = question
            if isinstance(conversation_context, str) and conversation_context.strip():
                hint = ' '.join(conversation_context.split())[:300]
                retrieval_query = f'{question.strip()} ({hint})'[:1000]
            prepared,attachments=prepare(app,sources,result,retrieval_query,visual_query,photo_sha,pages,images,context,folder,progress,
                for_listing=for_listing)
            if for_listing:
                progress('Lecture des tableaux après recherche globale dans tous les index autorisés…')
                result['listing']=issue_catalogue.plan(app,sources,question)
                prepared['evidence']=result['listing']['evidence'][:3]
                prepared.setdefault('context_selection',{}).update(list_policy='extractive_issue_catalogue_v1',
                    pages=result['listing'].get('pages',[]),rows=len(result['listing']['items']),
                    searched_index_count=len(sources))
        else:
            prepared,attachments=app.ask(document,question,visual_query,photo_sha,pages,images,context,
                                         progress=progress,prepare_only=True)
            if (prepared['index_id']!=result['index_id'] or
                prepared['policy_revision']!=result['policy_revision']):
                raise IngestionError('ACCESS_DENIED')
        result['evidence']=prepared['evidence']
        if 'context_selection' in prepared:result['context_selection']=prepared['context_selection']
        return result['evidence']
    def start_gpu():
        nonlocal gpu_started
        if not gpu_started:
            from filelock import FileLock
            stack.enter_context(app.gpu_session(index))
            # LangGraph may run nodes on different worker threads; the owner of
            # this ExitStack releases the shared lock after graph invocation.
            with span('runtime.gpu_file_lock'):
                from maintidoc.config import get_runtime_settings
                gpu_lock = get_runtime_settings().gpu_lock
                gpu_lock.parent.mkdir(parents=True, exist_ok=True)
                stack.enter_context(FileLock(str(gpu_lock),timeout=60,thread_local=False))
            if (photo_sha or generic_documentary) and prepared.get('execution', {}).get('placement') == 'cuda':
                app.release_cuda_worker()
            ready = getattr(app,'qwen_ready',None) if generic_documentary else None
            resident = False
            if callable(ready):
                try:
                    resident = ready(context,timeout=2)
                except IngestionError:
                    pass
            if not resident:
                app.ensure_ollama()
            gpu_started=True
    def _multi_doc_titles(evidence):
        if not corpus_mode:
            return {}
        ev_shas = {item.get('source_sha256') for item in evidence if item.get('source_sha256')}
        if len(ev_shas) <= 1:
            return {}
        titles = {}
        for src in sources:
            sha_i = src['document']['sha256']
            if sha_i not in ev_shas:
                continue
            try:
                els = src['index'].ingestion.report(app.SUBJECT, src['job']['generation_id'],
                                                    pages=[1]).get('elements', [])
            except Exception:
                continue
            p1 = [e for e in els if e.get('page') == 1 and isinstance(e.get('text'), str) and e['text'].strip()]
            for cand_el in p1[:3]:
                txt = ' '.join(cand_el['text'].strip().split())
                if 4 <= len(txt) <= 100 and txt[-1] not in '.?!':
                    titles[sha_i] = txt
                    break
        return titles

    def generate(request,evidence):
        nonlocal generation
        if 'diagram_answer' in prepared:
            generation=dict(mode='extractive_diagram_label',model_chat_calls=0,prompt_sha256={})
            return deepcopy(prepared['diagram_answer'])
        if 'listing' in result:
            from maintidoc.assistant.issue_catalogue import answer
            generation=dict(mode='extractive_issue_catalogue_v1',model_chat_calls=0,prompt_sha256={})
            return answer(result['listing'])
        start_gpu();progress('Synthèse documentaire locale…')
        options = {'generic_documentary': True} if generic_documentary else {}
        if (documentary_only and not photo_sha and not attachments
                and getattr(app, 'CANDIDATE_COMPACT_DOCUMENTARY', False) is True
                and (prepared.get('execution', {}).get('candidate_scoped_route') == 'fast'
                     or prepared.get('execution', {}).get('candidate_route') == 'generic')):
            options['compact_documentary'] = True
            if getattr(app, 'CANDIDATE_LINKED_QUOTES', False) is True:
                options['linked_quotes'] = True
        if isinstance(conversation_context, str) and conversation_context.strip():
            options['conversation_context'] = conversation_context.strip()
        from maintidoc.assistant.context_packing import document_titles_context
        with document_titles_context(_multi_doc_titles(evidence)):
            value,generation=app.generate(question,evidence,attachments,context,bool(photo_sha),folder,candidate_only=True,**options)
        # Strict JSON decoding occurs before the LangChain parser, preserving P2's
        # refusal of malformed JSON rather than accepting partial JSON repairs.
        model=DocumentaryAnswer if generic_documentary and not photo_sha else Answer
        parsed=PydanticOutputParser(pydantic_object=model).parse(json.dumps(value)).model_dump(exclude_unset=True)
        if generic_documentary and documentary_only and not photo_sha and not attachments:
            # P02 (CHG-0411): a no-claim abstention over an EXPLICIT documented absence
            # becomes an extractive answer; the independent critic still reviews it.
            from maintidoc.assistant.grounding import MAX_QUOTE_SCHEMA_LEN, MAX_STATEMENT_LEN
            from maintidoc.assistant.semantic_grounding import apply_documented_absence_rescue
            parsed,rescue=apply_documented_absence_rescue(question,parsed,evidence,
                                                          max_statement=MAX_STATEMENT_LEN,max_quote=MAX_QUOTE_SCHEMA_LEN)
            if rescue['applied']:
                generation=dict(generation,documented_absence_rescue=rescue)
        return parsed
    def review(request,answer,evidence):
        nonlocal verification
        if 'diagram_answer' in prepared:
            verified = validate_answer(answer, evidence, has_photo=True)
            if verified != prepared['diagram_answer']:
                raise IngestionError('CONSISTENCY_FAILED')
            verification = dict(mode='deterministic_diagram_validation', prompt_sha256={},
                                critique=dict(supported=[True], contradiction=False, observations_supported=[True],
                                              hypotheses_safe=[], outside_documentary_role=False,
                                              photo_status='readable_identified'))
            return verification['critique']
        if 'listing' in result:
            from maintidoc.assistant.issue_catalogue import answer as extractive_answer
            if answer!=extractive_answer(result['listing']):raise IngestionError('CONSISTENCY_FAILED')
            verification=dict(mode='deterministic_extract_validation',prompt_sha256={},critique=dict(
                supported=[True]*len(answer['claims']),contradiction=False,observations_supported=[],
                hypotheses_safe=[],outside_documentary_role=False,photo_status='not_provided'))
            return verification['critique']
        progress('Vérification des références…')
        review_options = {'check_completeness': True} if generation.get('linked_quotes') is True else {}
        if generic_documentary:
            review_options.update(generic_documentary=True, check_completeness=True)
        if isinstance(conversation_context, str) and conversation_context.strip():
            review_options['conversation_context'] = conversation_context.strip()
        from maintidoc.assistant.context_packing import document_titles_context
        from maintidoc.assistant.r2_claim_verification import eligible
        strict = (os.environ.get('MAINTIDOC_R2_CLAIM_VERIFICATION') == '1' and documentary_only
                  and eligible(evidence, attachments, bool(photo_sha), generic=generic_documentary))
        if strict:
            from maintidoc.assistant.r2_claim_verification import complete_quotes, may_repair, supported_answer
            from maintidoc.assistant.grounding import CONFLICT
            from maintidoc.assistant.r2_evidence_contract import reviewable_claims, clearly_incomplete
            v3 = (os.environ.get('MAINTIDOC_R2_EVIDENCE_CONTRACT') == '1'
                  and any('r2_quote_units' in e for e in evidence))
            with document_titles_context(_multi_doc_titles(evidence)):
                def strict_review(candidate):
                    if v3:
                        candidate = reviewable_claims(candidate,evidence)
                        if not candidate['claims']:
                            return None,'partial',dict(critique={},prompt_sha256=generation['prompt_sha256'])
                    else:
                        candidate = complete_quotes(candidate, evidence)
                    _, meta = app.review_value(question,candidate,evidence,attachments,context,False,folder,
                                               r2_strict=True,**review_options)
                    if meta['prompt_sha256'] != generation['prompt_sha256']:
                        raise IngestionError('CONSISTENCY_FAILED')
                    verified, outcome = supported_answer(candidate,meta['critique'])
                    if v3 and verified is not None and verified['decision']=='answer':
                        if clearly_incomplete(question,verified['claims']):
                            verified,outcome = None,'partial'
                        elif len(verified['claims']) != len(candidate['claims']):
                            # Coverage assigned to a draft may not be copied
                            # onto its surviving subset. Use a separate input.
                            if budget.model < 6:
                                coverage = app.coverage_value(question,verified,context)
                                meta['r2_subset_coverage'] = coverage
                                if coverage != 'complete':
                                    verified,outcome = None,coverage
                            else:
                                verified,outcome = None,'coverage_unverified'
                    return verified, outcome, meta

                verified, outcome, verification = strict_review(answer)
                if verified is None and may_repair(outcome,budget.model):
                    previous_outcome = outcome
                    try:
                        repaired, retry_generation = app.generate(
                            question,evidence,attachments,context,False,folder,candidate_only=True,
                            r2_repair=True,conversation_context=conversation_context)
                        if retry_generation['prompt_sha256'] != generation['prompt_sha256']:
                            raise IngestionError('CONSISTENCY_FAILED')
                        if repaired['decision'] == 'answer':
                            verified,outcome,verification = strict_review(repaired)
                        else:
                            outcome = 'nonanswer'
                    except IngestionError as error:
                        if error.code not in {'INVALID_RESPONSE','UNSUPPORTED_CITATION'}:
                            raise
                        outcome = 'invalid_repair'
                    verification['r2_repair'] = dict(previous_outcome=previous_outcome,outcome=outcome)
                if verified is None:
                    critique = verification['critique']
                    reason = OUT_OF_ROLE if critique.get('outside_documentary_role') else CONFLICT if critique.get('contradiction') else NO_SUPPORT
                    verified = safe_response(reason)
                verification['r2_coverage_outcome'] = outcome
                return StrictDocumentaryResult(verified)

        with document_titles_context(_multi_doc_titles(evidence)):
            try:
                checked_initial,verification=app.review_value(question,answer,evidence,attachments,context,bool(photo_sha),folder,**review_options)
            except IngestionError as error:
                from maintidoc.assistant.semantic_grounding import check_answer_semantics, recovery_hint_for
                sem = (check_answer_semantics(question, answer, evidence, has_photo=bool(photo_sha))
                       if (error.code == 'UNSUPPORTED_CITATION' and documentary_only and not photo_sha
                           and answer.get('decision') == 'answer') else None)
                if (sem is None or sem.ok or budget.model > 4):
                    raise
                recovery_started = time.perf_counter()
                calls_before = budget.model
                category = sem.primary_category
                hint = recovery_hint_for(category)
                options = {'generic_documentary': True} if generic_documentary else {}
                if (documentary_only and not photo_sha and not attachments
                        and getattr(app, 'CANDIDATE_COMPACT_DOCUMENTARY', False) is True
                        and (prepared.get('execution', {}).get('candidate_scoped_route') == 'fast'
                             or prepared.get('execution', {}).get('candidate_route') == 'generic')):
                    options['compact_documentary'] = True
                if isinstance(conversation_context, str) and conversation_context.strip():
                    options['conversation_context'] = conversation_context.strip()
                options['recovery_hint'] = hint
                try:
                    repaired, retry_gen = app.generate(
                        question, evidence, attachments, context, False, folder,
                        candidate_only=True, **options)
                except IngestionError as gen_err:
                    if gen_err.code not in {'INVALID_RESPONSE', 'UNSUPPORTED_CITATION'}:
                        raise
                    verification = dict(
                        prompt_sha256=generation['prompt_sha256'],
                        recovery=dict(attempted=True, strategy='targeted_regeneration',
                                      reason_category=category,
                                      model_calls_added=budget.model - calls_before,
                                      latency_seconds=round(time.perf_counter() - recovery_started, 6),
                                      improved=False, fallback='validation_refusal'))
                    raise error from None
                if retry_gen['prompt_sha256'] != generation['prompt_sha256']:
                    raise IngestionError('CONSISTENCY_FAILED')
                if repaired.get('decision') != 'answer' and not repaired.get('claims'):
                    verification = dict(
                        prompt_sha256=generation['prompt_sha256'],
                        critique=dict(supported=[], contradiction=False, observations_supported=[],
                                      hypotheses_safe=[], outside_documentary_role=False,
                                      photo_status='not_provided'),
                        recovery=dict(attempted=True, strategy='targeted_regeneration',
                                      reason_category=category,
                                      model_calls_added=budget.model - calls_before,
                                      latency_seconds=round(time.perf_counter() - recovery_started, 6),
                                      improved=True, fallback='repaired_nonanswer'))
                    return StrictDocumentaryResult(repaired)
                if budget.model >= 6:
                    raise error from None
                repaired_checked, verification = app.review_value(
                    question, repaired, evidence, attachments, context, False, folder, **review_options)
                if verification['prompt_sha256'] != generation['prompt_sha256']:
                    raise IngestionError('CONSISTENCY_FAILED')
                verification['recovery'] = dict(
                    attempted=True, strategy='targeted_regeneration',
                    reason_category=category,
                    model_calls_added=budget.model - calls_before,
                    latency_seconds=round(time.perf_counter() - recovery_started, 6),
                    improved=repaired_checked.get('decision') in {'answer', 'clarify', 'abstain'})
                return StrictDocumentaryResult(repaired_checked)
            # Bounded completeness recovery for numbered procedures/lists when < 50% of steps were covered.
            if (documentary_only and not photo_sha and checked_initial.get('decision') == 'answer'
                    and budget.model <= 4 and 'recovery' not in verification
                    and any(i.get('category') == 'incomplete_list'
                            for i in (verification.get('semantic_checks') or {}).get('issues', []))):
                from maintidoc.assistant.semantic_grounding import recovery_hint_for
                rec_start = time.perf_counter()
                calls_before = budget.model
                options = {'generic_documentary': True} if generic_documentary else {}
                if isinstance(conversation_context, str) and conversation_context.strip():
                    options['conversation_context'] = conversation_context.strip()
                options['recovery_hint'] = recovery_hint_for('incomplete_list')
                try:
                    expanded, retry_gen = app.generate(
                        question, evidence, attachments, context, False, folder,
                        candidate_only=True, **options)
                    if (retry_gen['prompt_sha256'] == generation['prompt_sha256']
                            and expanded.get('decision') == 'answer'
                            and len(expanded.get('claims', [])) > len(checked_initial.get('claims', []))
                            and budget.model < 6):
                        exp_checked, exp_ver = app.review_value(
                            question, expanded, evidence, attachments, context, False, folder, **review_options)
                        if (exp_ver['prompt_sha256'] == generation['prompt_sha256']
                                and exp_checked.get('decision') == 'answer'
                                and len(exp_checked.get('claims', [])) > len(checked_initial.get('claims', []))):
                            exp_ver['recovery'] = dict(
                                attempted=True, strategy='incomplete_list_regeneration',
                                reason_category='incomplete_list',
                                model_calls_added=budget.model - calls_before,
                                latency_seconds=round(time.perf_counter() - rec_start, 6),
                                improved=True)
                            verification = exp_ver
                            return StrictDocumentaryResult(exp_checked)
                except IngestionError as rec_err:
                    if rec_err.code not in {'INVALID_RESPONSE', 'UNSUPPORTED_CITATION'}:
                        raise
                from maintidoc.assistant.grounding import MAX_CLAIMS, MAX_QUOTE_SCHEMA_LEN, MAX_STATEMENT_LEN
                from maintidoc.assistant.semantic_grounding import extractive_step_claims
                critique = verification.get('critique') or {}
                supported = critique.get('supported')
                base = None
                if (isinstance(supported, list) and len(supported) == len(checked_initial.get('claims', []))
                        and critique.get('contradiction') is False
                        and critique.get('outside_documentary_role') is False
                        and 'retained_claim_indices' not in verification
                        and not checked_initial.get('observations') and not checked_initial.get('hypotheses')):
                    kept = [c for c, ok in zip(checked_initial['claims'], supported) if ok is True]
                    if kept:
                        base = dict(checked_initial, claims=kept)
                extra = extractive_step_claims(question, base, evidence, max_claims=MAX_CLAIMS,
                                               max_quote=MAX_QUOTE_SCHEMA_LEN,
                                               max_statement=MAX_STATEMENT_LEN) if base else []
                verification['recovery'] = dict(
                    attempted=True, strategy='incomplete_list_regeneration',
                    reason_category='incomplete_list',
                    model_calls_added=budget.model - calls_before,
                    latency_seconds=round(time.perf_counter() - rec_start, 6),
                    improved=bool(extra),
                    fallback='procedure_extractive_completion' if extra else 'keep_initial_verified',
                    extractive_steps_added=len(extra))
                if extra:
                    # R10: byte-exact source steps; validate_answer re-checks every quote.
                    completed = dict(base, claims=[*base['claims'], *extra])
                    return StrictDocumentaryResult(completed)
        if verification['prompt_sha256']!=generation['prompt_sha256']:
            raise IngestionError('CONSISTENCY_FAILED')
        if 'retained_claim_indices' in verification:
            return ReviewedSubset(tuple(verification['retained_claim_indices']), verification['critique'])
        return verification['critique']
    def equipment_guard(request,answer,evidence):
        # P02b (CHG-0461): deterministic equipment consistency over the
        # authorized corpus snapshots; removes claims or clarifies, never adds.
        from maintidoc.assistant.equipment_consistency import enforce
        checked,diagnostics=enforce(question,answer,evidence,result.get('corpus_sources'),
                                    require_named_equipment=getattr(app,'EQUIPMENT_REQUIRE_NAMED',False) is True)
        verification['equipment_consistency']=diagnostics
        return checked
    def draft(request,answer):
        if digest(prompt_path.read_bytes())!=prompt_hash:raise IngestionError('CONSISTENCY_FAILED')
        statements='\n'.join(f"{c['statement']} [{c['source_id']}]" for c in answer['claims'])
        description=template.format(statements=statements)
        return parser.parse(json.dumps(dict(equipment_id=request.equipment_id,
                    title=config['title'],description=description))).model_dump()
    session_stack=ExitStack()
    with span('request.runtime_stamp'):
        stamp=runtime_stamp(app)
    ACTIVE.get().fingerprint('runtime_sha256',stamp)
    with span('request.session_start'):
        handle=session_stack.enter_context(session_store(app).start(app.SUBJECT,session_source,stamp))
    ACTIVE.get().session(handle.id)
    budget.on_charge=handle.charge
    with span('request.graph_setup'):
        graph=build_graph(Ports(authorize,assess,retrieve,history_provider or unavailable_history,
                                generate,review),budget=budget,draft_builder=draft,checkpointer=handle.checkpointer,
                                documentary_only=documentary_only,ticket_requested=ticket_requested,
                                allow_visual=generic_documentary and not photo_sha,
                                generic_documentary=generic_documentary and not photo_sha,
                                equipment_guard=equipment_guard if corpus_mode else None)
    graph_config=handle.config
    try:
        with app.runtime_request(),scope(budget),stack:
            completed=False
            try:
                # RunnableLambda composes the existing local adapters without
                # granting the model any tool selection or executable output.
                with span('request.graph_invoke'):
                    final=RunnableLambda(lambda payload:graph.invoke(payload,graph_config,durability='sync')).invoke(
                        dict(request=dict(user_id=app.SUBJECT,groups=sorted(principal.groups),query=question,
                                          equipment_id=equipment_id,has_photo=bool(photo_sha))),config={'callbacks':[]})
                completed=final['status']!='error'
                # A text-only documentary content rejection is not a runtime
                # failure. It remains a refusal below, but does not evict the
                # healthy resident model. The next admission checks residency.
                if (documentary_only and not photo_sha and not completed
                        and final.get('error_code') in {'INVALID_RESPONSE','UNSUPPORTED_CITATION'}):
                    completed=True
            finally:
                # Retire on genuine runtime, security, or unexpected failures
                # while both the admission lock and GPU file lock are held.
                if gpu_started and not completed:
                    app.retire_failed_qwen()
        if final['status']=='error':
            code=final['error_code']
            if code not in {'INVALID_RESPONSE','UNSUPPORTED_CITATION','PHOTO_CLARIFICATION_REQUIRED','UNTRUSTED_DATA','SENSITIVE_DATA'}:
                raise IngestionError(code)
            # Preserve P2's mandatory safe clarification on failed documentary
            # verification. No draft/claim survives the failed graph stage.
            reason={'UNTRUSTED_DATA':'Un contenu non fiable a été détecté dans les données consultées. Précisez une autre source.',
                    'SENSITIVE_DATA':'Les extraits contiennent des données sensibles. Une source expurgée est nécessaire.'}.get(code,PHOTO_UNKNOWN if photo_sha else CITATION_REJECTED)
            final.update(status='clarify' if photo_sha else 'abstain',
                         answer=safe_response(reason,bool(photo_sha)),
                         evidence=[],ticket_draft={})
            result['evidence']=[]
            result.pop('listing',None)
            verification['validation_refusal']=code
        if result.get('listing',{}).get('reason'):
            final.update(status='clarify',answer=safe_response(result['listing']['reason'],False),evidence=[])
        if part_scope_required and final['status'] == 'clarify':
            final['answer'] = safe_response(PART_SCOPE_REQUIRED)
        elif photo_missing and final['status'] == 'clarify' and not final.get('answer'):
            final['answer'] = safe_response(PHOTO_MISSING)
        with span('request.finalize'):
            answer=final.get('answer') or safe_response(result['listing']['reason'] if result.get('listing',{}).get('reason') else OUT_OF_ROLE if final['status']=='refused' else
                         PHOTO_UNKNOWN if photo_sha else EQUIPMENT_REQUIRED if final['status']=='clarify' and not (equipment_id or '').strip() else NO_SUPPORT,bool(photo_sha))
            result.update(status='COMPLETE',answer=answer,evidence=final.get('evidence',[]),
                orchestration=dict(mode='documentary' if documentary_only else 'maintenance',status=final['status'],events=final['events'],pending=list(graph.get_state(graph_config).next),
                    ticket_draft=final.get('ticket_draft',{}),history=final.get('history',{}),history_mode=history_mode),
                execution=dict(retrieval=prepared.get('execution'),generation=generation,review=verification,
                    budget=dict(model=budget.model,mcp=budget.mcp,events=deepcopy(budget.events)),
                    ticket_prompt_sha256=prompt_hash,orchestration='p3-s2-v1'))
            result['execution']['subject_groups']=sorted(principal.groups)
            if maintenance_bridge is not None:
                result['request']['ticket_requested']=ticket_requested
                result['orchestration'].update(open_tickets=deepcopy(maintenance_bridge.tickets),
                    maintenance_epoch=maintenance_bridge.epoch,maintenance_user=maintenance_bridge.user_id)
            result['verification']=app.receipt(result)
        with span('request.authorization'):
            from maintidoc.assistant.grounding import verified_pdf_context
            with verified_pdf_context():
                app.authorize_result(document,result,index)
        result.update(elapsed_seconds=time.monotonic()-started,recorded_at=datetime.now(timezone.utc).isoformat(),
                      trace=folder.name if hasattr(app,'EXECUTION_ROOT') else str(folder.relative_to(app.ROOT)))
        with span('request.session_finish'):
            handle.finish(result)
        with span('request.authorization'):
            with verified_pdf_context():
                app.authorize_result(document,result,index)
        cited = {claim['source_id'] for claim in answer['claims']}
        track_passages('citation.verified', (item for item in result['evidence']
                                             if item['evidence_id'] in cited))
        quotes = [
            dict(item, text=claim.get('quote') or '')
            for claim in answer['claims'] for item in result['evidence']
            if item['evidence_id'] == claim['source_id']]
        from maintidoc.assistant.corpus import diagnostic_evidence_stage
        diagnostic_evidence_stage(app, question, 'citation.quote', quotes)
        if ACTIVE.get() is not None:
            raw_decision = final.get('status') or answer.get('decision') or 'answered'
            ACTIVE.get().tag(decision='answered' if raw_decision == 'answer' else raw_decision)
            ACTIVE.get().count(model_calls=budget.model, mcp_calls=budget.mcp)
            claims = answer.get('claims') or []
            if claims:
                ACTIVE.get().count(citations_verified=len(claims), citations_total=len(claims))
            elif verification.get('validation_refusal') == 'UNSUPPORTED_CITATION':
                ACTIVE.get().count(citations_verified=0, citations_total=1)
        with span('request.artifacts'):
            write_text(folder/'result.json',json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        return result
    except Exception as error:
        if ACTIVE.get() is not None:
            ACTIVE.get().tag(decision='error')
            ACTIVE.get().count(model_calls=budget.model, mcp_calls=budget.mcp)
        result.update(status='FAILED',error=error.code if isinstance(error,IngestionError) else 'ASSISTANT_FAILED',
                      execution=dict(budget=dict(model=budget.model,mcp=budget.mcp,events=budget.events)))
        if isinstance(error, IngestionError) and error.reason:
            result['error_reason'] = error.reason
        write_text(folder/'failure.json',json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        raise IngestionError(result['error'], reason=result.get('error_reason')) from None
    finally:
        with span('request.session_cleanup'):
            session_stack.__exit__(*sys.exc_info())
