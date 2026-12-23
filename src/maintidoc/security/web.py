"""Explicit authenticated UI factory. No local-owner fallback or implicit login."""
import importlib
from pathlib import Path
import sys
import os,json
from contextlib import asynccontextmanager
import anyio

from .api import create_app
from .documents import Documentary,Photos
from .identity import Settings
from .oidc import OIDCSettings,WebSessions
from .governance import Governance,Policy


PREWARM_RETRY_SECONDS=120
PLAN_STATUS={'full':'ready','unmeasured':'ready','staged':'degraded','unavailable':'unavailable'}
PREWARM_FAILURE_REASONS=frozenset({
    'MODEL_UNAVAILABLE','STORAGE_UNAVAILABLE','INVALID_CONFIG',
    'RESOURCE_LIMIT','EXECUTION_CANCELLED','MEMORY_ADMISSION_REFUSED',
})


def prewarm_failure_detail(error):
    """Map a prewarm exception to a closed (status, detail) pair without paths or secrets."""
    from maintidoc.ingestion.model import IngestionError
    if isinstance(error, IngestionError):
        if error.reason=='MEMORY_ADMISSION_REFUSED':
            return 'unavailable',{'reason':'MEMORY_ADMISSION_REFUSED'}
        for candidate in (error.reason,error.code):
            if candidate in PREWARM_FAILURE_REASONS:
                return 'degraded',{'reason':candidate}
    return 'degraded',{'reason':'PREWARM_FAILED'}


def prewarm_min_commit_bytes():
    """Historical Lot 6 guard (7 GiB). R1-B replaces it by the measured residency plan
    (maintidoc.assistant.memory_admission); kept for rollback and existing callers."""
    raw=os.getenv('MAINTIDOC_PREWARM_MIN_COMMIT_GB','7')
    try:value=float(raw)
    except ValueError:value=7.0
    if not 4.0<=value<=32.0:value=7.0
    return int(value*1024**3)


def measured_admission_enabled():
    """R1-B measured admission (default on); MAINTIDOC_MEMORY_ADMISSION=legacy rolls back."""
    value=os.getenv('MAINTIDOC_MEMORY_ADMISSION','measured')
    if value not in {'measured','legacy'}:raise ValueError('Invalid memory admission mode')
    return value=='measured'


def retry_would_improve(status,residents=(),wanted=('torch_runtime','bge','reranker','clip_text')):
    """Cheap counters-only check (no allocation): retry only if the plan now improves the state."""
    from maintidoc.assistant.memory_admission import plan_residency,read_system_memory
    plan=plan_residency(read_system_memory(),wanted,residents=residents)
    target=PLAN_STATUS.get(plan.mode,'degraded')
    rank={'unavailable':0,'degraded':1,'ready':2}
    return rank.get(target,0)>rank.get(status,0)


def from_environment():
    profile=os.getenv('MAINTIDOC_NETWORK_PROFILE','local-v1')
    if profile not in {'local-v1','production-v1'}:raise ValueError('Invalid network profile')
    os.environ['MAINTIDOC_NETWORK_PROFILE']=profile
    obs_mode=os.getenv('MAINTIDOC_OBSERVABILITY_MODE','off')
    if profile=='production-v1':
        if os.getenv('MAINTIDOC_WEB_LOOPBACK_HTTP')=='1':raise ValueError('Loopback HTTP forbidden in production-v1')
        if obs_mode not in {'off','local'}:raise ValueError('Remote export not enabled')
    elif obs_mode not in {'off','local'}:
        eu_endpoint=os.getenv('LANGSMITH_ENDPOINT','').rstrip('/')=='https://eu.api.smith.langchain.com'
        if not (obs_mode=='langsmith' and eu_endpoint):
            raise ValueError('Remote export outside local network profile')
    from maintidoc.assistant.documentary_profile import resolve_documentary_profile, require_documentary_profile
    inference = resolve_documentary_profile(default="interactive")
    inference.apply()
    settings=Settings.from_environment();config=OIDCSettings.from_environment()
    sessions=WebSessions(settings,config)
    sessions.provider.refresh_keys()
    root=Path(__file__).resolve().parents[3]
    scripts=str(root/'scripts/phase1')
    if scripts not in sys.path:sys.path.insert(0,scripts)
    base=importlib.import_module('assistant_service')
    require_documentary_profile(base, inference)
    import logging
    logging.getLogger("uvicorn.error").warning(
        "documentary_profile=%s inference_fingerprint=%s", inference.name, inference.fingerprint)
    policy_path=os.getenv('MAINTIDOC_GOVERNANCE_POLICY')
    policy=Policy.model_validate(json.loads(Path(policy_path).read_text(encoding='utf-8'))) if policy_path else Policy()
    governance=Governance(config.database.parent/'governance-v3',config.encryption_key,policy,hmac_keys=config.subject_hmac_keys)
    photos=Photos(governance.root,config.encryption_key,hmac_keys=config.subject_hmac_keys,retention=policy.retention_seconds)
    from .jobs import Jobs
    from maintidoc.assistant.conversations import ConversationStore
    from maintidoc.assistant.live_workflow import freeze_runtime_identity
    from .conversations import ConversationFacade
    extra_runtime_files=tuple(sorted(p for p in Path(__file__).parent.iterdir() if p.suffix in {'.py','.html','.js','.css'}))
    runtime_identity=freeze_runtime_identity(base,extra_files=extra_runtime_files)
    documentary=Documentary(base,governance.root,photos,governance,runtime_identity=runtime_identity)
    jobs=Jobs(governance,documentary)
    conv_store=ConversationStore(governance.root/'conversations-v1',codec=governance.codec,retention=policy.retention_seconds)
    conversations=ConversationFacade(conv_store,documentary,jobs=jobs,governance=governance)
    from .tickets import tickets_from_environment
    tickets=tickets_from_environment(governance,conversations=conversations)
    startup_prewarm=os.getenv('MAINTIDOC_STARTUP_PREWARM','0')=='1'
    measured=measured_admission_enabled()
    from .readiness import RuntimeReadiness
    readiness=RuntimeReadiness(prewarm_enabled=startup_prewarm, resident_probe=base.current_text_residency)
    jobs.readiness=readiness
    health_state={'readiness':readiness}
    def purge():
        governance.purge();photos.purge_expired();sessions.purge_expired();conv_store.purge_expired()
        if tickets is not None:tickets.purge_expired()
    def run_prewarm(retry=False):
        import logging,time
        from maintidoc.assistant.memory_admission import read_commit_memory
        from maintidoc.ingestion.model import IngestionError
        log=logging.getLogger('maintidoc.security')
        # Single owner; never while a request executes (requests wait for us instead).
        if not readiness.begin_prewarm(retry=retry):return
        status,detail='degraded',{'reason':'PREWARM_FAILED'}
        try:
            if not measured:
                snap=read_commit_memory()
                if snap is not None and snap.available_commit_bytes < prewarm_min_commit_bytes():
                    log.warning('startup_prewarm_skipped_low_commit')
                    status,detail='degraded',{'reason':'LOW_COMMIT_LEGACY_GUARD'}
                    return
            # P7-S2 Lot 6: authenticated requests run under private_execution and the
            # worker pool is keyed on that flag; prewarm under the same flag so the
            # resident CPU worker is actually reused (otherwise a cold restart per request).
            from .artifacts import private_execution
            with private_execution():
                if measured:
                    outcome=base.prewarm_local(verify_corpus=True, full_cpu=True, memory_plan=True, text_only=True)
                    status=PLAN_STATUS.get(outcome['mode'],'degraded')
                    detail={'reason':None if status=='ready' else 'MEMORY_HEADROOM_'+outcome['mode'].upper(),
                            'residency':outcome}
                else:
                    base.prewarm_local(verify_corpus=True, full_cpu=True, text_only=True)
                    status,detail='ready',{}
        except IngestionError as error:
            status,detail=prewarm_failure_detail(error)
            log.warning('startup_prewarm_failed code=%s reason=%s',error.code,detail.get('reason'))
        except Exception as error:
            status,detail=prewarm_failure_detail(error)
            log.warning('startup_prewarm_failed type=%s',type(error).__name__)
        finally:
            readiness.end_prewarm(status,**detail)
    def retry_prewarm():
        """Called by authenticated health polls: at most one attempt per interval, never
        blocking, never while a request runs, and only when the full plan now fits."""
        import threading
        if not readiness.retry_due():return
        if measured:
            residents=tuple(((readiness.snapshot().get('residency') or {}).get('resident')) or ())
            try:
                if not retry_would_improve(readiness.status,residents,wanted=base.text_cpu_components()):return
            except ValueError:
                return
        threading.Thread(target=run_prewarm,kwargs={'retry':True},name='maintidoc-prewarm-retry',daemon=True).start()
    if startup_prewarm:health_state['retry']=retry_prewarm
    @asynccontextmanager
    async def lifespan(app):
        async def periodic():
            import logging
            log=logging.getLogger('maintidoc.security')
            while True:
                await anyio.sleep(60)
                try:await anyio.to_thread.run_sync(purge)
                except Exception:
                    log.warning('periodic_purge_failed')  # Expiry checks remain fail-closed at reads.
        try:
            await anyio.to_thread.run_sync(purge)
            async with anyio.create_task_group() as group:
                group.start_soon(periodic)
                if startup_prewarm:
                    group.start_soon(lambda: anyio.to_thread.run_sync(run_prewarm))
                else:
                    readiness.set_status('degraded', reason='RESIDENCY_LOST')
                try:yield
                finally:
                    await anyio.to_thread.run_sync(jobs.close)
                    group.cancel_scope.cancel()
        finally:
            await anyio.to_thread.run_sync(sessions.close)
    app=create_app(settings,sessions=sessions,documentary=documentary,governance=governance,jobs=jobs,conversations=conversations,health_state=health_state,runtime_identity=runtime_identity,runtime_base=base,ticket_drafts=tickets)
    app.router.lifespan_context=lifespan
    return app
