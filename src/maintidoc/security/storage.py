"""Fernet functional state and checkpoint metadata; no plaintext fallback."""
import base64,hashlib,hmac,json,time
from cryptography.fernet import Fernet,InvalidToken
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.base import get_checkpoint_metadata
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from maintidoc.ingestion.model import IngestionError,canonical


class StorageCodec:
    def __init__(self,key,*,retention=3600,max_bytes=2_000_000,max_store_bytes=268_435_456,charger=None):
        self.key=key.encode() if isinstance(key,str) else key
        self.cipher=Fernet(self.key);self.retention=retention;self.max_bytes=max_bytes
        self.max_store_bytes=max_store_bytes;self.charger=charger
        self.base=JsonPlusSerializer(pickle_fallback=False,allowed_json_modules=(),allowed_msgpack_modules=())
    def subject(self,subject):return hmac.new(self.key,('session-owner:'+subject).encode(),hashlib.sha256).hexdigest()
    def seal(self,raw):
        if len(raw)>self.max_bytes:raise IngestionError('RESOURCE_LIMIT')
        return self.cipher.encrypt(raw)
    def open(self,raw):
        try:
            value=self.cipher.decrypt(raw)
            if len(value)>self.max_bytes:raise ValueError()
            return value
        except (InvalidToken,ValueError,TypeError):raise IngestionError('CONSISTENCY_FAILED') from None
    def encode(self,value):return 'fernet-v1:'+self.seal(canonical(value).encode()).decode()
    def decode(self,value):
        if not isinstance(value,str) or not value.startswith('fernet-v1:'):raise IngestionError('CONSISTENCY_FAILED')
        try:return json.loads(self.open(value[len('fernet-v1:'):].encode()))
        except (ValueError,TypeError):raise IngestionError('CONSISTENCY_FAILED') from None
    def dumps_typed(self,value):
        kind,data=self.base.dumps_typed(value)
        raw=canonical(dict(kind=kind,data=base64.b64encode(data).decode())).encode()
        return 'fernet-v1',self.seal(raw)
    def loads_typed(self,value):
        kind,data=value
        if kind!='fernet-v1':raise IngestionError('CONSISTENCY_FAILED')
        try:
            envelope=json.loads(self.open(data));raw=base64.b64decode(envelope['data'],validate=True)
            return self.base.loads_typed((envelope['kind'],raw))
        except (ValueError,TypeError,KeyError):raise IngestionError('CONSISTENCY_FAILED') from None
    def checkpoint(self,conn):return ProtectedSaver(conn,codec=self)


class ProtectedSaver(SqliteSaver):
    def __init__(self,conn,*,codec):self.codec=codec;super().__init__(conn,serde=codec)
    def put(self,config,checkpoint,metadata,new_versions):
        sealed=self.codec.encode(get_checkpoint_metadata(config,metadata))
        minimal={'configurable':{k:v for k,v in config['configurable'].items() if k in {'thread_id','checkpoint_ns','checkpoint_id'}}}
        return super().put(minimal,checkpoint,{'sealed_v1':sealed},new_versions)
    def unseal(self,value):
        if value is None:return None
        if 'sealed_v1' not in value.metadata:raise IngestionError('CONSISTENCY_FAILED')
        return value._replace(metadata=self.codec.decode(value.metadata['sealed_v1']))
    def get_tuple(self,config):return self.unseal(super().get_tuple(config))
    def list(self,config,*,filter=None,before=None,limit=None):
        if filter is not None:raise IngestionError('INVALID_REQUEST')
        for value in super().list(config,before=before,limit=limit):yield self.unseal(value)
