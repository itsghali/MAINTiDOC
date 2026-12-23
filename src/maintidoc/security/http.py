"""Bounded envelopes and metadata-only audit before any business response."""
from contextlib import suppress
from threading import Lock
import anyio
from starlette.responses import JSONResponse
from .identity import SecurityError


REFUSED_WAITING=64  # Refusals that may wait for their audit row at the same time.
PHOTO_BYTES=10_000_000  # Owner decision, P7-S4 (CHG-0521); the pixel limit is separate.


def operation(path):
    if path=='/api/v1/me' or path=='/auth/session':return 'profile'
    if path=='/api/v1/questions' or path.startswith('/api/v1/jobs'):return 'question'
    if path=='/api/v1/photos':return 'photo'
    if path.startswith('/api/v1/documents/'):
        return 'source'
    if path=='/api/v1/documents':return 'documents'
    if path == '/api/v1/conversations' or path.startswith('/api/v1/conversations/'):
        return 'conversations'
    if path.startswith('/api/v1/sessions'):return 'sessions'
    if path.startswith('/api/v1/equipment/'):return 'maintenance'
    if path in {'/api/v1/tickets','/api/v1/ticket-equipment','/api/v1/ticket-drafts'} or path.startswith('/api/v1/ticket-drafts/'):
        return 'maintenance'
    if path.startswith('/api/v1/admin/privacy/'):return 'privacy'
    if path.startswith('/auth/login') or path=='/auth/callback':return 'login'
    if path=='/auth/logout':return 'logout'
    if path in {'/', '/legacy'} or path.startswith('/assets/'): return 'static'
    return 'unknown'


class GovernedHTTP:
    def __init__(self,app,*,governance):self.app=app;self.gov=governance;self.active=0;self.lock=Lock();self.refused=None;self.waiting=0
    async def __call__(self,scope,receive,send):
        if scope['type']!='http':return await self.app(scope,receive,send)
        with self.lock:
            admitted=self.active<self.gov.policy.max_http
            if admitted:self.active+=1
        held=admitted
        def release():
            nonlocal held
            if held:
                held=False
                with self.lock:self.active-=1
        async def refuse(code,status):
            """Refused before any route: one row without subject, address, path or content."""
            release()  # A refusal waiting for its row must not occupy a slot.
            if self.refused is None:self.refused=anyio.CapacityLimiter(1)
            # One writer at a time, row before response, so a client waits for its own rows. Under a flood the
            # refusals beyond the waiting limit are answered without a row: the backlog must stay bounded.
            if self.waiting<REFUSED_WAITING:
                self.waiting+=1
                try:
                    with suppress(SecurityError):
                        await anyio.to_thread.run_sync(self.gov.audit,None,'refused',status,limiter=self.refused)
                finally:self.waiting-=1
            await reject(code,status)
        async def reject(code,status):
            hdrs={
                'Cache-Control':'no-store',
                'Pragma':'no-cache',
                'X-Content-Type-Options':'nosniff',
                'X-Frame-Options':'DENY',
                'Referrer-Policy':'no-referrer',
                'Permissions-Policy':'camera=(), microphone=(), geolocation=()',
            }
            if scope.get('scheme')=='https':
                hdrs['Strict-Transport-Security']='max-age=31536000; includeSubDomains'
            await JSONResponse({'error':{'code':code}},status_code=status,headers=hdrs)(scope,receive,send)
        if not admitted:return await refuse('HTTP_CAPACITY_EXCEEDED',503)
        try:
            path=scope['path'];op=operation(path)
            raw_headers=scope.get('headers') or ()
            if path=='/auth/login':
                client=scope.get('client')
                login_key=f'login:{client[0]}' if client and client[0] else 'anonymous'
                await anyio.to_thread.run_sync(self.gov.reserve,login_key,'logins')
            limit=PHOTO_BYTES if path=='/api/v1/photos' else 16384 if (path in {'/api/v1/questions','/api/v1/jobs'} or path.startswith('/api/v1/conversations')) else 8192
            # Pre-buffering checks for large photo uploads: auth, CSRF, and declared Content-Length.
            header_map={}
            for k,v in raw_headers:
                header_map.setdefault(k.lower(),[]).append(v)
            if scope.get('method','').upper()=='POST' and path=='/api/v1/photos':
                has_auth=bool(header_map.get(b'authorization'))
                cookies=b'; '.join(header_map.get(b'cookie',())).decode('latin-1')
                has_session='maintidoc_session=' in cookies
                if not has_auth and not has_session:
                    return await refuse('AUTHENTICATION_REQUIRED',401)
                if has_session and not has_auth and not header_map.get(b'x-csrf-token'):
                    return await refuse('ACCESS_DENIED',403)
            cl_values=header_map.get(b'content-length')
            if cl_values:
                try:
                    if len(cl_values)!=1 or int(cl_values[0])<0:return await refuse('BODY_TOO_LARGE',413)
                    if int(cl_values[0])>limit:return await refuse('BODY_TOO_LARGE',413)
                except ValueError:return await refuse('BODY_TOO_LARGE',413)
            chunks=[];size=0
            while True:
                message=await receive()
                if message['type']=='http.disconnect':return
                if message['type']!='http.request':continue
                part=message.get('body',b'');size+=len(part)
                if size>limit:return await refuse('BODY_TOO_LARGE',413)
                chunks.append(part)
                if not message.get('more_body',False):break
            delivered=False
            async def buffered():
                nonlocal delivered
                if not delivered:
                    delivered=True;return {'type':'http.request','body':b''.join(chunks),'more_body':False}
                return await receive()
            replaced=False
            async def audited(message):
                nonlocal replaced
                if replaced:return
                if message['type']=='http.response.start':
                    try:await anyio.to_thread.run_sync(self.gov.audit,scope.get('state',{}).get('audit_subject'),op,message['status'])
                    except SecurityError:
                        replaced=True;return await reject('GOVERNANCE_UNAVAILABLE',503)
                await send(message)
            await self.app(scope,buffered,audited)
        except SecurityError as error:
            await refuse(error.code,error.status)
        finally:release()
