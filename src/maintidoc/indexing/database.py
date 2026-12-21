from psycopg.types.json import Jsonb
from maintidoc.ingestion.model import IngestionError
from maintidoc.observability import observed

DDL="""
CREATE TABLE IF NOT EXISTS s2_index_runs (
 index_id text PRIMARY KEY,
 extraction_generation text NOT NULL REFERENCES s1_generations(generation_id),
 document_id text NOT NULL, version text NOT NULL,
 status text NOT NULL CHECK(status IN ('BUILDING','ACTIVE','RETIRED','FAILED')),
 manifest jsonb NOT NULL,
 FOREIGN KEY(document_id,version) REFERENCES s1_documents(document_id,version));
CREATE TABLE IF NOT EXISTS s2_active_indexes (
 document_id text PRIMARY KEY, index_id text NOT NULL UNIQUE REFERENCES s2_index_runs(index_id));
"""


class IndexDatabase:
    def __init__(self,database):self.database=database

    def initialize(self):
        with self.database.connection() as c:c.execute(DDL)

    def reserve(self,index_id,extraction,doc,version,manifest):
        with self.database.connection() as c:
            c.execute("INSERT INTO s2_index_runs VALUES (%s,%s,%s,%s,'BUILDING',%s) ON CONFLICT DO NOTHING",
                      (index_id,extraction,doc,version,Jsonb(manifest)))
            row=c.execute('SELECT * FROM s2_index_runs WHERE index_id=%s',(index_id,)).fetchone()
            if row['extraction_generation']!=extraction or row['document_id']!=doc or row['version']!=version:
                raise IngestionError('CONSISTENCY_FAILED')
            return row

    def activate(self,index_id,manifest,acl):
        with self.database.connection() as c:
            row=c.execute('SELECT * FROM s2_index_runs WHERE index_id=%s FOR UPDATE',(index_id,)).fetchone()
            doc=c.execute('SELECT authorized_groups FROM s1_documents WHERE document_id=%s AND version=%s FOR UPDATE',
                          (row['document_id'],row['version'])).fetchone()
            if c.execute("SELECT blocked AND COALESCE(current_setting('maintidoc.recovery',true),'off')!='on' AS blocked FROM s4_recovery_guard WHERE singleton=1").fetchone()['blocked']:raise IngestionError('ACCESS_DENIED')
            policy=c.execute('SELECT blocked FROM s3_document_policy WHERE document_id=%s',(row['document_id'],)).fetchone()
            if policy and policy['blocked']:raise IngestionError('ACCESS_DENIED')
            if set(doc['authorized_groups'])!=set(acl):raise IngestionError('ACCESS_DENIED')
            # Serialize activation per document, regardless of source version.
            c.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',(row['document_id'],))
            c.execute("UPDATE s2_index_runs SET status='RETIRED' WHERE index_id IN (SELECT index_id FROM s2_active_indexes WHERE document_id=%s) AND index_id!=%s",(row['document_id'],index_id))
            c.execute("UPDATE s2_index_runs SET status='ACTIVE',manifest=%s WHERE index_id=%s",(Jsonb(manifest),index_id))
            c.execute('INSERT INTO s3_document_policy(document_id,revision) VALUES (%s,1) ON CONFLICT(document_id) DO UPDATE SET revision=s3_document_policy.revision+1',(row['document_id'],))
            c.execute('INSERT INTO s2_active_indexes VALUES (%s,%s) ON CONFLICT(document_id) DO UPDATE SET index_id=EXCLUDED.index_id',(row['document_id'],index_id))

    def fail(self,index_id):
        with self.database.connection() as c:
            c.execute("UPDATE s2_index_runs SET status='FAILED' WHERE index_id=%s AND status!='ACTIVE'",(index_id,))

    @observed('storage.index_permission')
    def authorized(self,index_id,groups):
        # Reuse the READ COMMITTED read-only connection when the caller has
        # opened a verification scope. Each SQL statement still reads current
        # authority; no policy rows or manifests are cached.
        read = getattr(self.database, 'read_connection', self.database.connection)
        with read() as c:
            row=c.execute("""SELECT r.*,d.authorized_groups,d.source_sha256,COALESCE(p.revision,0) AS policy_revision FROM s2_index_runs r
                JOIN s2_active_indexes a ON a.index_id=r.index_id AND a.document_id=r.document_id
                LEFT JOIN s3_document_policy p ON p.document_id=r.document_id
                JOIN s1_documents d ON d.document_id=r.document_id AND d.version=r.version
                JOIN s1_generations g ON g.generation_id=r.extraction_generation AND g.document_id=r.document_id AND g.version=r.version
                WHERE r.index_id=%s AND r.status='ACTIVE'
                AND (COALESCE(current_setting('maintidoc.recovery',true),'off')='on' OR NOT EXISTS (SELECT 1 FROM s4_recovery_guard WHERE blocked)) AND g.status='EXTRACTED'
                AND NOT COALESCE(p.blocked,false) AND d.authorized_groups && %s::text[]""",(index_id,list(groups))).fetchone()
            if not row:raise IngestionError('ACCESS_DENIED')
            return row
