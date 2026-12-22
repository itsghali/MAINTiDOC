"""GPU-only retrieval component probes, optionally while a VLM stays resident.

No model changes, training, retrieval selection or CPU inference fallback.
"""
import os
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
os.environ.update(HF_HOME=str(MODEL_ROOT / "huggingface"),HF_HUB_CACHE=str(MODEL_ROOT / "huggingface/hub"),SENTENCE_TRANSFORMERS_HOME=str(MODEL_ROOT / "sentence-transformers"),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
from pathlib import Path
import argparse
import gc
import hashlib
import json
import subprocess
import time
import urllib.request
import base64
import io
import torch
from sentence_transformers import SentenceTransformer, CrossEncoder
from transformers import CLIPModel, CLIPProcessor
from PIL import Image
from run_vlm_benchmark import request as vlm_request

ROOT=Path(__file__).resolve().parents[3]
p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--vlm');p.add_argument('--base',default='http://127.0.0.1:11435');a=p.parse_args()
assert torch.cuda.is_available()
out=ROOT/'data/benchmarks/vlm/results'/a.out;out.mkdir(parents=True,exist_ok=False)
def api(path,body=None):
    r=urllib.request.Request(a.base+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(r,timeout=180))
def gpu():return subprocess.check_output(['nvidia-smi','--query-gpu=memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
paths={
 'bge':str(MODEL_ROOT / "embeddings/bge-m3"),
 'clip_text':str(MODEL_ROOT / "huggingface/hub/models--sentence-transformers--clip-ViT-B-32-multilingual-v1/snapshots/58edf8cada9e398793dca955574a48cbb7f18be2"),
 'clip_vision':str(MODEL_ROOT / "visual_encoders/clip-vit-base-patch32"),
 'reranker':str(MODEL_ROOT / "huggingface/hub/models--BAAI--bge-reranker-v2-m3/snapshots/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e")}
report={'versions':{'torch':torch.__version__},'paths':paths,'gpu':torch.cuda.get_device_name(),'policy':'GPU inference only; float32 historical defaults; one retrieval stage at a time','vlm':a.vlm,'baseline_gpu':gpu(),'probes':[]}
cases=[json.loads(line) for line in (ROOT/'data/benchmarks/vlm/cases.jsonl').read_text(encoding='utf-8').splitlines()]
vlm_case=next(c for c in cases if c['id']=='M01')
report['vlm_profile']='strict-schema / same M01 fixture / context 4096 / max output 384'
report['weight_hashes']={}
for role,path in paths.items():
    weights=Path(path)/('model.safetensors' if (Path(path)/'model.safetensors').exists() else 'pytorch_model.bin')
    with weights.open('rb') as f:report['weight_hashes'][role]=hashlib.file_digest(f,'sha256').hexdigest()
if a.vlm:
 report['vlm_warm']=vlm_request(a.base,a.vlm,vlm_case,-1,True)
 report['vlm_running_before']=api('/api/ps')
for role in ['bge','clip','reranker']:
 entry={'role':role,'gpu_before':gpu()};torch.cuda.reset_peak_memory_stats();start=time.perf_counter()
 try:
  with torch.inference_mode():
   if role=='bge':
    model=SentenceTransformer(paths['bge'],device='cuda',local_files_only=True)
    v=model.encode(['Que signifie P101 sur la pompe PA-100 ?'],convert_to_numpy=True,normalize_embeddings=True);entry['shape']=list(v.shape)
   elif role=='clip':
    model=SentenceTransformer(paths['clip_text'],device='cuda',local_files_only=True)
    vision=CLIPModel.from_pretrained(paths['clip_vision'],local_files_only=True).to('cuda');processor=CLIPProcessor.from_pretrained(paths['clip_vision'],local_files_only=True)
    v=model.encode(['voyant orange sur panneau'],convert_to_numpy=True);entry['text_shape']=list(v.shape)
    im=Image.open(ROOT/'data/benchmarks/visual_encoder/assets/pa100-fig-01.png').convert('RGB')
    inputs=processor(images=im,return_tensors='pt').to('cuda');z=vision.get_image_features(**inputs)
    if not isinstance(z,torch.Tensor):z=z.pooler_output
    entry['image_shape']=list(z.shape)
   else:
    model=CrossEncoder(paths['reranker'],device='cuda',local_files_only=True)
    scores=model.predict([['Que signifie P101 ?','P101 signifie pression insuffisante sur PA-100.']]);entry['score']=float(scores[0])
   torch.cuda.synchronize();entry['ok']=True;entry['dtype']=str(next(model.parameters()).dtype)
   entry['torch_peak_allocated_mib']=torch.cuda.max_memory_allocated()/2**20;entry['torch_peak_reserved_mib']=torch.cuda.max_memory_reserved()/2**20;entry['gpu_after_inference']=gpu()
   if a.vlm:
    entry['vlm_while_retrieval_resident']=vlm_request(a.base,a.vlm,vlm_case,0,True)
    entry['gpu_coexist_ok']=not entry['vlm_while_retrieval_resident'].get('error') and bool(entry['vlm_while_retrieval_resident'].get('parsed',{}).get('answer'))
    entry['vlm_running_after']=api('/api/ps');entry['gpu_with_both']=gpu()
 except Exception as e:entry['ok']=False;entry['error']=repr(e)
 finally:
  entry['seconds_including_load']=time.perf_counter()-start
  for name in ['model','vision','processor','inputs','z','v','scores']:
   globals().pop(name,None)
  gc.collect();torch.cuda.empty_cache();entry['gpu_after_release']=gpu();report['probes'].append(entry)
  (out/'coexistence.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8');print(role,entry.get('ok'),entry.get('error',''),flush=True)
if a.vlm:api('/api/generate',{'model':a.vlm,'keep_alive':0})
