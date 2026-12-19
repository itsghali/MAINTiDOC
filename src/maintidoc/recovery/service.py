"""Local maintenance backup/recovery. No public endpoint or automatic promotion."""
import hashlib
import json
import logging
from pathlib import Path
from urllib.parse import quote, urlparse

import httpx
from psycopg import sql
from psycopg.types.json import Jsonb
from qdrant_client import models

from maintidoc.ingestion.model import IngestionError,canonical,digest
from maintidoc.ingestion.storage import Postgres
from maintidoc.indexing.model import IndexConfig
from maintidoc.context_index import (
    config_from_record, service_from_config
)
from maintidoc.indexing.vectors import COLLECTIONS

log=logging.getLogger('maintidoc.recovery')
TABLES=('s1_documents','s1_generations','s1_pages','s1_elements','s2_index_runs','s2_active_indexes','s3_document_policy')
JSON_COLUMNS={'manifest','metadata'}


def file_hash(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()


def rows(database):
    with database.connection() as c:
        c.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
        return {table:sorted([dict(r) for r in c.execute(sql.SQL('SELECT * FROM {}').format(sql.Identifier(table)))],key=canonical) for table in TABLES}


def references(data):
    docs={(d['document_id'],d['version']):d for d in data['s1_documents']}
    refs={}
    def add(key,sha):
        if key in refs and refs[key]!=sha:raise IngestionError('CONSISTENCY_FAILED')
        refs[key]=sha
    for g in data['s1_generations']:add(g['source_key'],docs[(g['document_id'],g['version'])]['source_sha256'])
    for e in data['s1_elements']:add(e['metadata']['object_key'],e['metadata']['asset_sha256'])
    return refs


class _AdministrativePostgres(Postgres):
    """Internal maintenance connection; never selected by a request parameter.

    Only Recovery creates this instance while holding exclusive maintenance.
    Ordinary app connections always obey the durable global recovery guard.
    Documentary ACL and generation checks still apply on this connection.
    """
    def connection(self):
        connection=super().connection()
        try:
            connection.execute("SELECT set_config('maintidoc.recovery','on',false)")
            connection.commit()
            return connection
        except Exception:
            connection.close();raise


class Recovery:
    """Trusted local operator, with a known source authority and empty isolated target.

    Filesystem hashes provide integrity against an operator-held manifest hash;
    they do not provide a new signing/authentication protocol.
    """
    def __init__(self,index):self.index=index;self.ingestion=index.ingestion

    def _operator(self,subject,data):
        principal=self.ingestion.principal(subject,write=True)
        if any(not set(d['authorized_groups'])<=principal.groups for d in data['s1_documents']):raise IngestionError('ACCESS_DENIED')
        return principal

    def _guard(self,blocked):
        with self.ingestion.database.connection() as c:
            c.execute('UPDATE s4_recovery_guard SET blocked=%s WHERE singleton=1',(blocked,))

    def _unblocked(self):
        with self.ingestion.database.connection() as c:
            if c.execute('SELECT blocked FROM s4_recovery_guard WHERE singleton=1').fetchone()['blocked']:raise IngestionError('ACCESS_DENIED')

    def backup(self,subject,directory):
        directory=Path(directory)
        try:
            self.ingestion.principal(subject,write=True)
            directory.mkdir(parents=True,exist_ok=False)
            with self.ingestion.database.lock('maintenance'):
                self._unblocked();data=rows(self.ingestion.database);self._operator(subject,data)
                # Only pinned models/configurations with local files; no model copies.
                self._models(data)
                files={};objects={}
                (directory/'metadata.json').write_text(canonical(data),encoding='utf-8')
                files['metadata.json']=file_hash(directory/'metadata.json')
                (directory/'objects').mkdir();(directory/'snapshots').mkdir()
                for key,sha in references(data).items():
                    blob=self.ingestion.objects.get(key,sha);relative='objects/'+sha+'.bin'
                    path=directory/relative
                    if not path.exists():
                        with path.open('xb') as f:f.write(blob)
                    files[relative]=sha;objects[key]={'file':relative,'sha256':sha}
                snapshots={};counts={}
                base=urlparse(self.index.vectors.url)
                if base.username or base.password or base.scheme not in ('http','https'):raise IngestionError('INVALID_CONFIG')
                for kind,(name,_) in COLLECTIONS.items():
                    counts[kind]=self.index.vectors.client.count(name,exact=True).count
                    snap=self.index.vectors.client.create_snapshot(name,wait=True)
                    relative='snapshots/'+kind+'.snapshot';path=directory/relative
                    url=self.index.vectors.url.rstrip('/')+'/collections/'+quote(name,safe='')+'/snapshots/'+quote(snap.name,safe='')
                    from maintidoc.security import outbound
                    outbound.url(url)
                    with httpx.stream('GET',url,timeout=120,trust_env=False,follow_redirects=False) as response:
                        response.raise_for_status()
                        with path.open('xb') as f:
                            for block in response.iter_bytes():f.write(block)
                    files[relative]=file_hash(path);snapshots[kind]={'file':relative,'server_name':snap.name,'count':counts[kind]}
                manifest={'schema_revision':1,'tables':list(TABLES),'files':files,'objects':objects,'snapshots':snapshots,
                          'counts':counts,'metadata_counts':{t:len(r) for t,r in data.items()},
                          'qdrant_version':self.index.vectors.client.info().version,
                          'scope':'Entire dedicated phase1 namespace; metadata, referenced objects, both vector collections; no model weights/secrets',
                          'active_indexes':data['s2_active_indexes']}
                (directory/'manifest.json').write_text(canonical(manifest),encoding='utf-8')
            result={'directory':str(directory.resolve()),'manifest_sha256':file_hash(directory/'manifest.json'),'counts':counts,
                    'files':len(files),'bytes':sum((directory/p).stat().st_size for p in files)}
            log.info('backup_complete files=%s bytes=%s',result['files'],result['bytes']);return result
        except IngestionError:raise
        except Exception:raise IngestionError('BACKUP_FAILED') from None

    @staticmethod
    def verify(directory,expected_manifest_sha256):
        directory=Path(directory).resolve()
        try:
            if file_hash(directory/'manifest.json')!=expected_manifest_sha256:raise IngestionError('BACKUP_INVALID')
            manifest=json.loads((directory/'manifest.json').read_text(encoding='utf-8'))
            if 'metadata.json' not in manifest['files']:raise IngestionError('BACKUP_INVALID')
            if manifest['schema_revision']!=1 or manifest['tables']!=list(TABLES) or manifest['qdrant_version']!='1.20.0':raise IngestionError('BACKUP_INVALID')
            for relative,sha in manifest['files'].items():
                path=(directory/relative).resolve()
                if not path.is_relative_to(directory) or not path.is_file() or file_hash(path)!=sha:raise IngestionError('BACKUP_INVALID')
            data=json.loads((directory/'metadata.json').read_text(encoding='utf-8'))
            if set(data)!=set(TABLES) or any(len(data[t])!=manifest['metadata_counts'][t] for t in TABLES):raise IngestionError('BACKUP_INVALID')
            refs=references(data)
            if set(refs)!=set(manifest['objects']):raise IngestionError('BACKUP_INVALID')
            for key,sha in refs.items():
                entry=manifest['objects'][key]
                if entry['sha256']!=sha or entry['file']!='objects/'+sha+'.bin' or manifest['files'].get(entry['file'])!=sha:raise IngestionError('BACKUP_INVALID')
            for kind in COLLECTIONS:
                if manifest['snapshots'][kind]['file']!='snapshots/'+kind+'.snapshot' or manifest['snapshots'][kind]['file'] not in manifest['files']:raise IngestionError('BACKUP_INVALID')
            return manifest,data
        except IngestionError:raise
        except Exception:raise IngestionError('BACKUP_INVALID') from None

    @staticmethod
    def _models(data):
        verified=set()
        for row in data['s2_index_runs']:
            recorded=row['manifest']['models'];key=canonical(recorded)
            if key in verified:continue
            config=dict(recorded['config']);config['runtime_versions']=tuple(config['runtime_versions'].items())
            current=config_from_record(config).manifest()
            if current!=recorded:raise IngestionError('MODEL_UNAVAILABLE')
            verified.add(key)

    def _empty(self):
        with self.ingestion.database.connection() as c:
            for table in TABLES:
                if c.execute(sql.SQL('SELECT EXISTS(SELECT 1 FROM {}) AS present').format(sql.Identifier(table))).fetchone()['present']:raise IngestionError('TARGET_NOT_EMPTY')
        for kind,(name,_) in COLLECTIONS.items():
            if self.index.vectors.client.count(name,exact=True).count:raise IngestionError('TARGET_NOT_EMPTY')

    def _import(self,data):
        with self.ingestion.database.connection() as c:
            for table in TABLES:
                if table=='s2_active_indexes':continue
                for original in data[table]:
                    row=dict(original)
                    if table=='s2_index_runs':row['status']='FAILED'
                    if table=='s3_document_policy':row['blocked']=True;row['revision']+=1
                    columns=list(row)
                    values=[Jsonb(row[k]) if k in JSON_COLUMNS else row[k] for k in columns]
                    c.execute(sql.SQL('INSERT INTO {} ({}) VALUES ({})').format(sql.Identifier(table),sql.SQL(',').join(map(sql.Identifier,columns)),sql.SQL(',').join(sql.Placeholder() for _ in columns)),values)
            for doc in {d['document_id'] for d in data['s1_documents']}:
                c.execute('INSERT INTO s3_document_policy VALUES (%s,true,1) ON CONFLICT DO NOTHING',(doc,))

    def _authority(self,subject,data,source,snapshot):
        principal=self.ingestion.principal(subject,write=True)
        live=rows(source.ingestion.database);source._operator(subject,live);source._unblocked()
        docs={(d['document_id'],d['version']):d for d in live['s1_documents']}
        policies={p['document_id']:p for p in live['s3_document_policy']};blocked=set();groups={}
        for d in data['s1_documents']:
            key=(d['document_id'],d['version']);current=docs.get(key)
            if current is None or policies.get(d['document_id'],{}).get('blocked',False):blocked.add(d['document_id']);continue
            if current['source_sha256']!=d['source_sha256']:raise IngestionError('CONSISTENCY_FAILED')
            acl=current['authorized_groups']
            if not acl or not set(acl)<=principal.groups or not set(acl)<=self.ingestion.known_groups:raise IngestionError('ACCESS_DENIED')
            groups[key]=acl
        with self.ingestion.database.connection() as c:
            for (doc,version),acl in groups.items():
                c.execute('UPDATE s1_documents SET authorized_groups=%s WHERE document_id=%s AND version=%s',(acl,doc,version))
                c.execute("UPDATE s1_elements SET metadata=jsonb_set(metadata,'{authorized_groups}',%s) WHERE generation_id IN (SELECT generation_id FROM s1_generations WHERE document_id=%s AND version=%s)",(Jsonb(acl),doc,version))
        for run in data['s2_index_runs']:
            doc=run['document_id'];key=(doc,run['version'])
            if doc in blocked:continue
            manifest=dict(run['manifest'],authorized_groups=groups[key])
            if snapshot:
                for kind,(name,_) in COLLECTIONS.items():
                    filt=models.Filter(must=[models.FieldCondition(key='index_id',match=models.MatchValue(value=run['index_id']))])
                    self.index.vectors.client.set_payload(name,{'authorized_groups':groups[key]},points=filt,wait=True)
                if run['status'] in ('ACTIVE','RETIRED'):
                    report={'elements':self.ingestion.database.elements(run['extraction_generation'])}
                    for kind,(name,_) in COLLECTIONS.items():
                        self.index._records(subject,kind,run['index_id'],manifest,report)
                        filt=models.Filter(must=[models.FieldCondition(key='index_id',match=models.MatchValue(value=run['index_id']))])
                        if self.index.vectors.client.count(name,count_filter=filt,exact=True).count!=manifest['counts'][kind]:raise IngestionError('CONSISTENCY_FAILED')
            status='RETIRED' if snapshot and run['status'] in ('ACTIVE','RETIRED') else 'FAILED'
            with self.ingestion.database.connection() as c:
                c.execute('UPDATE s2_index_runs SET manifest=%s,status=%s WHERE index_id=%s',(Jsonb(manifest),status,run['index_id']))
        with self.ingestion.database.connection() as c:
            for doc in {d['document_id'] for d in data['s1_documents']}:
                c.execute('UPDATE s3_document_policy SET blocked=%s,revision=revision+1 WHERE document_id=%s',(doc in blocked,doc))
        return blocked

    def restore(self,subject,directory,expected_manifest_sha256,source,*,rebuild=False):
        """No destructive replacement: target MUST be empty; failures stay blocked.

        Source is the live authority for current ACLs at this isolated cutover.
        Rebuild restores metadata/objects but intentionally recomputes active vectors.
        Retired generations in rebuild mode remain non-serving until rebuilt separately.
        """
        engaged=False
        try:
            self.ingestion.principal(subject,write=True);source.ingestion.principal(subject,write=True)
            if (self.ingestion.database._dsn==source.ingestion.database._dsn or self.index.vectors.url==source.index.vectors.url or self.ingestion.objects.endpoint==source.ingestion.objects.endpoint):raise IngestionError('TARGET_NOT_EMPTY')
            manifest,data=self.verify(directory,expected_manifest_sha256);directory=Path(directory)
            source._operator(subject,data);self._operator(subject,data);self._models(data)
            with source.ingestion.database.lock('maintenance'),self.ingestion.database.lock('maintenance'):
                source._unblocked();self._empty();self._guard(True);engaged=True
                self._import(data)
                for entry in {e['file']:e for e in manifest['objects'].values()}.values():
                    # Restore all keys referencing the content-addressed bytes below.
                    if digest((directory/entry['file']).read_bytes())!=entry['sha256']:raise IngestionError('BACKUP_INVALID')
                for key,entry in manifest['objects'].items():self.ingestion.objects.put(key,(directory/entry['file']).read_bytes())
                if not rebuild:
                    for kind,(name,_) in COLLECTIONS.items():
                        path=directory/manifest['snapshots'][kind]['file']
                        with path.open('rb') as f:
                            self.index.vectors.client.http.snapshots_api.recover_from_uploaded_snapshot(name,wait=True,priority=models.SnapshotPriority.SNAPSHOT,checksum=manifest['files'][manifest['snapshots'][kind]['file']],snapshot=f)
                        if self.index.vectors.client.count(name,exact=True).count!=manifest['counts'][kind]:raise IngestionError('CONSISTENCY_FAILED')
                    self.index.vectors.initialize()
                # Originals and every referenced asset verified BEFORE metadata becomes readable.
                for key,sha in references(data).items():self.ingestion.objects.get(key,sha)
                blocked=self._authority(subject,data,source,not rebuild)
                # Keep the durable guard ON throughout verification/encoding/activation.
                # Only these private maintenance connections can inspect prepared state.
                from maintidoc.ingestion.service import IngestionService
                from maintidoc.indexing.service import IndexService
                db=_AdministrativePostgres(self.ingestion.database._dsn)
                admin_ing=IngestionService(db,self.ingestion.objects,self.ingestion.principals,
                    self.ingestion.known_groups,self.ingestion.families,self.ingestion.config)
                admin=IndexService(admin_ing,self.index.vectors,self.index.config)
                activated=[]
                runs={r['index_id']:r for r in data['s2_index_runs']}
                for active in data['s2_active_indexes']:
                    if active['document_id'] in blocked:continue
                    run=runs[active['index_id']]
                    if rebuild:
                        config=dict(run['manifest']['models']['config']);config['runtime_versions']=tuple(config['runtime_versions'].items())
                        from maintidoc.indexing.service import IndexService
                        service=service_from_config(
                            admin_ing,self.index.vectors,
                            config_from_record(config))
                        result=service._build(subject,run['extraction_generation'])
                        if result['index_id']!=run['index_id'] or result['counts']!=run['manifest']['counts'] or result['vectors']!=run['manifest']['vectors']:raise IngestionError('CONSISTENCY_FAILED')
                    else:result=admin._rollback(subject,run['index_id'])
                    activated.append(result['index_id'])
                source._unblocked()
                self._guard(False)  # Single publication checkpoint, after ALL checks pass.
                self._unblocked()
            result={'status':'PASS','mode':'rebuild' if rebuild else 'snapshot','activated':activated,'blocked_documents':sorted(blocked),'manifest_sha256':expected_manifest_sha256}
            log.info('recovery_complete mode=%s active=%s blocked=%s',result['mode'],len(activated),len(blocked));return result
        except Exception as e:
            if engaged:
                try:self._guard(True)
                except Exception:pass
            code=e.code if isinstance(e,IngestionError) else 'RECOVERY_FAILED'
            log.warning('recovery_failed code=%s',code);raise IngestionError(code) from None
