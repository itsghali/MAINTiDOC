import inspect
import logging
import uuid
from maintidoc.ingestion.model import IngestionError,canonical,digest
from .model import IndexConfig,modality,vector_hash
from .database import IndexDatabase
from .vectors import VectorStore,COLLECTIONS,point_id,selector
from .encoder import encode

log=logging.getLogger('maintidoc.indexing')


class IndexService:
    def __init__(self,ingestion,vectors=None,config=None):
        if config is None:
            config = IndexConfig()
        self.ingestion=ingestion
        self.database=IndexDatabase(ingestion.database)
        self.vectors=vectors if vectors is not None else VectorStore()
        self.config=config

    def initialize(self):
        try:
            self.database.initialize();self.vectors.initialize()
        except IngestionError:raise
        except Exception:raise IngestionError('STORAGE_UNAVAILABLE') from None

    def _source(self,subject,generation,write=False,element_ids=None):
        principal=self.ingestion.principal(subject,write=write)
        row=self.ingestion.database.authorized(generation,principal.groups)
        if (not row['authorized_groups'] or not set(row['authorized_groups'])<=self.ingestion.known_groups
            or (write and not set(row['authorized_groups'])<=principal.groups)):
            raise IngestionError('ACCESS_DENIED')
        params=inspect.signature(self.ingestion.report).parameters
        if element_ids is not None and ('element_ids' in params or any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())):
            report=self.ingestion.report(subject,generation,element_ids=element_ids)
        else:
            report=self.ingestion.report(subject,generation)
        for element in report['elements']:
            if (set(element['authorized_groups'])!=set(row['authorized_groups'])
                or element['document_id']!=row['document_id'] or element['version']!=row['version']
                or element['generation_id']!=generation or element['source_sha256']!=row['source_sha256']):
                raise IngestionError('CONSISTENCY_FAILED')
        return row,report

    def _active(self,subject,index_id):
        principal=self.ingestion.principal(subject)
        row=self.database.authorized(index_id,principal.groups)
        if (not row['authorized_groups'] or not set(row['authorized_groups'])<=self.ingestion.known_groups
            or set(row['manifest']['authorized_groups'])!=set(row['authorized_groups'])
            or row['manifest']['source_sha256']!=row['source_sha256']):
            raise IngestionError('ACCESS_DENIED')
        return row,principal

    def build(self,subject,extraction_generation):
        try:
            row,_=self._source(subject,extraction_generation,write=True)
            with self.ingestion.database.lock('maintenance',shared=True), self.ingestion.database.lock('document:'+row['document_id']):
                return self._build(subject,extraction_generation)
        except IngestionError:raise
        except Exception:raise IngestionError('STORAGE_UNAVAILABLE') from None

    def _build(self,subject,extraction_generation):
        index_id=None
        try:
            row,report=self._source(subject,extraction_generation,write=True)
            models=self.config.manifest()
            index_id=str(uuid.uuid5(uuid.NAMESPACE_URL,canonical([extraction_generation,models])))
            grouped={kind:[e for e in report['elements'] if modality(e)==kind] for kind in COLLECTIONS}
            manifest=dict(index_id=index_id,extraction_generation=extraction_generation,
                          document_id=row['document_id'],version=row['version'],source_sha256=row['source_sha256'],
                          authorized_groups=row['authorized_groups'],models=models,
                          counts={k:len(v) for k,v in grouped.items()},vectors={})
            previous=self.database.reserve(index_id,extraction_generation,row['document_id'],row['version'],manifest)
            if previous['status']=='ACTIVE':
                manifest=previous['manifest']
                self._verify(subject,index_id,manifest,report,verify_objects=True)
                self._active(subject,index_id)
                return manifest
            # Verify exact original and every distinct visual asset BEFORE GPU encoding.
            self.ingestion.source(subject,extraction_generation)
            images=[self.ingestion.objects.get(e['object_key'],e['asset_sha256']) for e in grouped['visual']]
            with self.ingestion.database.lock('gpu'):
                result=encode(models['config'],self.ingestion,[e['text'] for e in grouped['text']],images)
            for kind in COLLECTIONS:
                manifest['vectors'][kind]={point_id(kind,index_id,e['element_id']):vector_hash(v,COLLECTIONS[kind][1])
                                          for e,v in zip(grouped[kind],result[kind])}
                if len(result[kind])!=len(grouped[kind]):raise IngestionError('CONSISTENCY_FAILED')
                self.vectors.write(kind,index_id,grouped[kind],result[kind])
            manifest['execution']=result['execution']
            self._verify(subject,index_id,manifest,report,verify_objects=True)
            # No serving pointer changes until both stores and source authority verified.
            current,_=self._source(subject,extraction_generation,write=True)
            if set(current['authorized_groups'])!=set(manifest['authorized_groups']):raise IngestionError('ACCESS_DENIED')
            self.database.activate(index_id,manifest,current['authorized_groups'])
            self._active(subject,index_id)
            log.info('index_activated index=%s text=%s visual=%s',index_id,manifest['counts']['text'],manifest['counts']['visual'])
            return manifest
        except Exception as e:
            if index_id:
                try:self.database.fail(index_id)
                except Exception:pass
            code=e.code if isinstance(e,IngestionError) else 'STORAGE_UNAVAILABLE'
            log.warning('index_failed index=%s code=%s',index_id,code)
            raise IngestionError(code) from None

    def _records(self,subject,kind,index_id,manifest,report,element_ids=None):
        if kind not in COLLECTIONS:raise IngestionError('INVALID_METADATA')
        principal=self.ingestion.principal(subject)
        source={e['element_id']:e for e in report['elements'] if modality(e)==kind}
        if element_ids is not None:
            source={k:v for k,v in source.items() if k in element_ids}
            if not source:return []
        filt=selector(index_id,manifest['document_id'],manifest['version'],manifest['extraction_generation'],principal.groups,element_ids)
        records=self.vectors.read(kind,filt)
        expected={point_id(kind,index_id,k):v for k,v in source.items()}
        if set(expected)!=set(str(r.id) for r in records):raise IngestionError('CONSISTENCY_FAILED')
        for record in records:
            pid=str(record.id);element=expected[pid]
            sha=manifest['vectors'][kind][pid]
            expected_payload=dict(element,index_id=index_id,vector_sha256=sha)
            actual_payload=dict(record.payload)
            expected_bbox=expected_payload.pop('bbox')
            actual_bbox=actual_payload.pop('bbox',None)
            # Qdrant's JSON float round-trip may differ by one binary ULP.
            # Only PDF geometry accepts an absolute 1e-9 point tolerance.
            valid_bbox=(isinstance(actual_bbox,list) and len(actual_bbox)==4
                        and all(isinstance(a,(int,float)) and abs(a-b)<=1e-9
                                for a,b in zip(actual_bbox,expected_bbox)))
            if (not valid_bbox or vector_hash(record.vector,COLLECTIONS[kind][1])!=sha
                or actual_payload!=expected_payload):
                raise IngestionError('CONSISTENCY_FAILED')
        return records

    def _verify(self,subject,index_id,manifest,report,verify_objects):
        from qdrant_client import models
        for kind,(name,_) in COLLECTIONS.items():
            self._records(subject,kind,index_id,manifest,report)
            # Administrative generation count: no payload is returned globally.
            count=self.vectors.client.count(name,count_filter=models.Filter(must=[models.FieldCondition(
                key='index_id',match=models.MatchValue(value=index_id))]),exact=True).count
            if count!=manifest['counts'][kind]:raise IngestionError('CONSISTENCY_FAILED')
        if verify_objects:
            self.ingestion.source(subject,manifest['extraction_generation'])
            seen=set()
            for e in report['elements']:
                if e['object_key'] not in seen:
                    self.ingestion.objects.get(e['object_key'],e['asset_sha256']);seen.add(e['object_key'])
        self._source(subject,manifest['extraction_generation'])

    def read(self,subject,index_id,kind,element_ids=None):
        try:
            row,_=self._active(subject,index_id)
            _,report=self._source(subject,row['extraction_generation'],element_ids=element_ids)
            records=self._records(subject,kind,index_id,row['manifest'],report,element_ids)
            current,_=self._active(subject,index_id)
            if current['manifest']!=row['manifest'] or current['authorized_groups']!=row['authorized_groups'] or current['policy_revision']!=row['policy_revision']:
                raise IngestionError('ACCESS_DENIED')
            return records
        except IngestionError:raise
        except Exception:raise IngestionError('STORAGE_UNAVAILABLE') from None

    def source(self,subject,index_id,element_id):
        try:
            row,_=self._active(subject,index_id)
            _,report=self._source(subject,row['extraction_generation'],element_ids=[element_id])
            element=next((e for e in report['elements'] if e['element_id']==element_id),None)
            if element is None:raise IngestionError('ACCESS_DENIED')
            kind=modality(element)
            if not kind or not self.read(subject,index_id,kind,[element_id]):raise IngestionError('ACCESS_DENIED')
            self._active(subject,index_id)
            data=self.ingestion.source(subject,row['extraction_generation'],element_id)
            current,_=self._active(subject,index_id)
            if current['policy_revision']!=row['policy_revision']:raise IngestionError('ACCESS_DENIED')
            return data
        except IngestionError:raise
        except Exception:raise IngestionError('STORAGE_UNAVAILABLE') from None

    def change_access(self,subject,document_id,groups):
        try:
            with self.ingestion.database.lock('maintenance',shared=True):
                return self._change_access(subject,document_id,groups)
        except IngestionError:raise
        except Exception:raise IngestionError('STORAGE_UNAVAILABLE') from None

    def _change_access(self,subject,document_id,groups):
        """Local administrative operation; blocked on any interrupted synchronization.

        An empty group set revokes the document. Repeating a nonempty request
        reconciles an interrupted change; old rights are never restored implicitly.
        """
        from psycopg.types.json import Jsonb
        from qdrant_client import models
        try:
            principal=self.ingestion.principal(subject,write=True)
            groups=sorted(set(groups))
            if not set(groups)<=principal.groups:raise IngestionError('ACCESS_DENIED')
            with self.ingestion.database.lock('document:'+document_id):
                with self.ingestion.database.connection() as c:
                    docs=c.execute('SELECT authorized_groups FROM s1_documents WHERE document_id=%s',(document_id,)).fetchall()
                    if not docs or any(not set(d['authorized_groups'])<=principal.groups for d in docs):
                        raise IngestionError('ACCESS_DENIED')
                    c.execute('INSERT INTO s3_document_policy VALUES (%s,true,1) ON CONFLICT(document_id) DO UPDATE SET blocked=true,revision=s3_document_policy.revision+1',(document_id,))
                if not groups:return {'document_id':document_id,'blocked':True}
                # Durable authority block is committed BEFORE modifying any projection.
                with self.ingestion.database.connection() as c:
                    c.execute('UPDATE s1_documents SET authorized_groups=%s WHERE document_id=%s',(groups,document_id))
                    c.execute("UPDATE s1_elements SET metadata=jsonb_set(metadata,'{authorized_groups}',%s) WHERE generation_id IN (SELECT generation_id FROM s1_generations WHERE document_id=%s)", (Jsonb(groups),document_id))
                    runs=c.execute('SELECT * FROM s2_index_runs WHERE document_id=%s',(document_id,)).fetchall()
                verified_objects=set()
                for run in runs:
                    manifest=dict(run['manifest'],authorized_groups=groups)
                    for kind,(name,_) in COLLECTIONS.items():
                        filt=models.Filter(must=[models.FieldCondition(key='index_id',match=models.MatchValue(value=run['index_id']))])
                        self.vectors.client.set_payload(name,{'authorized_groups':groups},points=filt,wait=True)
                    if run['status'] in ('ACTIVE','RETIRED'):
                        report={'elements':self.ingestion.database.elements(run['extraction_generation'])}
                        for kind,(name,_) in COLLECTIONS.items():
                            self._records(subject,kind,run['index_id'],manifest,report)
                            filt=models.Filter(must=[models.FieldCondition(key='index_id',match=models.MatchValue(value=run['index_id']))])
                            if self.vectors.client.count(name,count_filter=filt,exact=True).count!=manifest['counts'][kind]:
                                raise IngestionError('CONSISTENCY_FAILED')
                        with self.ingestion.database.connection() as c:
                            source=c.execute('SELECT g.source_key,d.source_sha256 FROM s1_generations g JOIN s1_documents d USING(document_id,version) WHERE generation_id=%s',(run['extraction_generation'],)).fetchone()
                        assets=[(source['source_key'],source['source_sha256'])]+[(e['object_key'],e['asset_sha256']) for e in report['elements']]
                        for key,sha in assets:
                            if (key,sha) not in verified_objects:
                                self.ingestion.objects.get(key,sha);verified_objects.add((key,sha))
                    with self.ingestion.database.connection() as c:
                        c.execute('UPDATE s2_index_runs SET manifest=%s WHERE index_id=%s',(Jsonb(manifest),run['index_id']))
                with self.ingestion.database.connection() as c:
                    c.execute('UPDATE s3_document_policy SET blocked=false WHERE document_id=%s',(document_id,))
                return {'document_id':document_id,'blocked':False,'authorized_groups':groups}
        except IngestionError:raise
        except Exception:raise IngestionError('STORAGE_UNAVAILABLE') from None

    def rollback(self,subject,index_id):
        try:
            with self.ingestion.database.lock('maintenance',shared=True):
                return self._rollback(subject,index_id)
        except IngestionError:raise
        except Exception:raise IngestionError('STORAGE_UNAVAILABLE') from None

    def _rollback(self,subject,index_id):
        """Re-verify a retained generation against CURRENT authority before activation."""
        try:
            self.ingestion.principal(subject,write=True)
            with self.ingestion.database.connection() as c:
                row=c.execute('SELECT * FROM s2_index_runs WHERE index_id=%s',(index_id,)).fetchone()
            if not row or row['status'] not in ('ACTIVE','RETIRED'):raise IngestionError('ACCESS_DENIED')
            with self.ingestion.database.lock('document:'+row['document_id']):
                current,report=self._source(subject,row['extraction_generation'],write=True)
                if set(current['authorized_groups'])!=set(row['manifest']['authorized_groups']):raise IngestionError('ACCESS_DENIED')
                self._verify(subject,index_id,row['manifest'],report,verify_objects=True)
                self.database.activate(index_id,row['manifest'],current['authorized_groups'])
                self._active(subject,index_id)
                return row['manifest']
        except IngestionError:raise
        except Exception:raise IngestionError('STORAGE_UNAVAILABLE') from None
