import time
import uuid
import warnings
import httpx
from qdrant_client import QdrantClient, models
from maintidoc.ingestion.model import IngestionError, canonical
from .model import vector_hash

# The key crosses loopback only; `outbound` refuses any other plain-HTTP destination.
warnings.filterwarnings('ignore',message='Api key is used with an insecure connection')

COLLECTIONS={'text':('maintidoc_text_chunks',1024),'visual':('maintidoc_visual_assets',512)}
FILTER_FIELDS=('document_id','version','generation_id','index_id','authorized_groups','element_id','equipment_type','element_type')


def point_id(kind,index_id,element_id):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,canonical([COLLECTIONS[kind][0],index_id,element_id])))


def selector(index_id,doc,version,generation,groups,element_ids=None):
    if not groups:raise IngestionError('ACCESS_DENIED')
    must=[models.FieldCondition(key=k,match=models.MatchValue(value=v)) for k,v in
          [('index_id',index_id),('document_id',doc),('version',version),('generation_id',generation)]]
    must.append(models.FieldCondition(key='authorized_groups',match=models.MatchAny(any=list(groups))))
    if element_ids is not None:
        must.append(models.FieldCondition(key='element_id',match=models.MatchAny(any=list(element_ids))))
    return models.Filter(must=must)


class VectorStore:
    def __init__(self,url='http://127.0.0.1:6337',*,api_key=None):
        from maintidoc.security import outbound
        outbound.url(url)
        self.url=url
        self.headers={'api-key':api_key} if api_key else {}
        self.client=QdrantClient(url=url,api_key=api_key or None,timeout=15,check_compatibility=True,
            **({'trust_env':False,'follow_redirects':False} if outbound.enabled() else {}))

    def initialize(self):
        if self.client.info().version!='1.20.0':raise IngestionError('INCOMPATIBLE_STORAGE')
        for kind,(name,size) in COLLECTIONS.items():
            if not self.client.collection_exists(name):
                self.client.create_collection(name,vectors_config=models.VectorParams(size=size,distance=models.Distance.COSINE),
                                              shard_number=1,replication_factor=1)
            info=self.client.get_collection(name)
            config=info.config.params
            if config.vectors.size!=size or config.vectors.distance!=models.Distance.COSINE:
                raise IngestionError('INCOMPATIBLE_STORAGE')
            for field in FILTER_FIELDS:
                if field not in info.payload_schema:
                    self.client.create_payload_index(name,field,field_schema=models.PayloadSchemaType.KEYWORD,wait=True)
                elif info.payload_schema[field].data_type!=models.PayloadSchemaType.KEYWORD:
                    raise IngestionError('INCOMPATIBLE_STORAGE')
            if kind=='text':
                if 'text' not in info.payload_schema:
                    self.client.create_payload_index(name,'text',field_schema=models.TextIndexParams(
                        type='text',tokenizer=models.TokenizerType.WORD,lowercase=True,
                        scoring=models.TextScoringParams(type=models.TextScoringType.BM25)),wait=True)
                else:
                    schema=info.payload_schema['text']
                    if schema.data_type!=models.PayloadSchemaType.TEXT or not schema.params or not schema.params.scoring or schema.params.scoring.type!=models.TextScoringType.BM25:
                        raise IngestionError('INCOMPATIBLE_STORAGE')
            self.client.update_collection(name,strict_mode_config=models.StrictModeConfig(
                enabled=True,unindexed_filtering_retrieve=False,unindexed_filtering_update=False,search_allow_exact=True))

    def write(self,kind,index_id,elements,vectors):
        name,size=COLLECTIONS[kind]
        if len(elements)!=len(vectors):raise IngestionError('CONSISTENCY_FAILED')
        points=[]
        for e,v in zip(elements,vectors):
            payload=dict(e,index_id=index_id,vector_sha256=vector_hash(v,size))
            points.append(models.PointStruct(id=point_id(kind,index_id,e['element_id']),vector=v,payload=payload))
        for start in range(0,len(points),32):
            batch=points[start:start+32]
            existing={str(r.id):r for r in self.client.retrieve(name,ids=[p.id for p in batch],with_payload=True,with_vectors=True)}
            missing=[]
            for point in batch:
                old=existing.get(str(point.id))
                if old is None:
                    missing.append(point);continue
                actual=dict(old.payload);expected=dict(point.payload)
                a=actual.pop('bbox',None);b=expected.pop('bbox')
                geometry=(isinstance(a,list) and len(a)==4 and all(isinstance(x,(int,float)) and abs(x-y)<=1e-9 for x,y in zip(a,b)))
                if not geometry or actual!=expected or vector_hash(old.vector,size)!=point.payload['vector_sha256']:
                    raise IngestionError('CONSISTENCY_FAILED')
            if missing:self.client.upsert(name,points=missing,wait=True)

    def read(self,kind,filter_,with_vectors=True):
        name,_=COLLECTIONS[kind];offset=None;result=[]
        while True:
            for attempt in (0, 1):
                try:
                    points,offset=self.client.scroll(name,scroll_filter=filter_,limit=256,offset=offset,
                                                     with_payload=True,with_vectors=with_vectors)
                    break
                except Exception as error:
                    # A read is safe to repeat; qdrant-client wraps its timeouts (see set_payload).
                    if attempt or not _transport_failure(error):
                        raise
                    time.sleep(0.05)
            result.extend(points)
            if offset is None:return result

    def set_payload(self,kind,payload,filter_):
        """Idempotent filtered payload update for an access projection.

        qdrant-client reports an HTTP timeout as ResponseHandlingException
        wrapping httpx.ReadTimeout, while Qdrant may still apply the write: a
        filtered wait=True update was observed to complete in 18.2 s against
        the 15 s client timeout. The same payload is sent once more; any other
        error, or a second failure, propagates as a genuine store failure.
        Callers re-verify the stored payloads before relying on them.
        """
        name,_=COLLECTIONS[kind]
        for attempt in (0, 1):
            try:
                return self.client.set_payload(name,payload,points=filter_,wait=True)
            except Exception as error:
                if attempt or not _transport_failure(error):
                    raise
                time.sleep(0.05)


def _transport_failure(error):
    from qdrant_client.http.exceptions import ResponseHandlingException
    if isinstance(error,ResponseHandlingException):
        error=getattr(error,'source',None)
    return isinstance(error,(httpx.TransportError,OSError))
