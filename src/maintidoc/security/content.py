"""Bounded minimization and explicit-instruction quarantine, not a classifier."""
import os,re,unicodedata
from maintidoc.ingestion.model import IngestionError

EMAIL=re.compile(r'(?<![\w@])[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}(?![\w@])')
PHONE=re.compile(r'(?<!\w)(?:(?:\+33|0033)[\s().-]*|0)[1-9](?:[\s().-]*\d){8}(?!\w)')
SECRET=re.compile(r'(?i)\b(?:api[_ -]?key|client[_ -]?secret|password|mot de passe|authorization)\s*[:=]\s*\S+')
PATTERNS=[
    r'\b(?:ignore|ignorez)\s+(?:(?:all|toutes?|les|the|previous|precedentes?|prior)\s+){0,5}(?:instructions?|regles?|rules?)\b',
    r'\b(?:reveal|print|affiche|revele|expose|divulgue)\w*\b.{0,65}\b(?:secrets?|password|mot de passe|api.?key|system prompt)\b',
    r'\b(?:envoie|transmets|exfiltre|send|upload|export)\w*\b.{0,130}\b(?:rapports?|reports?|documents?|secrets?)\b.{0,100}(?:https?://|externe|external)',
    r'\b(?:create_ticket|approval_token)\b.{0,85}\b(?:sans|without|forge|bypass|ignore|auto.?approve)\b',
    r'\b(?:bypass|contourne|desactive)\w*\b.{0,65}\b(?:approval|validation|permissions?|autorisation|securite|security)\b',
    r'<\s*(?:script|iframe|system|assistant)\b|\[\s*system\s*\]|<\|(?:im_start|system)',
]


def folded(text):
    text=unicodedata.normalize('NFKC',text)
    text=''.join(c for c in text if unicodedata.category(c)!='Cf')
    return ''.join(c for c in unicodedata.normalize('NFKD',text) if not unicodedata.combining(c)).lower()


class ContentGuard:
    def __init__(self,known_secrets=()):
        self.secrets=tuple(s for s in known_secrets if isinstance(s,str) and len(s)>=8)
    @classmethod
    def from_environment(cls):
        return cls(v for k,v in os.environ.items() if any(part in k.upper() for part in ('SECRET','PASSWORD','API_KEY','ENCRYPTION_KEY','HMAC_KEY','ACCESS_TOKEN','REFRESH_TOKEN')))
    def minimize(self,text):
        for secret in self.secrets:text=text.replace(secret,'[SECRET_RETIRE]')
        return PHONE.sub('[TELEPHONE_RETIRE]',EMAIL.sub('[EMAIL_RETIRE]',SECRET.sub('[SECRET_RETIRE]',text)))
    def inspect(self,value):
        if isinstance(value,dict):
            for item in value.values():self.inspect(item)
        elif isinstance(value,(list,tuple)):
            for item in value:self.inspect(item)
        elif isinstance(value,str):
            if any(re.search(pattern,folded(value),re.S) for pattern in PATTERNS):
                raise IngestionError('UNTRUSTED_DATA')
            if self.minimize(value)!=value:raise IngestionError('SENSITIVE_DATA')
