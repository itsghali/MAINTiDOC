"""Bounded envelopes and metadata-only audit before any business response."""
from threading import Lock
import anyio
from starlette.responses import JSONResponse
from .identity import SecurityError


def operation(path):
    if path=='/api/v1/me' or path=='/auth/session':return 'profile'
    if path=='/api/v1/questions' or path.startswith('/api/v1/jobs'):return 'question'
    if path=='/api/v1/photos':return 'photo'
    if path.startswith('/api/v1/documents/'):
        return 'source'
    if path=='/api/v1/documents':return 'documents'
    if path.startswith('/api/v1/sessions'):return 'sessions'
    if path.startswith('/api/v1/equipment/'):return 'maintenance'
    if path.startswith('/api/v1/admin/privacy/'):return 'privacy'
    if path.startswith('/auth/login') or path=='/auth/callback':return 'login'
    if path=='/auth/logout':return 'logout'
    if path=='/' or path.startswith('/assets/'):return 'static'
    return 'unknown'


class GovernedHTTP:
    def __init__(self,app,*,governance):self.app=app;self.gov=governance;self.active=0;self.lock=Lock()
    async def __call__(self,scope,receive,send):
        if scope['type']!='http':return await self.app(scope,receive,send)
        with self.lock:
            admitted=self.active<self.gov.policy.max_http
            if admitted:self.active+=1
        async def reject(code,status):
            await JSONResponse({'error':{'code':code}},status_code=status,headers={'Cache-Control':'no-store'})(scope,receive,send)
        if not admitted:return await reject('HTTP_CAPACITY_EXCEEDED',503)
        try:
            path=scope['path'];op=operation(path)
            if path=='/auth/login':await anyio.to_thread.run_sync(self.gov.reserve,'anonymous','logins')
            limit=8_000_000 if path=='/api/v1/photos' else 16384 if path in {'/api/v1/questions','/api/v1/jobs'} else 8192
            chunks=[];size=0
            while True:
                message=await receive()
                if message['type']=='http.disconnect':return
                if message['type']!='http.request':continue
                part=message.get('body',b'');size+=len(part)
                if size>limit:return await reject('BODY_TOO_LARGE',413)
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
            await reject(error.code,error.status)
        finally:
            with self.lock:self.active-=1
