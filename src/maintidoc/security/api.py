"""Read-only authenticated API increment. It does not expose the local-owner UI."""
from dataclasses import dataclass,field
import logging
import os
from typing import Annotated

import anyio
from fastapi import Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse,Response,RedirectResponse,HTMLResponse

from maintidoc.maintenance.client import connect, read
from maintidoc.maintenance.contracts import MaintenanceError, ReadArguments
from pydantic import ValidationError,BaseModel,ConfigDict,Field
from maintidoc.ingestion.model import IngestionError
from .http import PHOTO_BYTES
from .identity import Authenticator, SecurityError, Settings
from .roles import INFERENCE, ROUTES, require, route_key

log = logging.getLogger('maintidoc.security')


class MCPReads:
    def __init__(self, database):
        self.database = database

    async def read(self, identity, tool, equipment_id):
        try:
            # Identity mapping is host-controlled. MCP repeats its own authorization.
            async with connect(self.database, identity.maintenance_user) as client:
                return await read(client, tool, equipment_id)
        except Exception as error:
            def denied(exc):
                if isinstance(exc, ExceptionGroup):
                    return all(denied(child) for child in exc.exceptions)
                return isinstance(exc, MaintenanceError) and exc.code == 'ACCESS_DENIED'
            if denied(error):
                raise SecurityError('ACCESS_DENIED', 403) from None
            raise SecurityError('MAINTENANCE_UNAVAILABLE', 503) from None


@dataclass(frozen=True)
class Access:
    token: str = field(repr=False)
    identity: object
    cookie: str = field(default='',repr=False)
    csrf: str = field(default='',repr=False)


def readiness_summary(readiness):
    """Authenticated runtime view: state, reason and measured residency (MiB, no paths)."""
    if readiness is None:
        return {}
    snap = readiness.snapshot()
    residency = snap.get('residency') if isinstance(snap.get('residency'), dict) else {}
    plan = residency.get('plan') if isinstance(residency.get('plan'), dict) else {}
    return {'readiness': {
        'status': snap.get('status'), 'reason': snap.get('reason'),
        'active_requests': snap.get('active_requests'), 'prewarm_attempts': snap.get('prewarm_attempts'),
        'mode': residency.get('mode'), 'resident': residency.get('resident'),
        'qwen_resident': residency.get('qwen_resident'),
        'refused': residency.get('refused'),
        'plan': {k: plan.get(k) for k in ('mode', 'load', 'skip', 'available_mib', 'headroom_mib',
                                          'required_full_mib', 'full_deficit_mib') if k in plan},
    }}


def create_app(settings: Settings, *, reader=None, sessions=None, documentary=None,governance=None,jobs=None,photos=None,privacy_admins=None,conversations=None,health_state=None,runtime_identity=None,runtime_base=None,ticket_drafts=None):
    if ticket_drafts is not None and governance is None:
        raise ValueError('Ticket routes require governance (quotas and audit)')
    auth = Authenticator(settings)
    # Same database for MCP reads and creation; the read-only one is then never opened.
    reader = reader or MCPReads(ticket_drafts.database if ticket_drafts is not None else settings.maintenance_database)
    admin_subjects = frozenset(
        privacy_admins if privacy_admins is not None
        else [s.strip() for s in os.getenv('MAINTIDOC_PRIVACY_ADMIN_SUBJECTS', '').split(',') if s.strip()]
    )
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware('http')
    async def no_cache(request, call_next):
        from maintidoc.observability import span as obs_span
        with obs_span('http.request') as http_span:
            try:response = await call_next(request)
            except Exception:
                log.info('access_result status=503 code=SERVICE_UNAVAILABLE')
                response=JSONResponse({'error':{'code':'SERVICE_UNAVAILABLE'}},status_code=503)
            http_span.count(http_status=response.status_code)
            response.headers['X-Correlation-ID'] = http_span.correlation_id
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Pragma'] = 'no-cache'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
        if request.url.scheme == 'https':
            response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        return response

    @app.exception_handler(SecurityError)
    async def security_error(request, error):
        # Fixed codes only: never URL, identity, exception text, JWT or content.
        log.info('access_result status=%s code=%s', error.status, error.code)
        extra = ({'WWW-Authenticate': 'Bearer'} if error.status == 401
                 else {'Retry-After': '60'} if error.code == 'RATE_LIMITED' else {})
        return JSONResponse({'error': {'code': error.code}}, status_code=error.status, headers=extra)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, error):
        return JSONResponse({'error': {'code': 'INVALID_ARGUMENTS'}}, status_code=422)

    @app.exception_handler(IngestionError)
    async def documentary_error(request,error):
        from maintidoc.ingestion.model import CONSISTENCY_REASONS
        known={'ACCESS_DENIED','RESOURCE_LIMIT','INVALID_REQUEST','INVALID_IMAGE','MODEL_UNAVAILABLE',
               'DOCUMENT_NOT_INDEXED','STORAGE_UNAVAILABLE','CONSISTENCY_FAILED','SESSION_INCOMPLETE','UNVERIFIED_RESPONSE',
               'UNTRUSTED_DATA','SENSITIVE_DATA','CONVERSATION_CONFLICT','ENCODING_FAILED'}
        code=error.code if error.code in known else 'DOCUMENTARY_UNAVAILABLE'
        status=403 if code=='ACCESS_DENIED' else 409 if code=='CONVERSATION_CONFLICT' else 422 if code in {'UNTRUSTED_DATA','SENSITIVE_DATA','INVALID_REQUEST'} else 503
        body={'code':code}
        reason=getattr(error,'reason',None)
        if code=='CONSISTENCY_FAILED' and isinstance(reason,str) and reason in CONSISTENCY_REASONS:
            body['reason']=reason
        return JSONResponse({'error':body},status_code=status)

    async def access(request: Request):
        current = await authenticated(request)
        key = route_key(request)
        require(current.identity.roles, ROUTES.get(key))
        if governance is not None:
            # Per-minute limits come first, so a refused burst reaches neither stores nor models.
            await anyio.to_thread.run_sync(governance.reserve, current.identity.subject,
                                           'inference_per_minute' if key in INFERENCE else 'navigation_per_minute')
        return current

    async def authenticated(request: Request):
        values = request.headers.getlist('authorization')
        if sessions is not None and request.cookies.get('maintidoc_session'):
            if values:raise SecurityError('AUTHENTICATION_REQUIRED',401)
            cookie=request.cookies['maintidoc_session']
            token,identity,csrf=await anyio.to_thread.run_sync(sessions.resolve,cookie)
            request.state.audit_subject=identity.subject
            return Access(token,identity,cookie,csrf)
        if len(values) != 1:
            raise SecurityError('AUTHENTICATION_REQUIRED', 401)
        parts = values[0].split(' ')
        if len(parts) != 2 or parts[0].lower() != 'bearer' or not parts[1]:
            raise SecurityError('AUTHENTICATION_REQUIRED', 401)
        # No caller headers, query fields or body can select the internal identity.
        identity=await anyio.to_thread.run_sync(auth.verify,parts[1])
        if sessions is not None:await anyio.to_thread.run_sync(sessions.provider.active,parts[1])
        request.state.audit_subject=identity.subject
        return Access(parts[1],identity)

    dependency = Annotated[Access, Depends(access)]

    def guard(current):
        if sessions is not None and current.cookie:
            sessions.guard(current.cookie,current.token,current.identity)
        else:
            if sessions is not None:sessions.provider.active(current.token)
            auth.revalidate(current.token,current.identity)
        if governance is not None:
            governance.assert_not_erased(current.identity.subject)

    @app.get('/api/v1/me')
    async def me(current: dependency):
        await anyio.to_thread.run_sync(guard,current)
        log.info('access_result status=200 code=AUTHENTICATED')
        return dict(subject=current.identity.subject, roles=sorted(current.identity.roles),
                    groups=sorted(current.identity.groups))

    @app.get('/api/v1/health')
    async def health(current: dependency):
        await anyio.to_thread.run_sync(guard, current)
        retry = (health_state or {}).get('retry')
        if callable(retry):
            # P7-S2 Lot 6: bounded, non-blocking prewarm retry after a low-memory skip.
            await anyio.to_thread.run_sync(retry)
        readiness = (health_state or {}).get('readiness')
        if readiness is not None:
            # R1-B: starting | warming | ready | degraded | unavailable.
            return {'status': await anyio.to_thread.run_sync(lambda: readiness.status)}
        state = (health_state or {}).get('status', 'ready')
        if state not in {'starting', 'warming', 'ready', 'degraded', 'unavailable'}:
            state = 'ready'
        return {'status': state}

    @app.get('/api/v1/runtime/status')
    async def runtime_status(current: dependency):
        await anyio.to_thread.run_sync(guard, current)
        snap = runtime_identity or getattr(documentary, 'runtime_identity', None)
        readiness = (health_state or {}).get('readiness')
        readiness_view = await anyio.to_thread.run_sync(readiness_summary, readiness)
        if snap is None:
            return {'status': 'unfrozen', 'drift_detected': False, 'changed_files_count': 0, **readiness_view}
        base = runtime_base or getattr(documentary, 'base', None)
        if base is None:
            return {**snap.public_summary(drift_detected=False, changed_files_count=0), **readiness_view}
        from maintidoc.assistant.live_workflow import check_runtime_drift
        info = await anyio.to_thread.run_sync(check_runtime_drift, snap, base)
        # Never return local file paths over HTTP.
        return {**{k: v for k, v in info.items() if k != 'changed_files'}, **readiness_view}

    async def equipment(current, equipment_id, tool):
        try:
            ReadArguments(equipment_id=equipment_id)
        except ValidationError:
            raise SecurityError('INVALID_ARGUMENTS', 422) from None
        if governance:await anyio.to_thread.run_sync(governance.reserve,current.identity.subject,'mcp')
        data = await reader.read(current.identity, tool, equipment_id)
        if governance:governance.guard.inspect(data)
        await anyio.to_thread.run_sync(guard,current)
        log.info('access_result status=200 code=READ_SUCCEEDED')
        return data

    @app.get('/api/v1/equipment/{equipment_id}/history')
    async def history(equipment_id: str, current: dependency):
        return await equipment(current, equipment_id, 'get_equipment_history')

    @app.get('/api/v1/equipment/{equipment_id}/tickets')
    async def tickets(equipment_id: str, current: dependency):
        return await equipment(current, equipment_id, 'get_open_tickets')

    if sessions is not None:
        from pathlib import Path
        import re
        from .oidc import COOKIE,STATE_COOKIE

        WEB_CSP = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' blob:; object-src 'none'; frame-ancestors 'none'; "
            "base-uri 'none'; form-action 'self'"
        )
        ASSET_TYPES = {
            '.js': 'text/javascript; charset=utf-8',
            '.css': 'text/css; charset=utf-8',
            '.svg': 'image/svg+xml',
            '.png': 'image/png',
            '.webp': 'image/webp',
            '.woff2': 'font/woff2',
            '.json': 'application/json',
        }
        dist_override = os.getenv('MAINTIDOC_FRONTEND_DIST')
        frontend_dist = (
            Path(dist_override).resolve()
            if dist_override
            else (Path(__file__).resolve().parents[3] / 'frontend' / 'dist').resolve()
        )
        legacy_only = os.getenv('MAINTIDOC_LEGACY_WEB_UI') == '1'

        @app.get('/')
        async def home():
            dist_index = frontend_dist / 'index.html'
            if not legacy_only and dist_index.is_file():
                html = dist_index.read_text(encoding='utf-8')
            else:
                html = (Path(__file__).parent / 'web.html').read_text(encoding='utf-8')
            return HTMLResponse(html, headers={'Content-Security-Policy': WEB_CSP})

        @app.get('/legacy')
        async def legacy_home():
            html = (Path(__file__).parent / 'web.html').read_text(encoding='utf-8')
            return HTMLResponse(html, headers={'Content-Security-Policy': WEB_CSP})

        @app.get('/assets/{name}')
        async def asset(name:str):
            if name in {'web.js', 'web.css'}:
                media = 'text/javascript; charset=utf-8' if name.endswith('.js') else 'text/css; charset=utf-8'
                return Response((Path(__file__).parent / name).read_bytes(), media_type=media)
            if not re.fullmatch(r'[A-Za-z0-9._-]+', name) or '..' in name:
                return Response(status_code=404)
            assets_root = (frontend_dist / 'assets').resolve()
            target = (assets_root / name).resolve()
            media = ASSET_TYPES.get(target.suffix.lower())
            if media is None or not target.is_relative_to(assets_root) or not target.is_file():
                return Response(status_code=404)
            return Response(target.read_bytes(), media_type=media)

        @app.get('/auth/login')
        async def login():
            handle,url=await anyio.to_thread.run_sync(sessions.begin)
            response=RedirectResponse(url,status_code=303)
            response.set_cookie(STATE_COOKIE,handle,max_age=300,httponly=True,secure=sessions.config.secure_cookie,samesite='lax',path='/auth')
            return response

        @app.get('/auth/callback')
        async def callback(request:Request):
            # Explicit cardinality checks prevent duplicate parameter ambiguity.
            for name in ('state','code'):
                if len(request.query_params.getlist(name))!=1:raise SecurityError('AUTHENTICATION_REQUIRED',401)
            cookie=await anyio.to_thread.run_sync(sessions.finish,request.cookies.get(STATE_COOKIE),request.query_params['state'],request.query_params['code'])
            response=RedirectResponse('/',status_code=303)
            response.delete_cookie(STATE_COOKIE,path='/auth')
            response.set_cookie(COOKIE,cookie,max_age=sessions.config.session_seconds,httponly=True,secure=sessions.config.secure_cookie,samesite='lax',path='/')
            return response

        @app.get('/auth/session')
        async def session(current:dependency):
            await anyio.to_thread.run_sync(guard,current)
            return dict(subject=current.identity.subject,csrf=current.csrf)

        @app.post('/auth/logout')
        async def logout(request:Request):
            done=await anyio.to_thread.run_sync(sessions.logout,request.cookies.get(COOKIE),request.headers.get('X-CSRF-Token'),request.headers.get('Origin'))
            response=JSONResponse(dict(logged_out=True,provider_logout=done))
            response.delete_cookie(COOKIE,path='/')
            return response

    if documentary is not None:
        def scoped(current):
            from .documents import Documentary
            check_local = getattr(sessions, 'check_local', None)
            if not current.cookie or check_local is None or not isinstance(documentary, Documentary):
                return documentary.scoped(current.identity,lambda:guard(current))

            def local_guard():
                check_local(current.cookie,current.identity)
                if governance is not None:
                    governance.assert_not_erased(current.identity.subject)

            return documentary.scoped(current.identity,lambda:guard(current),local_guard=local_guard)
        def csrf_check(request,current):
            import secrets
            if current.cookie and (request.headers.get('Origin')!=sessions.config.origin
                or not secrets.compare_digest(request.headers.get('X-CSRF-Token',''),current.csrf)):
                raise SecurityError('ACCESS_DENIED',403)

        class Question(BaseModel):
            model_config=ConfigDict(extra='forbid',strict=True)
            question:str=Field(min_length=1,max_length=2000)
            photo_id:str|None=Field(default=None,max_length=32)

        @app.get('/api/v1/documents')
        async def documents(current:dependency):
            return await anyio.to_thread.run_sync(documentary.listing,scoped(current))

        @app.get('/api/v1/documents/{sha}/pdf')
        async def pdf(sha:str,current:dependency):
            data=await anyio.to_thread.run_sync(documentary.source,scoped(current),sha)
            return Response(data,media_type='application/pdf',headers={'Content-Disposition':'inline; filename="source.pdf"','Content-Security-Policy':'sandbox'})

        @app.get('/api/v1/documents/{sha}/pages/{page}')
        async def page(sha:str,page:int,current:dependency):
            data=await anyio.to_thread.run_sync(documentary.source,scoped(current),sha,page)
            return Response(data,media_type='image/png')

        @app.post('/api/v1/questions')
        async def question(payload:Question,request:Request,current:dependency):
            csrf_check(request,current)
            return await anyio.to_thread.run_sync(documentary.ask,scoped(current),payload.question,payload.photo_id)

        @app.get('/api/v1/sessions')
        async def saved(current:dependency):
            return await anyio.to_thread.run_sync(documentary.sessions,scoped(current))

        if jobs is not None:
            @app.post('/api/v1/jobs',status_code=202)
            async def submit_job(payload:Question,request:Request,current:dependency):
                csrf_check(request,current)
                return await anyio.to_thread.run_sync(jobs.submit,scoped(current),payload.question,payload.photo_id)

            @app.get('/api/v1/jobs')
            async def list_jobs(current:dependency):
                return await anyio.to_thread.run_sync(jobs.listing,scoped(current))

            @app.get('/api/v1/jobs/{jid}')
            async def view_job(jid:str,current:dependency,include_result:bool=True):
                if include_result:
                    return await anyio.to_thread.run_sync(jobs.view,scoped(current),jid)
                return await anyio.to_thread.run_sync(lambda:jobs.view(scoped(current),jid,include_result=False))

            @app.post('/api/v1/jobs/{jid}/cancel')
            async def cancel_job(jid:str,request:Request,current:dependency):
                csrf_check(request,current)
                return await anyio.to_thread.run_sync(jobs.cancel,scoped(current),jid)

        @app.get('/api/v1/sessions/{sid}')
        async def restored(sid:str,current:dependency):
            return await anyio.to_thread.run_sync(documentary.load,scoped(current),sid)

        @app.post('/api/v1/photos')
        async def photo(request:Request,current:dependency):
            csrf_check(request,current)
            if governance:await anyio.to_thread.run_sync(governance.reserve,current.identity.subject,'photos')
            data=bytearray()
            async for chunk in request.stream():
                data.extend(chunk)
                if len(data)>PHOTO_BYTES:raise SecurityError('RESOURCE_LIMIT',413)
            value=await anyio.to_thread.run_sync(documentary.photos.put,current.identity.subject,bytes(data))
            await anyio.to_thread.run_sync(guard,current)
            return value

        if conversations is not None:
            from maintidoc.assistant.conversations import CreateConversationRequest, SubmitTurnRequest

            @app.post('/api/v1/conversations', status_code=201)
            async def create_conversation(payload: CreateConversationRequest, request: Request, current: dependency):
                csrf_check(request, current)
                result = await anyio.to_thread.run_sync(
                    lambda: conversations.create_conversation(scoped(current), title=payload.title, channel=payload.channel)
                )
                return result.model_dump()

            @app.get('/api/v1/conversations')
            async def list_conversations(current: dependency):
                items = await anyio.to_thread.run_sync(conversations.list_conversations, scoped(current))
                return [item.model_dump() for item in items]

            @app.get('/api/v1/conversations/{conversation_id}')
            async def get_conversation(
                conversation_id: str, current: dependency, include_completed_answers: bool = True,
                answer_limit: Annotated[int | None, Query(ge=1,le=20)] = None,
            ):
                result = await anyio.to_thread.run_sync(
                    lambda: conversations.get_conversation(
                        scoped(current), conversation_id, include_completed_answers=include_completed_answers,
                        answer_limit=answer_limit,
                    )
                )
                return result.model_dump()

            @app.get('/api/v1/conversations/{conversation_id}/turns/{turn_id}')
            async def get_conversation_turn(conversation_id: str,turn_id: str,current: dependency):
                result=await anyio.to_thread.run_sync(conversations.get_turn,scoped(current),conversation_id,turn_id)
                return result.model_dump()

            @app.post('/api/v1/conversations/{conversation_id}/turns')
            async def submit_conversation_turn(
                conversation_id: str, payload: SubmitTurnRequest, request: Request, current: dependency
            ):
                csrf_check(request, current)
                result = await anyio.to_thread.run_sync(
                    conversations.submit_turn, scoped(current), conversation_id, payload
                )
                return JSONResponse(result.model_dump(), status_code=200 if result.deduplicated else 202)

            @app.post('/api/v1/conversations/{conversation_id}/turns/{turn_id}/cancel')
            async def cancel_conversation_turn(
                conversation_id: str, turn_id: str, request: Request, current: dependency,
                include_completed_answers: bool = True,
            ):
                csrf_check(request, current)
                result = await anyio.to_thread.run_sync(
                    lambda: conversations.cancel_turn(scoped(current), conversation_id, turn_id,
                                                      include_completed_answers=include_completed_answers)
                )
                return result.model_dump()

    if governance:
        from .http import GovernedHTTP
        from .privacy import erase_subject_data, export_subject_data, purge_runtime

        def require_privacy_admin(current):
            guard(current)
            require(current.identity.roles, 'privacy_admin')
            if current.identity.subject not in admin_subjects:
                raise SecurityError('ACCESS_DENIED', 403)
            governance.reserve(current.identity.subject, 'requests')

        def check_mutation_csrf(request, current):
            import secrets as _secrets
            if sessions is not None and current.cookie and (
                request.headers.get('Origin') != sessions.config.origin
                or not _secrets.compare_digest(request.headers.get('X-CSRF-Token', ''), current.csrf)
            ):
                raise SecurityError('ACCESS_DENIED', 403)

        @app.post('/api/v1/admin/privacy/purge')
        async def admin_privacy_purge(request: Request, current: dependency, execute: bool = False):
            check_mutation_csrf(request, current)
            await anyio.to_thread.run_sync(require_privacy_admin, current)
            photos_store = photos if photos is not None else (documentary.photos if documentary is not None else None)
            conv_store = conversations.store if conversations is not None else None
            return await anyio.to_thread.run_sync(
                lambda: purge_runtime(governance=governance, photos=photos_store, sessions=sessions, conversations=conv_store, tickets=ticket_drafts, dry_run=not execute)
            )

        @app.get('/api/v1/admin/privacy/export/{subject_id}')
        async def admin_privacy_export(subject_id: str, current: dependency):
            await anyio.to_thread.run_sync(require_privacy_admin, current)
            photos_store = photos if photos is not None else (documentary.photos if documentary is not None else None)
            conv_store = conversations.store if conversations is not None else None
            return await anyio.to_thread.run_sync(
                lambda: export_subject_data(
                    subject_id,
                    governance=governance,
                    photos=photos_store,
                    sessions=sessions,
                    conversations=conv_store,
                    tickets=ticket_drafts,
                    authority_file=settings.authority_file,
                )
            )

        @app.post('/api/v1/admin/privacy/erase/{subject_id}')
        async def admin_privacy_erase(subject_id: str, request: Request, current: dependency, execute: bool = False):
            check_mutation_csrf(request, current)
            await anyio.to_thread.run_sync(require_privacy_admin, current)
            photos_store = photos if photos is not None else (documentary.photos if documentary is not None else None)
            conv_store = conversations.store if conversations is not None else None
            return await anyio.to_thread.run_sync(
                lambda: erase_subject_data(
                    subject_id,
                    governance=governance,
                    photos=photos_store,
                    sessions=sessions,
                    conversations=conv_store,
                    tickets=ticket_drafts,
                    authority_file=settings.authority_file,
                    dry_run=not execute,
                )
            )

        if ticket_drafts is not None:
            from .tickets import mount
            mount(app, ticket_drafts, dependency=dependency, guard=guard, csrf_check=check_mutation_csrf,
                  read_tickets=equipment, scoped=scoped if documentary is not None else None)

        app.add_middleware(GovernedHTTP,governance=governance)
    return app


def from_environment():
    """Uvicorn factory; missing config fails startup rather than enabling a demo user."""
    if os.getenv('MAINTIDOC_TICKET_DATABASE'):
        raise ValueError('Ticket creation requires the governed web factory')
    return create_app(Settings.from_environment())
