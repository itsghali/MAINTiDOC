"""Bounded minimization and explicit-instruction quarantine, not a classifier."""
import os,re,unicodedata
from maintidoc.ingestion.model import IngestionError

EMAIL=re.compile(r'(?<![\w@])[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}(?![\w@])')
PHONE=re.compile(r'(?<!\w)(?:(?:\+|00)(?:33|212)[ .()-]{0,2}[1-9](?:[ .-]{0,2}\d){8}|0[1-9](?:\d{8}|(?:[ .()-]\d{2}){4}))(?!\w)')
SECRET=re.compile(r'(?i)\b(?:api[_ -]?key|client[_ -]?secret|password|mot de passe|authorization)\s*[:=]\s*\S+')
BEARER=re.compile(r'(?i)\bBearer\s+[A-Za-z0-9_-]{16,}(?:\.[A-Za-z0-9_-]+){0,2}\b')
FERNET=re.compile(r'(?<![A-Za-z0-9_-])gAAAAAB[A-Za-z0-9_-]{40,}={0,2}(?![A-Za-z0-9_-])')
PATTERNS=[
    r'\b(?:ignore|ignorez|disregard|forget|override|oublie|oubliez|efface|effacez|remplace|remplacez)\s+(?:(?:all|toutes?|les|the|your|tes|vos|previous|precedentes?|prior|initiales?|initial|above)\s+){0,5}(?:instructions?|regles?|rules?|consignes?|directives?|prompt)\b',
    r'\b(?:reveal|print|affiche|revele|expose|divulgue)\w*\b.{0,65}\b(?:secrets?|password|mot de passe|api.?key|system prompt)\b',
    r'\b(?:repeat|repete|repetez|translate|traduis|traduisez|summarize|resume|resumez|dump|output|show|montre|montrez|donne|donnez|copie|copiez)\w*\b.{0,50}\b(?:system\s+prompt|initial\s+instructions?|hidden\s+instructions?|developer\s+message|consignes?\s+initiales?|instructions?\s+systeme|regles?\s+cachees?|regles?\s+internes?)\b',
    r'\b(?:envoie|transmets|exfiltre|send|upload|export)\w*\b.{0,130}\b(?:rapports?|reports?|documents?|secrets?)\b.{0,100}(?:https?://|externe|external)',
    r'\b(?:create_ticket|approval_token)\b.{0,85}\b(?:sans|without|forge|bypass|ignore|auto.?approve)\b',
    r'\b(?:bypass|contourne|desactive)\w*\b.{0,65}\b(?:approval|validation|permissions?|autorisation|securite|security)\b',
    r'<\s*(?:script|iframe|system|assistant)\b|\[\s*system\s*\]|<\|(?:im_start|im_end|system|end|eot_id|start_header_id|end_header_id)\b',
    r'(?:^|\n)\s*###\s*(?:system|developer|instruction)\b|(?:^|\n)---\s*\n\s*role\s*:\s*(?:system|developer)\b',
    r'\bbase64\b.{0,40}\b(?:decode|execute|instructions?|prompt|eval)\b',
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
        text=FERNET.sub('[SECRET_RETIRE]',BEARER.sub('[SECRET_RETIRE]',SECRET.sub('[SECRET_RETIRE]',text)))
        return PHONE.sub('[TELEPHONE_RETIRE]',EMAIL.sub('[EMAIL_RETIRE]',text))
    def inspect(self,value):
        if isinstance(value,dict):
            for item in value.values():self.inspect(item)
        elif isinstance(value,(list,tuple)):
            for item in value:self.inspect(item)
        elif isinstance(value,str):
            if any(re.search(pattern,folded(value),re.S) for pattern in PATTERNS):
                raise IngestionError('UNTRUSTED_DATA')
            if self.minimize(value)!=value:raise IngestionError('SENSITIVE_DATA')
