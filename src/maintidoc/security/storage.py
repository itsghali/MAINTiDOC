"""MultiFernet functional state, HMAC key separation, and checkpoint metadata; no plaintext fallback."""
import base64,hashlib,hmac,json,time
from cryptography.fernet import Fernet,InvalidToken,MultiFernet
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.base import get_checkpoint_metadata
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from maintidoc.ingestion.model import IngestionError,canonical


def parse_fernet_keys(raw):
    text=raw.decode() if isinstance(raw,(bytes,bytearray)) else str(raw)
    keys=[part.strip().encode() for part in text.split(',') if part.strip()]
    if not keys:raise ValueError('At least one Fernet key is required')
    for k in keys:Fernet(k)
    return tuple(dict.fromkeys(keys))


def make_cipher(raw):
    keys=parse_fernet_keys(raw)
    return MultiFernet([Fernet(k) for k in keys]),keys


def parse_hmac_keys(encryption_raw,hmac_raw=None):
    enc_keys=parse_fernet_keys(encryption_raw)
    explicit=()
    if hmac_raw:
        text=hmac_raw.decode() if isinstance(hmac_raw,(bytes,bytearray)) else str(hmac_raw)
        explicit=tuple(dict.fromkeys(part.strip().encode() for part in text.split(',') if part.strip()))
    # Active key is first explicit HMAC key (or first encryption key when legacy shared mode is used).
    # All previous explicit and encryption keys remain permanently in the verification list.
    ordered=tuple(dict.fromkeys((*explicit,*enc_keys)))
    return ordered[0],ordered


def hmac_digest(key,domain,subject):
    return hmac.new(key,(domain+subject).encode(),hashlib.sha256).hexdigest()


class StorageCodec:
    def __init__(self,key,*,hmac_keys=None,retention=3600,max_bytes=2_000_000,max_store_bytes=268_435_456,charger=None):
        self.cipher,self.encryption_keys=make_cipher(key)
        self.key=self.encryption_keys[0]
        self.hmac_key,self.verify_hmac_keys=parse_hmac_keys(key,hmac_keys)
        self.retention=retention;self.max_bytes=max_bytes
        self.max_store_bytes=max_store_bytes;self.charger=charger
        self.base=JsonPlusSerializer(pickle_fallback=False,allowed_json_modules=(),allowed_msgpack_modules=())
    def subject(self,subject):return hmac_digest(self.hmac_key,'session-owner:',subject)
    def subject_candidates(self,subject):return tuple(dict.fromkeys(hmac_digest(k,'session-owner:',subject) for k in self.verify_hmac_keys))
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
