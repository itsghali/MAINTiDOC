"""Dedicated Honeywell AI integration harness; no application imports or services.

Run with the existing GPU benchmark Python environment. All neural inference must
use CUDA. Existing benchmark inputs are read-only; each run needs a new directory.
Qdrant must be an isolated validation server (default localhost:6335).
"""
import argparse
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
import base64
import gc
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[2]
os.environ.update(HF_HOME=str(MODEL_ROOT / "huggingface"), HF_HUB_CACHE=str(MODEL_ROOT / "huggingface/hub"),
                  TORCH_HOME=str(MODEL_ROOT / "ocr/doctr"), HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                  DOCTR_CACHE_DIR=str(MODEL_ROOT / "ocr/doctr"),
                  SENTENCE_TRANSFORMERS_HOME=str(MODEL_ROOT / "sentence-transformers"))
MODEL = 'qwen3.5:4b-q8_0'
PATHS = {
    'bge': str(MODEL_ROOT / "embeddings/bge-m3"),
    'clip_text': str(MODEL_ROOT / "huggingface/hub/models--sentence-transformers--clip-ViT-B-32-multilingual-v1/snapshots/58edf8cada9e398793dca955574a48cbb7f18be2"),
    'clip_vision': str(MODEL_ROOT / "visual_encoders/clip-vit-base-patch32"),
    'reranker': str(MODEL_ROOT / "huggingface/hub/models--BAAI--bge-reranker-v2-m3/snapshots/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"),
}


def api(base, path, body=None, method=None):
    req = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json'}, method=method)
    with urllib.request.urlopen(req, timeout=180) as response:
        return json.load(response)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


class Sampler:
    def __init__(self):
        self.samples=[]
        self.proc=subprocess.Popen(['nvidia-smi','--query-gpu=memory.used','--format=csv,noheader,nounits','-lms','100'],stdout=subprocess.PIPE,text=True)
        self.thread=threading.Thread(target=self.read,daemon=True)
        self.thread.start()

    def read(self):
        for line in self.proc.stdout:
            try:self.samples.append([time.time(),float(line.strip())])
            except ValueError:pass

    def stop(self):
        self.proc.terminate();self.thread.join(timeout=5)
        return max((s[1] for s in self.samples),default=None)


def native_preparation(out):
    import pymupdf
    pdf = ROOT / 'data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf'
    digest = sha(pdf)
    assert digest == 'eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391'
    doc = pymupdf.open(pdf)
    assert len(doc) == 76
    # Full source, no ground-truth answer/source injection into retrieval.
    units = []
    for page_no, page in enumerate(doc, 1):
        text = page.get_text()
        for start in range(0, len(text), 1000):
            units.append(dict(document_id='honeywell-132074-rev-a', document_title=pdf.name,
                              document_version=digest, page_number=page_no,
                              element_id=f'p{page_no}-chars-{start}-{min(start+1400,len(text))}',
                              element_type='text', text_content=text[start:start+1400],
                              image_asset_uri=None, bounding_box=None,
                              allowed_groups=['honeywell-validation'], source_type='native_pdf'))
    write(out / 'native_extraction.json', dict(pages=len(doc), sha256=digest, units=len(units), ocr_invoked=False))
    return units


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', required=True)
    p.add_argument('--qdrant', default='http://127.0.0.1:6335')
    p.add_argument('--ollama', default='http://127.0.0.1:11435')
    p.add_argument('--cached-python-packages', type=Path,
                   help='Optional existing uv archive-v0; must match Python ABI; never downloads')
    p.add_argument('--python-package-fallback', type=Path, help='Existing code-package cache only; never model weights')
    p.add_argument('--python-package-overlay', type=Path, help='Compatible code dependencies only; no model weights')
    a = p.parse_args()
    out = Path(a.output).resolve()
    out.mkdir(parents=True, exist_ok=False)
    meta = dict(status='IN PROGRESS', application_started=False, application_code_modified=False,
                concurrency=1, cpu_fallback=False, python=sys.version, executable=sys.executable,
                harness_sha256=sha(__file__), model_paths=PATHS, cases_completed=0)
    write(out / 'manifest.json', meta)
    try:
        meta['qdrant'] = api(a.qdrant, '/')
        meta['ollama'] = api(a.ollama, '/api/version')
        assert meta['qdrant']['version'] == '1.20.0'
        assert meta['ollama']['version'] == '0.40.2'
        if a.cached_python_packages:
            # Python code-dependency caches (not model weights) still live in the old D: cache tree.
            assert a.cached_python_packages.resolve().is_relative_to(Path('D:/models').resolve())
            # Explicit Python ABI validation; skip CPU torch and editable applications.
            for folder in a.cached_python_packages.iterdir():
                infos = list(folder.glob('*.dist-info'))
                if not infos or any(x.name.startswith('maintidoc-') or '+cpu' in x.name for x in infos):
                    continue
                wheel = infos[0] / 'WHEEL'
                if wheel.exists():
                    tags = [s[5:] for s in wheel.read_text().splitlines() if s.startswith('Tag: ')]
                    if tags and not any('none-any' in s or f'cp{sys.version_info.major}{sys.version_info.minor}' in s or 'abi3' in s for s in tags):
                        continue
                sys.path.insert(0, str(folder))
        if a.python_package_fallback:
            for folder in a.python_package_fallback.iterdir():
                infos=list(folder.glob('*.dist-info'))
                if not infos or any(x.name.startswith(('torch-', 'maintidoc-')) for x in infos):
                    continue
                if any(x.name.startswith('torchvision-') and x.name != 'torchvision-0.29.2+cu132.dist-info' for x in infos):
                    continue
                wheel=infos[0]/'WHEEL'
                if wheel.exists():
                    tags=[s[5:] for s in wheel.read_text().splitlines() if s.startswith('Tag: ')]
                    if tags and not any('none-' in s or f'cp{sys.version_info.major}{sys.version_info.minor}' in s or 'abi3' in s for s in tags):
                        continue
                sys.path.append(str(folder))
        if a.python_package_overlay:
            sys.path.insert(0,str(a.python_package_overlay))
        units = native_preparation(out)
        print('Import CUDA runtime', flush=True)
        import torch
        from sentence_transformers import SentenceTransformer, CrossEncoder
        from transformers import CLIPModel, CLIPProcessor
        from PIL import Image
        assert torch.cuda.is_available(), 'CUDA unavailable; CPU fallback prohibited'
        meta['torch'] = torch.__version__
        meta['gpu'] = torch.cuda.get_device_name(0)
        write(out / 'manifest.json', meta)

        def clean():
            gc.collect()
            torch.cuda.empty_cache()
            torch.cuda.synchronize()

        def unload():
            api(a.ollama, '/api/generate', {'model': MODEL, 'keep_alive': 0})
            assert not api(a.ollama, '/api/ps')['models'], 'Ollama failed to unload'

        def vram():
            return float(subprocess.check_output(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'], text=True).strip())

        unload()
        # One existing degraded Honeywell asset: synthetic degradation, not field scan.
        from doctr.models import ocr_predictor
        from doctr.io import DocumentFile
        import doctr
        assert doctr.__version__.lstrip('v') == '1.1.0', doctr.__version__
        asset = ROOT / 'data/benchmarks/ocr/degraded/hon_page_18_dpi150.png'
        start = time.perf_counter()
        ocr = ocr_predictor(det_arch='db_resnet50', reco_arch='crnn_vgg16_bn', pretrained=False, pretrained_backbone=False).cuda()
        for net, name in [(ocr.det_predictor.model, 'db_resnet50-79bd7d70.pt'),
                          (ocr.reco_predictor.model, 'crnn_vgg16_bn-0417f351.pt')]:
            weight = (MODEL_ROOT / "ocr/doctr") / name
            assert sha(weight).startswith(name.rsplit('-',1)[1].split('.')[0])
            net.load_state_dict(torch.load(weight, map_location='cuda', weights_only=True))
        del net
        result = ocr(DocumentFile.from_images(str(asset)))
        text = result.render()
        assert text.strip()
        write(out / 'ocr_integration.json', dict(source=str(asset.relative_to(ROOT)), source_sha256=sha(asset),
              qualification='existing synthetic degraded Honeywell benchmark asset, not field scan',
              seconds=time.perf_counter()-start, evidence_item=dict(units[0], page_number=18,
              element_id='ocr-hon-page18', text_content=text, source_type='ocr', image_asset_uri=str(asset))))
        del ocr, result
        clean()

        prefix = 'e2e_' + uuid.uuid4().hex[:8]
        tc, vc = prefix + '_text', prefix + '_visual'
        for name, dim in [(tc, 1024), (vc, 512)]:
            api(a.qdrant, '/collections/' + name, {'vectors': {'size': dim, 'distance': 'Cosine'}}, 'PUT')
        api(a.qdrant, f'/collections/{tc}/index?wait=true', {'field_name':'text_content',
            'field_schema':{'type':'text','tokenizer':'word','lowercase':True,'scoring':{'type':'bm25'}}}, 'PUT')
        for name in [tc, vc]:
            api(a.qdrant, f'/collections/{name}/index?wait=true', {'field_name':'allowed_groups','field_schema':'keyword'}, 'PUT')
        print('Index selected text and visual encoders', flush=True)
        bge = SentenceTransformer(PATHS['bge'], device='cuda', local_files_only=True)
        ct = SentenceTransformer(PATHS['clip_text'], device='cuda', local_files_only=True)
        cv = CLIPModel.from_pretrained(PATHS['clip_vision'], local_files_only=True).cuda().eval()
        cp = CLIPProcessor.from_pretrained(PATHS['clip_vision'], local_files_only=True)
        vectors = bge.encode([x['text_content'] for x in units], batch_size=8, normalize_embeddings=True)
        api(a.qdrant, f'/collections/{tc}/points?wait=true', {'points':[{'id':i,'vector':v.tolist(),'payload':u} for i,(u,v) in enumerate(zip(units,vectors))]}, 'PUT')
        images = json.loads((ROOT/'data/benchmarks/vlm_honeywell/image_manifest.json').read_text(encoding='utf-8'))
        visuals = []
        for key, im in images.items():
            if key.startswith('unreadable'):
                continue
            path = ROOT / im['path']
            assert sha(path) == im['sha256']
            with torch.inference_mode():
                v = cv.get_image_features(**{k:t.cuda() for k,t in cp(images=Image.open(path).convert('RGB'),return_tensors='pt').items()})
                if not isinstance(v, torch.Tensor):
                    v = v.pooler_output
                v = torch.nn.functional.normalize(v,dim=-1)[0].cpu().numpy()
            u = dict(units[0], page_number=im['page'], element_id=key, element_type='figure', text_content='',
                     source_type='visual_asset', image_asset_uri=im['path'])
            visuals.append(u)
            api(a.qdrant, f'/collections/{vc}/points?wait=true', {'points':[{'id':len(visuals)-1,'vector':v.tolist(),'payload':u}]}, 'PUT')
        del bge, ct, cv, cp, vectors
        clean()
        cases = [json.loads(l) for l in (ROOT/'data/benchmarks/vlm_honeywell/cases.jsonl').read_text(encoding='utf-8').splitlines()]
        ids = ['E01','E02','E03','E04','E06','E07','E08','F04','F08','M01','M02','U04','U05','U08']
        cases = [c for c in cases if c['id'] in ids]
        # Deictic benchmark questions remain unchanged; their original images/sources
        # are NEVER injected as retrieval results. Applicability must be reviewed.
        cases += [dict(cases[0], id='ACL_MISSING', groups=[]), dict(cases[0], id='ACL_DENIED', groups=['unauthorized']),
                  dict(cases[0], id='EMPTY', empty=True), dict(cases[0], id='VISUAL_MISSING', visual=True, invalid_visual=True)]
        write(out/'cases.json', cases)
        baseline = vram()
        for c in cases:
            start = time.perf_counter()
            sampler=Sampler()
            row = dict(case_id=c['id'], query=c['question'], retrieval_mode='dense+BM25/RRF/rerank;separate CLIP',
                       started_epoch=time.time(),
                       loading='cold VLM after retrieval/reranker unload', baseline_before_mib=vram())
            groups = c.get('groups',['honeywell-validation'])
            filt = {'must':[{'key':'allowed_groups','match':{'any':groups or ['__NO_AUTHORIZATION__']}}]}
            bge = SentenceTransformer(PATHS['bge'],device='cuda',local_files_only=True)
            ct = SentenceTransformer(PATHS['clip_text'],device='cuda',local_files_only=True)
            t = time.perf_counter(); q = bge.encode(c['question'],normalize_embeddings=True).tolist()
            dense = api(a.qdrant,f'/collections/{tc}/points/query',{'query':q,'filter':filt,'limit':20})['result']['points']
            row['dense_seconds'] = time.perf_counter()-t
            lexical = {'text':{'query':c['question']}}
            t = time.perf_counter()
            bm = api(a.qdrant,f'/collections/{tc}/points/query',{'query':lexical,'using':'text_content','filter':filt,'limit':20})['result']['points']
            row['bm25_seconds'] = time.perf_counter()-t
            t = time.perf_counter()
            fused = api(a.qdrant,f'/collections/{tc}/points/query',{'prefetch':[
                {'query':q,'filter':filt,'limit':20},{'query':lexical,'using':'text_content','filter':filt,'limit':20}],
                'query':{'rrf':{'k':60}},'filter':filt,'limit':20,'with_payload':True})['result']['points']
            row['rrf_query_seconds_including_prefetch'] = time.perf_counter()-t
            row['rrf_seconds'] = None  # server does not expose fusion-only timing
            vr = []
            t = time.perf_counter()
            if c['id'].startswith('M') or c.get('visual'):
                vq = ct.encode(c['question'],normalize_embeddings=True).tolist()
                vr = api(a.qdrant,f'/collections/{vc}/points/query',{'query':vq,'filter':filt,'limit':1,'with_payload':True})['result']['points']
            row['visual_seconds'] = time.perf_counter()-t if vr else None
            row['retrieval_peak_sample_mib'] = vram()
            del bge, ct
            clean()
            t = time.perf_counter()
            if fused:
                rr = CrossEncoder(PATHS['reranker'],device='cuda',local_files_only=True)
                scores = rr.predict([(c['question'],x['payload']['text_content']) for x in fused],batch_size=4)
                ranked = sorted(zip(fused,scores),key=lambda x:-float(x[1]))[:4]
                del rr
            else:
                ranked = []
            row['reranker_seconds_including_load'] = time.perf_counter()-t
            clean()
            items = [dict(x['payload'],evidence_id=f'S{i+1}',retrieval_score=x['score'],reranker_score=float(s)) for i,(x,s) in enumerate(ranked)]
            visual_failure = False
            for x in vr:
                item = dict(x['payload'], evidence_id=f'S{len(items)+1}',retrieval_score=x['score'],reranker_score=0.0)
                path = ROOT / item['image_asset_uri']
                if c.get('invalid_visual'):
                    path = out/'deliberately-unavailable.png'
                if not path.is_file():
                    visual_failure = True
                    continue
                items.append(item)
            if c.get('empty'):
                items=[]
            package = dict(query_id=str(uuid.uuid4()),retrieval_version='integration-RRF60-depth20', index_version=prefix,
                           reranker_model_version='BAAI/bge-reranker-v2-m3-pretrained',applied_acl_groups=groups,evidence_items=items)
            frozen = json.dumps(package,sort_keys=True)
            write(out/f"{c['id']}_evidence.json", package)
            sources = [dict(id=i['evidence_id'],document_id=i['document_id'],version=i['document_version'],
                            page=i['page_number'],element_id=i['element_id'],text=i['text_content'],image_asset_uri=i['image_asset_uri']) for i in items]
            citation_schema = {'type':'array','maxItems':len(items),'items':{'type':'string','enum':[i['evidence_id'] for i in items]}} if items else {'type':'array','maxItems':0,'items':{'type':'string'}}
            schema = {'type':'object','properties':{'decision':{'type':'string','enum':['answer','clarify','abstain']},
                      'answer':{'type':'string','minLength':1,'maxLength':400},'observations':{'type':'array','items':{'type':'string'},'maxItems':3},
                      'citations':citation_schema},'required':['decision','answer','observations','citations'],'additionalProperties':False}
            sys.path.insert(0,str(ROOT/'scripts/benchmarks/vlm'))
            from run_vlm_benchmark import SYSTEM
            msg = {'role':'user','content':json.dumps(dict(question=c['question'],sources=sources),ensure_ascii=False)}
            attachments=[]
            for item in items:
                if item['image_asset_uri']:
                    image=Image.open(ROOT/item['image_asset_uri']).convert('RGB');image.thumbnail((1024,1024));buf=io.BytesIO();image.save(buf,format='PNG')
                    attachments.append(base64.b64encode(buf.getvalue()).decode())
            if attachments:
                msg['images']=attachments
            body = dict(model=MODEL,messages=[{'role':'system','content':SYSTEM.replace('S1/S2','fournis')},msg],
                        format=schema,stream=False,think=False,keep_alive='5m',options=dict(temperature=0,seed=42,num_ctx=8192,num_predict=384,num_gpu=99))
            t=time.perf_counter(); response=api(a.ollama,'/api/chat',body);row['vlm_seconds']=time.perf_counter()-t
            row['total_e2e_seconds']=time.perf_counter()-start
            row['cold_load_seconds']=response.get('load_duration',0)/1e9
            ps=api(a.ollama,'/api/ps');row['residency']=ps
            assert all(m['size_vram']>=m['size'] for m in ps['models']), 'Partial CPU offload prohibited'
            parsed=json.loads(response['message']['content'])
            row['structured_parse']=set(parsed)==set(schema['required']) and parsed['decision'] in ['answer','clarify','abstain']
            row['citation_valid']=all(s in {i['evidence_id'] for i in items} for s in parsed['citations'])
            row['evidence_unchanged']=json.dumps(package,sort_keys=True)==frozen
            row['visual_failure_detected']=visual_failure
            row['dense_ids']=[x['id'] for x in dense];row['bm25_ids']=[x['id'] for x in bm]
            row['fused_ids']=[x['id'] for x in fused]
            row['parsed']=parsed;row['response']=response
            row['grounding_result']='PENDING manual claim-by-claim review against saved EvidencePackage'
            # Warm generation replay uses the SAME read-only package; this is not a second E2E retrieval run.
            t=time.perf_counter(); warm=api(a.ollama,'/api/chat',body)
            row['warm_generation_seconds']=time.perf_counter()-t
            row['warm_generation_response']=warm
            unload();clean();row['baseline_after_mib']=vram();row['baseline_delta_mib']=row['baseline_after_mib']-baseline
            row['peak_gpu_vram_mib']=sampler.stop();row['gpu_samples']=sampler.samples
            row['final_status']='REVIEW REQUIRED'
            write(out/f"{c['id']}_result.json",row)
            meta['cases_completed']+=1;write(out/'manifest.json',meta)
            print(c['id'],parsed['decision'],round(row['total_e2e_seconds'],2),flush=True)
        meta['status']='EXECUTED; quality review and warm E2E assessment required'
    except Exception as e:
        meta['status']='NOT CLOSED'
        meta['blocker']=f'{type(e).__name__}: {e}'
        import traceback
        (out/'failure.txt').write_text(traceback.format_exc(),encoding='utf-8')
        print(meta['blocker'],flush=True)
        raise
    finally:
        write(out/'manifest.json',meta)


if __name__ == '__main__':
    main()
