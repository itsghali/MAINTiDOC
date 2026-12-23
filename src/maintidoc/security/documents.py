"""Request-owned adapters around existing documentary services and graph."""
import hashlib
import os
import io
import secrets
import sqlite3
import hmac
import threading
import weakref
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from pathlib import Path
import time

from cryptography.fernet import Fernet
from PIL import Image, ImageOps, UnidentifiedImageError
import pymupdf

from maintidoc.assistant import corpus
from maintidoc.assistant.grounding import verified_pdf_context
from maintidoc.assistant.live_workflow import ask_workflow,load_session,saved_sessions
from maintidoc.ingestion.model import IngestionError,Principal
from maintidoc.observability import observed, span, ACTIVE
from maintidoc.assistant.service_bindings import bindings_for,request_service_scope
from .http import PHOTO_BYTES
from .identity import SecurityError
from .storage import make_cipher,parse_hmac_keys,hmac_digest


_READ_GATES_GUARD=threading.Lock()
_READ_GATES:'weakref.WeakValueDictionary[str,threading.Lock]'=weakref.WeakValueDictionary()
_READ_GATE_TIMEOUT_S=30.0
_AUTHORIZATION_PHASE=ContextVar('maintidoc_authorization_phase',default=None)


def authorization_phase(app):
    """Group equivalent identity checks in a synchronous, model-free operation."""
    return app.authorization_phase() if isinstance(app,ScopedApp) else nullcontext()


@contextmanager
def _session_read_gate(sid):
    """Serialize in-process reads of one documentary session; bounded wait, then RESOURCE_LIMIT."""
    with _READ_GATES_GUARD:
        gate=_READ_GATES.get(sid)
        if gate is None:
            gate=threading.Lock();_READ_GATES[sid]=gate
    if not gate.acquire(timeout=_READ_GATE_TIMEOUT_S):raise IngestionError('RESOURCE_LIMIT')
    try:yield
    finally:gate.release()


def encode_photo(image):
    image.thumbnail((1600, 1600))
    output = io.BytesIO()
    image.save(output, format='JPEG', quality=90)
    return output.getvalue()


class Photos:
    """Owner-bound, encrypted, metadata-stripped temporary photographs."""
    def __init__(self,root,key,*,hmac_keys=None,retention=3600):
        self.path=Path(root)/'photos.sqlite3';self.path.parent.mkdir(parents=True,exist_ok=True)
        self.cipher,self.encryption_keys=make_cipher(key)
        self.hmac_key,self.verify_hmac_keys=parse_hmac_keys(key,hmac_keys)
        self.key=self.hmac_key;self.retention=retention
        with self.db() as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS photos(id TEXT PRIMARY KEY,owner TEXT NOT NULL,sha TEXT NOT NULL,payload BLOB NOT NULL,expires INTEGER NOT NULL)')

    @contextmanager
    def db(self):
        try:
            conn=sqlite3.connect(self.path,timeout=5)
            conn.execute('PRAGMA secure_delete=ON');conn.execute('PRAGMA max_page_count=16384')
            try:
                with conn:yield conn
            finally:conn.close()
        except sqlite3.Error:raise IngestionError('STORAGE_UNAVAILABLE') from None
    def owner(self,subject):return hmac_digest(self.hmac_key,'photo-owner:',subject)
    def owner_candidates(self,subject):return tuple(dict.fromkeys(hmac_digest(k,'photo-owner:',subject) for k in self.verify_hmac_keys))

    def put(self,owner,raw):
        import warnings
        if not isinstance(raw,bytes) or not 1<=len(raw)<=PHOTO_BYTES:raise IngestionError('RESOURCE_LIMIT')
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('error',Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(raw),formats=('JPEG','PNG','WEBP')) as source:
                    if source.width*source.height>20_000_000 or getattr(source,'n_frames',1)!=1:
                        raise IngestionError('RESOURCE_LIMIT')
                    clean=encode_photo(ImageOps.exif_transpose(source).convert('RGB'))
        except (UnidentifiedImageError,OSError,ValueError,SyntaxError,Image.DecompressionBombError,Image.DecompressionBombWarning):
            raise IngestionError('INVALID_IMAGE') from None
        pid=secrets.token_hex(16);sha=hashlib.sha256(clean).hexdigest()
        with self.db() as conn:
            conn.execute('DELETE FROM photos WHERE expires<?',(int(time.time()),))
            conn.execute('INSERT INTO photos VALUES (?,?,?,?,?)',(pid,self.owner(owner),sha,self.cipher.encrypt(clean),int(time.time())+self.retention))
        return dict(id=pid,sha256=sha)

    def entries(self,owner):
        candidates=self.owner_candidates(owner)
        placeholders=','.join('?' for _ in candidates)
        with self.db() as conn:
            return [dict(id=r[0],sha256=r[1]) for r in conn.execute(f'SELECT id,sha FROM photos WHERE owner IN ({placeholders}) AND expires>?',(*candidates,int(time.time())))]

    def read(self,owner,sha):
        candidates=self.owner_candidates(owner)
        placeholders=','.join('?' for _ in candidates)
        with self.db() as conn:
            row=conn.execute(f'SELECT payload FROM photos WHERE owner IN ({placeholders}) AND sha=? AND expires>?',(*candidates,sha,int(time.time()))).fetchone()
        if row is None:raise IngestionError('ACCESS_DENIED')
        return self.cipher.decrypt(row[0])

    def purge_expired(self):
        with self.db() as conn:return conn.execute('DELETE FROM photos WHERE expires<=?',(int(time.time()),)).rowcount


def _idp_recheck_seconds():
    raw=os.environ.get('MAINTIDOC_IDP_RECHECK_SECONDS','0')
    try:value=float(raw)
    except ValueError:return 0.0
    return value if 0<=value<=30 else 0.0


class ScopedApp:
    def __init__(self,base,identity,guard,private_root,photos,governance=None,*,processing=None,runtime_identity=None,local_guard=None):
        import manual_processing
        self.base=base;self.identity=identity;self.guard=guard
        self.local_guard=local_guard
        self.processing=manual_processing if processing is None else processing
        self._bound_processing=self.processing
        self.SUBJECT=identity.subject;self.ROOT=base.ROOT;self.__file__=__file__
        self.SESSION_ROOT=Path(private_root)/'documentary-sessions'
        self.photos=photos
        self.governance=governance
        if governance is not None:self.SESSION_STORE=governance.store
        if runtime_identity is not None:
            self.RUNTIME_IDENTITY=runtime_identity
        else:
            self.EXTRA_RUNTIME_FILES=tuple(sorted(p for p in Path(__file__).parent.iterdir()
                                                  if p.suffix in {'.py','.html','.js','.css'}))

    def __getattr__(self,name):return getattr(self.base,name)
    def check(self,*,boundary=False):
        # Job cancellation/state is checked on every call. The IdP session re-check
        # (JWKS refresh + introspection + revalidation, ~0.85 s each, ~56 per question)
        # MAY be reused for a short window per identity-bound scope (P7-S2 Lot 6) when the
        # owner opts in with MAINTIDOC_IDP_RECHECK_SECONDS>0. Default 0 = per-call checks.
        import time
        from .jobs import checkpoint
        checkpoint()
        if not boundary and _AUTHORIZATION_PHASE.get() is self:
            with span('auth.authorization_local'):
                self.local_guard()
            return
        window=_idp_recheck_seconds()
        now=time.monotonic()
        last=getattr(self,'_guard_ok_at',None)
        if not boundary and window and last is not None and 0<=now-last<window:return
        with span('auth.authorization'):
            self.guard()
        self._guard_ok_at=time.monotonic()

    @contextmanager
    def authorization_phase(self):
        if (self.local_guard is None or os.getenv('MAINTIDOC_AUTHORIZATION_PHASES','1')!='1'
                or _AUTHORIZATION_PHASE.get() is self):
            yield
            return
        self.check(boundary=True)
        token=_AUTHORIZATION_PHASE.set(self)
        try:
            yield
            self.check(boundary=True)
        finally:
            _AUTHORIZATION_PHASE.reset(token)

    def check_publication(self):
        self.check(boundary=True)
    def documents(self):self.check();return self.processing.documents()

    @observed('request.service_binding')
    def service(self,document):
        with span('request.service_guard'):
            self.check()

        def construct():
            with span('request.service_construct'):
                index=self.processing.service(document)
                # Bind a new adapter, never a shared local-owner instance.
                index.ingestion.principals={self.SUBJECT:Principal(self.identity.groups,False)}
                index.ingestion.known_groups=index.ingestion.known_groups|self.identity.groups
                return index

        scope=bindings_for(self)
        if (scope is None or self.processing is not self._bound_processing
                or not callable(getattr(self.processing,'service_binding_stamp',None))):
            return construct()

        def signature():
            with span('request.service_configuration'):
                if self.identity.subject != self.SUBJECT:
                    raise IngestionError('ACCESS_DENIED')
                return (self.processing.service_binding_stamp(), self.processing.service,
                        getattr(self.processing,'service_at',None), self.SUBJECT, frozenset(self.identity.groups))

        # Only a trusted factory bound at construction can opt into reuse.
        # Replaced factories still construct fresh adapters.
        key=document['sha256']
        index,hit=scope.resolve(key, int(document['pages']), signature, construct)
        if index.ingestion.principals != {self.SUBJECT:Principal(self.identity.groups,False)}:
            raise IngestionError('ACCESS_DENIED')
        ACTIVE.get().count(cache_hits=int(hit),cache_misses=int(not hit))
        return index

    def ready_service(self,document):return self.service(document)

    def current_document(self,document):
        job=self.state(document)
        if not job or job.get('status')!='INDEXED':raise IngestionError('ACCESS_DENIED')
        self.service(document)._active(self.SUBJECT,job['index_id'])
        result=self.processing.current_document(document)
        self.check();return result

    def registered_images(self):self.check();return self.photos.entries(self.SUBJECT)
    def read_registered_image(self,entry):self.check();return self.photos.read(self.SUBJECT,entry['sha256'])

    def authorize_result(self,document,result,index=None):
        with self.authorization_phase():
            self.check()
            if 'corpus_sources' not in result:raise IngestionError('ACCESS_DENIED')
            value=corpus.authorize(self,result)
            if self.governance:
                self.governance.guard.inspect(result.get('evidence',[]))
                self.governance.guard.inspect(result.get('answer',{}))
            self.check()
        return value

    @contextmanager
    def gpu_session(self,index):
        if self.governance:self.governance.reserve(self.SUBJECT,'gpu')
        with self.base.gpu_session(index):yield

    def worker(self,index,folder,phase,**values):
        self.check()
        if self.governance:
            for name in ('question','visual_query'):
                if isinstance(values.get(name),str):values[name]=self.governance.guard.minimize(values[name])
            if 'texts' in values:values['texts']=[self.governance.guard.minimize(x) for x in values['texts']]
        result=self.base.worker(index,folder,phase,**values);self.check();return result

    def generate(self,question,evidence,*args,**kwargs):
        self.check()
        if self.governance:self.governance.guard.inspect(evidence)
        value,metadata=self.base.generate(question,evidence,*args,**kwargs)
        if self.governance:self.governance.guard.inspect(value)
        self.check();return value,metadata

    def coverage_value(self,question,value,context):
        self.check()
        if self.governance:self.governance.guard.inspect([question,value])
        result=self.base.coverage_value(question,value,context)
        self.check()
        return result

    def review_value(self,question,value,evidence,*args,**kwargs):
        self.check()
        if self.governance:self.governance.guard.inspect([value,evidence])
        result=self.base.review_value(question,value,evidence,*args,**kwargs);self.check();return result


def public_result(result):
    """Approved display data only; no local paths/runtime requests/checkpoints."""
    execution = result['execution']
    outcome = dict(session_id=result['orchestration']['session_id'],answer=result['answer'],
                evidence=[{k:e[k] for k in ('evidence_id','page','document_id','source_sha256','kind','text') if k in e}
                          for e in result['evidence']],
                budget=execution['budget'])
    if 'calculation' in outcome['answer']:
        from maintidoc.assistant.calculations import presentation
        from maintidoc.assistant.grounding import normalized
        outcome['calculation'] = presentation(outcome['answer'],normalize=normalized)
    if (outcome['answer'].get('decision')=='answer'
            and (execution.get('review') or {}).get('critique',{}).get('answer_coverage')=='partial'):
        outcome['partial_answer'] = True
    if outcome['answer'].get('decision'):
        from maintidoc.assistant.grounding import decision_category
        outcome['decision_category'] = decision_category(
            outcome['answer'], (execution.get('review') or {}).get('critique'))
    retrieval = execution.get('retrieval') or {}
    if (retrieval.get('candidate_generic_route') == 'degraded'
            or retrieval.get('ranking_mode') == 'unscored_degraded'):
        # P02 (CHG-0414): the cross-encoder was unavailable (memory). The result is
        # explicitly marked; a claim-less non-answer is "insufficient ranking", never
        # presented as a documentary abstention.
        outcome['retrieval_degraded'] = True
        if outcome['answer'].get('decision') in {'abstain', 'clarify'} and not outcome['answer'].get('claims'):
            outcome['decision_category'] = 'ranking_insufficient'
    return outcome


class Documentary:
    def __init__(self,base,private_root,photos,governance=None,*,runtime_identity=None):
        self.base=base;self.private_root=Path(private_root);self.photos=photos;self.governance=governance
        self.runtime_identity=runtime_identity
    def scoped(self,identity,guard,*,local_guard=None):
        return ScopedApp(self.base,identity,guard,self.private_root,self.photos,self.governance,
                         runtime_identity=self.runtime_identity,local_guard=local_guard)

    def listing(self,app):
        allowed=[]
        for document in app.documents():
            job=app.state(document)
            if not job or job.get('status')!='INDEXED':continue
            try:
                index=app.service(document);index._active(app.SUBJECT,job['index_id'])
            except IngestionError as error:
                if error.code=='ACCESS_DENIED':continue
                raise
            name=document.get('original_filename') or Path(document['path']).name
            allowed.append(dict(source_sha256=document['sha256'],name=self.governance.guard.minimize(name) if self.governance else name))
        app.check();return allowed

    def source(self,app,sha,page=None):
        if len(sha)!=64 or any(x not in '0123456789abcdef' for x in sha):raise IngestionError('ACCESS_DENIED')
        document=next((d for d in app.documents() if d['sha256']==sha),None)
        if document is None:raise IngestionError('ACCESS_DENIED')
        document=app.current_document(document);job=app.state(document);index=app.service(document)
        data=index.ingestion.source(app.SUBJECT,job['generation_id'])
        if hashlib.sha256(data).hexdigest()!=sha:raise IngestionError('CONSISTENCY_FAILED')
        if page is not None:
            with pymupdf.open(stream=data,filetype='pdf') as pdf:
                if type(page) is not int or not 1<=page<=len(pdf):raise IngestionError('ACCESS_DENIED')
                p=pdf[page-1];scale=min(2,1800/max(p.rect.width,p.rect.height))
                data=p.get_pixmap(matrix=pymupdf.Matrix(scale,scale),alpha=False).tobytes('png')
        index._active(app.SUBJECT,job['index_id']);app.check()
        return data

    def ask(self,app,question,photo_id=None,*,conversation_context=None):
        result, _ = self.execute(app,question,photo_id,conversation_context=conversation_context)
        return public_result(result)

    def execute(self,app,question,photo_id=None,*,conversation_context=None,text_only=False):
        """Run governed documentary inference and return internal evidence and settings.

        HTTP publishes only through ask. The direct qualification runner also
        uses this method and can suppress visuals for its paired control.
        """
        if self.governance:
            with self.governance.question(app.SUBJECT) as folder:
                app.EXECUTION_ROOT=folder
                question=self.governance.guard.minimize(question)
                self.governance.guard.inspect(question)
                if conversation_context is not None:
                    conversation_context=self.governance.guard.minimize(conversation_context)
                    self.governance.guard.inspect(conversation_context)
                return self._ask(app,question,photo_id,conversation_context=conversation_context,text_only=text_only)
        return self._ask(app,question,photo_id,conversation_context=conversation_context,text_only=text_only)

    def _ask(self,app,question,photo_id=None,*,conversation_context=None,text_only=False):
        photo_sha=None
        if photo_id:
            photo=next((p for p in app.registered_images() if p['id']==photo_id),None)
            if photo is None:raise IngestionError('ACCESS_DENIED')
            photo_sha=photo['sha256']
        from maintidoc.assistant.request_router import scoped_documentary_settings

        settings = scoped_documentary_settings(app, question, photo_sha)
        if text_only:
            settings = {**settings, 'visual': '', 'images': 0}
        kwargs = {'conversation_context': conversation_context} if conversation_context else {}
        result=ask_workflow(None,question,visual_query=settings['visual'],photo_sha=photo_sha,
                            pages=settings['pages'],images=settings['images'],context=settings['context'],
                            documentary_only=True,corpus_mode=True,app=app,**kwargs)
        app.check();return result,settings

    def load(self,app,sid):
        # SessionStore.lock refuses any concurrent holder (timeout=0). Readers inside this
        # process (UI polling, API re-reads, job views) wait for each other here instead of
        # failing with RESOURCE_LIMIT; every read still re-authorizes fully under that lock.
        with authorization_phase(app), request_service_scope(app), verified_pdf_context():
            with _session_read_gate(sid):
                value=load_session(None,sid,app=app,terminal_read=True)
            app.check()
            result=public_result(value)
        return result

    def sessions(self,app):
        visible=[]
        for row in saved_sessions(None,corpus_mode=True,app=app):
            if row['status'] in {'RUNNING','FAILED'}:continue
            try:self.load(app,row['id'])
            except IngestionError as error:
                if error.code in {'ACCESS_DENIED','SESSION_INCOMPLETE','CONSISTENCY_FAILED','RESOURCE_LIMIT'}:continue
                raise
            visible.append(row)
        app.check();return visible
