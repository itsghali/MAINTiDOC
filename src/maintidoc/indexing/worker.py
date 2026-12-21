"""Offline CUDA embedding worker, serialized with ingestion OCR."""
import gc
import json
import os
from pathlib import Path
import sys
import time
from maintidoc.config import get_runtime_settings
from maintidoc.ingestion.model import IngestionError
from filelock import Timeout


def configure_indexing_environment(config):
    """Validate local model paths and configure offline caches."""
    try:
        settings = get_runtime_settings()

        for name in ("bge_path", "clip_path"):
            settings.validate_model_path(config[name])

        environment = settings.offline_environment()

    except (ValueError, TypeError, OSError, RuntimeError, KeyError):
        raise IngestionError("MODEL_UNAVAILABLE") from None

    os.environ.update(environment)


def run(payload):
    configure_indexing_environment(payload['config'])
    from importlib.metadata import version
    actual_versions={name:version(name) for name in payload['config']['runtime_versions']}
    if actual_versions!=payload['config']['runtime_versions']:raise IngestionError('MODEL_UNAVAILABLE')
    import torch
    if not torch.cuda.is_available():raise IngestionError('MODEL_UNAVAILABLE')
    from filelock import FileLock
    from sentence_transformers import SentenceTransformer
    from transformers import CLIPModel,CLIPProcessor
    from PIL import Image
    from maintidoc.config import get_runtime_settings
    config=payload['config'];lock=get_runtime_settings().gpu_lock;lock.parent.mkdir(parents=True,exist_ok=True)
    with FileLock(str(lock),timeout=30):
        for attempt in range(2):
            bge=clip=processor=None
            try:
                started=time.monotonic();torch.cuda.reset_peak_memory_stats()
                bge=SentenceTransformer(config['bge_path'],device='cuda',local_files_only=True,
                                        model_kwargs={'use_safetensors':True})
                bge.max_seq_length=config['max_text_tokens']
                if config.get('representation_policy') == 'structure-context-v1':
                    for text_input in payload['texts']:
                        ids = bge.tokenizer(text_input, truncation=False, verbose=False)['input_ids']
                        if len(ids) > bge.max_seq_length:
                            raise IngestionError('RESOURCE_LIMIT')
                clip=CLIPModel.from_pretrained(config['clip_path'],local_files_only=True).cuda().eval()
                processor=CLIPProcessor.from_pretrained(config['clip_path'],local_files_only=True)
                text=bge.encode(payload['texts'],batch_size=config['text_batch'],normalize_embeddings=True,show_progress_bar=False).tolist()
                visual=[]
                for start in range(0,len(payload['images']),config['image_batch']):
                    images=[]
                    for path in payload['images'][start:start+config['image_batch']]:
                        with Image.open(path) as image:images.append(image.convert('RGB'))
                    inputs={k:v.cuda() for k,v in processor(images=images,return_tensors='pt').items()}
                    with torch.inference_mode():
                        features=clip.get_image_features(**inputs)
                        if not isinstance(features,torch.Tensor):features=features.pooler_output
                        visual.extend(torch.nn.functional.normalize(features,dim=-1).float().cpu().tolist())
                    del inputs,features
                    for image in images:image.close()
                return dict(text=text,visual=visual,execution={'device':torch.cuda.get_device_name(0),
                    'torch':torch.__version__,'seconds':time.monotonic()-started,
                    'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'cpu_fallback':False,'runtime_versions':actual_versions})
            except torch.cuda.OutOfMemoryError:
                if attempt:raise IngestionError('MODEL_UNAVAILABLE') from None
            finally:
                del bge,clip,processor
                gc.collect();torch.cuda.empty_cache()
    raise IngestionError('MODEL_UNAVAILABLE')


def main():
    payload=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    try:result=run(payload)
    except IngestionError as e:result={'error':e.code}
    except Timeout:result={'error':'RESOURCE_LIMIT','error_type':'GpuLockTimeout'}
    except Exception as error:result={'error':'ENCODING_FAILED','error_type':type(error).__name__}
    Path(sys.argv[2]).write_text(json.dumps(result),encoding='utf-8')


if __name__=='__main__':main()
