from dataclasses import asdict, dataclass, field
from pathlib import Path
import hashlib
import math
import struct
from maintidoc.config import get_runtime_settings
from maintidoc.ingestion.model import IngestionError, canonical, digest


@dataclass(frozen=True)
class IndexConfig:
    bge_path: str = field(
        default_factory=lambda: get_runtime_settings()
        .model_path("embeddings", "bge-m3").as_posix()
    )
    clip_path: str = field(
        default_factory=lambda: get_runtime_settings()
        .model_path(
            "visual_encoders", "clip-vit-base-patch32"
        ).as_posix()
    )
    text_batch: int = 8
    image_batch: int = 4
    max_text_tokens: int = 1024
    timeout_seconds: int = 600
    schema_revision: str = 's2-v1'
    runtime_versions: tuple[tuple[str,str],...] = (('torch','2.14.1+cu132'),('torchvision','0.29.2+cu132'),('transformers','5.22.0'),('sentence-transformers','6.2.0'),('pillow','12.3.0'))

    def manifest(self):
        for value in [self.text_batch,self.image_batch,self.max_text_tokens,self.timeout_seconds]:
            if type(value) is not int or value<=0:raise IngestionError('INVALID_CONFIG')
        if self.text_batch>8 or self.image_batch>8 or self.max_text_tokens>1024:
            raise IngestionError('INVALID_CONFIG')
        models={}
        for name,path,required in [
            ('bge',self.bge_path,['model.safetensors','config.json','tokenizer.json','modules.json','config_sentence_transformers.json','sentence_bert_config.json','1_Pooling/config.json','tokenizer_config.json','special_tokens_map.json','sentencepiece.bpe.model']),
            ('clip',self.clip_path,['pytorch_model.bin','config.json','preprocessor_config.json','tokenizer_config.json','special_tokens_map.json','vocab.json','merges.txt'])]:
            try:
                root = get_runtime_settings().validate_model_path(path)
            except (ValueError, TypeError, OSError, RuntimeError):
                raise IngestionError('MODEL_UNAVAILABLE') from None
            hashes={}
            for filename in required:
                file=root/filename
                if not file.is_file():raise IngestionError('MODEL_UNAVAILABLE')
                h=hashlib.sha256()
                with file.open('rb') as f:
                    for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
                hashes[filename]=h.hexdigest()
            models[name]={'path':str(root),'files':hashes}
        configuration=asdict(self)
        configuration['runtime_versions']=dict(self.runtime_versions)
        return dict(config=configuration,models=models,
                    implementation_sha256=digest(b''.join(f.read_bytes() for f in sorted(Path(__file__).parent.glob('*.py')))))


def vector_hash(vector,dimensions):
    if len(vector)!=dimensions or not all(isinstance(x,(int,float)) and math.isfinite(x) for x in vector):
        raise IngestionError('CONSISTENCY_FAILED')
    norm=sum(x*x for x in vector)**0.5
    if not 0.99<=norm<=1.01:raise IngestionError('CONSISTENCY_FAILED')
    return digest(struct.pack('<'+'f'*dimensions,*vector))


def modality(element):
    if element.get('chunk_kind') in {'structured_table', 'unverified_table'}:
        return None
    if element['element_type'] in ('paragraph','table','ocr_text') and element['text'].strip():return 'text'
    if element['element_type'] in ('page','figure','schematic'):return 'visual'
    return None
