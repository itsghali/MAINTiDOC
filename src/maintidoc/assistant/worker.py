"""Bounded offline CUDA query encoding/reranking, separate from the web process."""
import gc
import json
import os
from pathlib import Path
import sys
import time
import base64
from io import BytesIO

CACHE = {}
STAMP = None


def cached(kind, p):
    global STAMP
    if STAMP != p['model_stamp']:
        CACHE.clear(); gc.collect(); STAMP=p['model_stamp']
    if kind not in CACHE:
        if kind in {'bge','clip_text'}:
            from sentence_transformers import SentenceTransformer
            CACHE[kind]=SentenceTransformer(p['paths'][kind],device='cpu',local_files_only=True)
        elif kind=='reranker':
            from sentence_transformers import CrossEncoder
            CACHE[kind]=CrossEncoder(p['paths'][kind],device='cpu',local_files_only=True,max_length=1024)
        elif kind=='clip':
            from transformers import CLIPModel
            CACHE[kind]=CLIPModel.from_pretrained(p['paths'][kind],local_files_only=True).eval()
    return CACHE[kind].to('cuda')


def run(p):
    os.environ.update(HF_HOME='D:/models/huggingface', HF_HUB_CACHE='D:/models/huggingface/hub',
                      HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TORCH_HOME='D:/models/torch',
                      SENTENCE_TRANSFORMERS_HOME='D:/models/sentence-transformers')
    from importlib.metadata import version
    if any(version(name) != value for name, value in p['versions'].items()):
        raise ValueError('MODEL_UNAVAILABLE')
    if any(not Path(value).resolve().is_relative_to(Path('D:/models').resolve()) or not Path(value).is_dir()
           for value in p['paths'].values()):
        raise ValueError('MODEL_UNAVAILABLE')
    import torch
    from filelock import FileLock
    if not torch.cuda.is_available():
        raise ValueError('MODEL_UNAVAILABLE')
    torch.manual_seed(42)
    start = time.monotonic()
    with FileLock('D:/models/locks/maintidoc-gpu.lock', timeout=60):
        torch.cuda.reset_peak_memory_stats()
        if p['phase'] == 'query':
            from sentence_transformers import SentenceTransformer
            model = cached('bge',p)
            model.max_seq_length = 1024
            result = {'text': model.encode(p['question'], normalize_embeddings=True).tolist()}
            assert next(model.parameters()).device.type == 'cuda'
            model.to('cpu'); del model
            gc.collect(); torch.cuda.empty_cache()
            if p.get('visual_query'):
                model = cached('clip_text',p)
                result['visual_text'] = model.encode(p['visual_query'], normalize_embeddings=True).tolist()
                assert next(model.parameters()).device.type == 'cuda'
                model.to('cpu'); del model
                gc.collect(); torch.cuda.empty_cache()
            if p.get('photo') or p.get('photo_base64'):
                from transformers import CLIPModel, CLIPProcessor
                from PIL import Image
                model = cached('clip',p)
                processor = CLIPProcessor.from_pretrained(p['paths']['clip'], local_files_only=True)
                raw=p.get('photo_base64')
                if raw and (not isinstance(raw,str) or len(raw)>12_000_000):raise ValueError('INVALID_REQUEST')
                with Image.open(BytesIO(base64.b64decode(raw,validate=True)) if raw else p['photo']) as image:
                    inputs = {k:v.cuda() for k,v in processor(images=image.convert('RGB'), return_tensors='pt').items()}
                with torch.inference_mode():
                    features = model.get_image_features(**inputs)
                    if not isinstance(features, torch.Tensor): features = features.pooler_output
                    result['visual_photo'] = torch.nn.functional.normalize(features, dim=-1)[0].float().cpu().tolist()
                model.to('cpu'); del model, processor, inputs, features
        elif p['phase'] == 'rerank':
            from sentence_transformers import CrossEncoder
            model = cached('reranker',p)
            assert next(model.model.parameters()).device.type == 'cuda'
            result = {'scores': [float(x) for x in model.predict([(p['question'], text) for text in p['texts']], batch_size=4)]}
            model.to('cpu'); del model
        else:
            raise ValueError('INVALID_REQUEST')
        gc.collect(); torch.cuda.empty_cache(); torch.cuda.synchronize()
        assert all(t.device.type=='cpu' for kind,model in CACHE.items()
                   for weights in [model.model if kind=='reranker' else model]
                   for t in list(weights.parameters())+list(weights.buffers()))
        result['execution'] = dict(device=torch.cuda.get_device_name(0), cpu_fallback=False,
                                   seconds=time.monotonic()-start, peak_allocated_bytes=torch.cuda.max_memory_allocated())
        return result


def guarded(payload):
    try:
        return run(payload)
    except Exception as error:
        import traceback
        traceback.print_exc()
        try:
            import torch
            for model in CACHE.values():model.to('cpu')
            gc.collect();torch.cuda.empty_cache()
        except Exception:pass
        return {'error': str(error) if str(error) in {'MODEL_UNAVAILABLE','INVALID_REQUEST'} else 'ENCODING_FAILED'}


if __name__ == '__main__':
    from maintidoc.security.outbound import helper_offline
    helper_offline()
    if sys.argv[1]=='--serve':
        import contextlib
        protocol=sys.stdout
        for line in sys.stdin:
            with contextlib.redirect_stdout(sys.stderr):
                value=guarded(json.loads(line))
            protocol.write(json.dumps(value)+'\n');protocol.flush()
    else:
        value=guarded(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')))
        Path(sys.argv[2]).write_text(json.dumps(value),encoding='utf-8')
