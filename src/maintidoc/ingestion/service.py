from maintidoc.observability import observed, worker_environment
import base64
import json
import logging
import os
from pathlib import Path
import subprocess
import tempfile
import uuid
from dataclasses import asdict
from .model import Config, IngestionError, canonical, digest

log=logging.getLogger('maintidoc.ingestion')


class IngestionService:
    """Trusted server-side identity directory; callers provide subject, NEVER groups.

    S1 uses injected local principals for synthetic demo/tests, not an HTTP identity
    provider. Call this behind verified authentication when exposing an API later.
    """
    def __init__(self, database, objects, principals, known_groups, families, config=None):
        if config is None:
            config = Config()
        config.validate()
        self.database=database;self.objects=objects;self.principals=dict(principals)
        self.known_groups=frozenset(known_groups);self.families=frozenset(families);self.config=config

    def principal(self, subject, write=False):
        principal=self.principals.get(subject)
        if (not principal or not principal.groups or not principal.groups<=self.known_groups
            or (write and not principal.ingest)):
            raise IngestionError('ACCESS_DENIED')
        return principal

    def initialize(self):
        try:self.database.initialize();self.objects.initialize()
        except Exception:raise IngestionError('STORAGE_UNAVAILABLE') from None

    def ingest(self, subject, request, source):
        self.principal(subject,write=True)
        try:
            request.validate(self.known_groups,self.families)
            with self.database.lock('maintenance',shared=True), self.database.lock('document:'+request.document_id):
                return self._ingest(subject,request,source)
        except IngestionError:raise
        except Exception:raise IngestionError('STORAGE_UNAVAILABLE') from None

    def _ingest(self, subject, request, source):
        principal=self.principal(subject,write=True)
        request.validate(self.known_groups,self.families)
        if not set(request.authorized_groups)<=principal.groups:
            raise IngestionError('ACCESS_DENIED')
        if not isinstance(source,bytes) or not source:raise IngestionError('INVALID_PDF')
        if len(source)>self.config.max_bytes:raise IngestionError('RESOURCE_LIMIT')
        sha=digest(source)
        implementation=digest(b''.join(p.read_bytes() for p in sorted(Path(__file__).parent.glob('*.py'))))
        identity=[request.document_id,request.version,sha,self.config.manifest(),implementation]
        generation=str(uuid.uuid5(uuid.NAMESPACE_URL,canonical(identity)))
        prefix=digest(canonical([request.document_id,request.version]).encode())+'/'+generation
        source_key=prefix+'/source.pdf'
        manifest=dict(schema_revision=self.config.schema_revision,source_sha256=sha,config=self.config.manifest(),generation_id=generation,implementation_sha256=implementation)
        reserved=False
        try:
            state=self.database.reserve(request,sha,generation,source_key,manifest);reserved=True
            if state=='EXTRACTED':
                return self.report(subject,generation)
            self.objects.put(source_key,source)
            with self.database.lock('gpu'):
                result=self._extract(source)
            if 'error' in result:raise IngestionError(result['error'])
            for name,blob in result['artifacts'].items():
                self.objects.put(prefix+'/'+name,base64.b64decode(blob))
            elements=[]
            for item in result['elements']:
                if type(item['page']) is not int or not 1<=item['page']<=len(result['pages']):
                    raise IngestionError('CONSISTENCY_FAILED')
                item.update(document_id=request.document_id,version=request.version,equipment_type=request.equipment_type,
                            authorized_groups=list(request.authorized_groups),source_sha256=sha,
                            object_key=prefix+'/'+item.pop('asset'),generation_id=generation)
                elements.append(item)
            manifest.update(extraction=result['extraction'],warnings=result['warnings'],pages=len(result['pages']),elements=len(elements))
            self.database.finish(generation,result['pages'],elements,manifest)
            log.info('ingestion_finished generation=%s pages=%s elements=%s',generation,len(result['pages']),len(elements))
            return self.report(subject,generation)
        except Exception as e:
            if reserved:
                try:self.database.fail(generation)
                except Exception:pass  # Original failure retained; state never becomes active.
            code=e.code if isinstance(e,IngestionError) else 'STORAGE_UNAVAILABLE'
            log.warning('ingestion_failed generation=%s code=%s',generation,code)
            raise IngestionError(code) from None

    @observed('ingestion.extract')
    def _extract(self, source):
        with tempfile.TemporaryDirectory(prefix='maintidoc-s1-') as folder:
            folder=Path(folder);pdf=folder/'input.pdf';pdf.write_bytes(source)
            request=folder/'request.json';out=folder/'result.json'
            request.write_text(json.dumps({'path':str(pdf),'config':self.config.manifest()}),encoding='utf-8')
            env=worker_environment(dict(os.environ))
            paths=[str(Path(__file__).resolve().parents[2])]
            if self.config.worker_pythonpath:paths.append(self.config.worker_pythonpath)
            env['PYTHONPATH']=os.pathsep.join(paths)
            try:
                proc=subprocess.run([self.config.worker_python,'-m','maintidoc.ingestion.worker',str(request),str(out)],
                                    env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                    timeout=self.config.timeout_seconds,check=False)
            except subprocess.TimeoutExpired:raise IngestionError('RESOURCE_LIMIT') from None
            if proc.returncode or not out.is_file():raise IngestionError('EXTRACTION_FAILED')
            if out.stat().st_size > self.config.max_result_bytes:
                raise IngestionError('RESOURCE_LIMIT')
            return json.loads(out.read_text(encoding='utf-8'))

    def report(self, subject, generation):
        row, elements = self._authorized_elements(subject, generation, self.database.elements)
        return dict(generation_id=generation, status=row['status'], manifest=row['manifest'], elements=elements)

    def profile_elements(self, subject, generation, *, policy_revision):
        _, elements = self._authorized_elements(subject, generation, self.database.profile_elements,
                                               expected_revision=policy_revision)
        return elements

    def _authorized_elements(self, subject, generation, read, *, expected_revision=None):
        principal=self.principal(subject)
        try:
            row=self.database.authorized(generation,principal.groups)
            revision = row['policy_revision']
            if expected_revision is not None and revision != expected_revision:
                raise IngestionError('ACCESS_DENIED')
            elements=read(generation)
            current=self.database.authorized(generation,principal.groups)
            if current['policy_revision'] != revision:
                raise IngestionError('ACCESS_DENIED')
            return row, elements
        except IngestionError:raise
        except Exception:raise IngestionError('STORAGE_UNAVAILABLE') from None

    def source(self, subject, generation, element_id=None):
        principal=self.principal(subject)
        try:
            row=self.database.authorized(generation,principal.groups)
            key,sha=row['source_key'],row['source_sha256']
            if element_id is not None:
                elements=self.database.elements(generation)
                item=next((e for e in elements if e['element_id']==element_id),None)
                if item is None:raise IngestionError('ACCESS_DENIED')
                key,sha=item['object_key'],item['asset_sha256']
            # Current authority checked again before binary access, no public URLs.
            self.database.authorized(generation,principal.groups)
            data=self.objects.get(key,sha)
            current=self.database.authorized(generation,principal.groups)
            if current['policy_revision']!=row['policy_revision']:raise IngestionError('ACCESS_DENIED')
            return data
        except IngestionError:raise
        except Exception:raise IngestionError('STORAGE_UNAVAILABLE') from None
