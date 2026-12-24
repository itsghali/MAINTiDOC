"""Targeted correction only. Reuse run07 vectors; never rerun full suite/OCR/indexing.

No application imports. CPU stores weights between GPU phases; NEVER CPU inference.
"""
import argparse
import base64
import gc
import io
import json
import os
from pathlib import Path
import re
import sys
import time
import uuid

from validate_ai_pipeline import ROOT, PATHS, MODEL, MODEL_ROOT, api, sha, write, Sampler
from e2e_invariants import identifiers,query_identifiers,identifier_conditions,visual_type,requested_visual_type,excess_references,section_contexts,evidence_context,SYSTEM

OLD=ROOT/'data/benchmarks/e2e_ai_integration/run_20261102_07'
OUT=ROOT/'data/benchmarks/e2e_ai_integration/run_20261102_08'
QD='http://127.0.0.1:6335'
OLL='http://127.0.0.1:11435'


def bootstrap():
    # Existing ABI-compatible code caches under the configured model root (CHG-0403).
    for root,prepend in [(MODEL_ROOT/'cache/uv-maintidoc/archive-v0',True),
                         (Path(os.environ['LOCALAPPDATA'])/'uv/cache/archive-v0',False)]:
        for folder in root.iterdir():
            infos=list(folder.glob('*.dist-info'))
            if not infos or any(x.name.startswith('maintidoc-') or '+cpu' in x.name for x in infos):continue
            if not prepend and any(x.name.startswith('torch-') for x in infos):continue
            if any(x.name.startswith('torchvision-') and x.name!='torchvision-0.29.2+cu132.dist-info' for x in infos):continue
            wheel=infos[0]/'WHEEL'
            tags=[l[5:] for l in wheel.read_text().splitlines() if l.startswith('Tag: ')] if wheel.exists() else []
            if tags and not any('none-' in t or 'cp312' in t or 'abi3' in t for t in tags):continue
            if prepend:sys.path.insert(0,str(folder))
            else:sys.path.append(str(folder))
    sys.path.insert(0,str(MODEL_ROOT/'cache/e2e-python312'))


class Runner:
    def __init__(self):
        import torch
        from sentence_transformers import SentenceTransformer,CrossEncoder
        self.torch=torch
        assert torch.cuda.is_available()
        torch.manual_seed(42)
        self.old_prefix=json.loads((OLD/'E07_evidence.json').read_text())['index_version']
        self.tc=self.old_prefix+'_text';self.vc=self.old_prefix+'_visual'
        self.units=api(QD,f'/collections/{self.tc}/points/scroll',{'limit':1000,'with_payload':True,'with_vector':True})['result']['points']
        self.visuals=api(QD,f'/collections/{self.vc}/points/scroll',{'limit':1000,'with_payload':True,'with_vector':True})['result']['points']
        self.cases={c['id']:c for c in [json.loads(l) for l in (ROOT/'data/benchmarks/vlm_honeywell/cases.jsonl').read_text(encoding='utf8').splitlines()]}
        print('Initialize selected model weights in host RAM; GPU inference only',flush=True)
        self.bge=SentenceTransformer(PATHS['bge'],device='cpu',local_files_only=True)
        self.clip=SentenceTransformer(PATHS['clip_text'],device='cpu',local_files_only=True)
        self.rr=CrossEncoder(PATHS['reranker'],device='cpu',local_files_only=True)
        self.clean()

    def clean(self):
        gc.collect();self.torch.cuda.empty_cache();self.torch.cuda.synchronize()

    def release_vlm(self):
        api(OLL,'/api/generate',{'model':MODEL,'keep_alive':0})
        assert not api(OLL,'/api/ps')['models']

    def prepare(self):
        manifest=OUT/'prepared_index.json'
        self.tc='e2e_correction08_text';self.vc='e2e_correction08_visual'
        if manifest.exists():
            assert json.loads(manifest.read_text())['source']==self.old_prefix
            return
        pages=json.loads((ROOT/'data/benchmarks/vlm_honeywell/pages.json').read_text(encoding='utf8'))
        for name,dim,points in [(self.tc,1024,self.units),(self.vc,512,self.visuals)]:
            api(QD,'/collections/'+name,{'vectors':{'size':dim,'distance':'Cosine'}},'PUT')
            for x in points:
                u=x['payload'];u['technical_identifiers']=identifiers(u['text_content'])
                u['page_identifier_context']=identifiers(pages[str(u['page_number'])])
                if name==self.vc:u['visual_type']=visual_type(u['element_id'])
            api(QD,f'/collections/{name}/points?wait=true',{'points':points},'PUT')
            for field in ['allowed_groups','technical_identifiers','page_identifier_context','visual_type']:
                api(QD,f'/collections/{name}/index?wait=true',{'field_name':field,'field_schema':'keyword'},'PUT')
        api(QD,f'/collections/{self.tc}/index?wait=true',{'field_name':'text_content','field_schema':{'type':'text','tokenizer':'word','lowercase':True,'scoring':{'type':'bm25'}}},'PUT')
        write(manifest,dict(text=self.tc,visual=self.vc,source=self.old_prefix,vector_reuse=True,
              invariants_sha256=sha(Path(__file__).with_name('e2e_invariants.py')),
              metadata_authority='Derived exact source tokens/page context; visual types from existing frozen crop builder; no new classifier'))

    def retrieve(self,question,groups,correct=False,use_visual=True):
        filt={'must':[{'key':'allowed_groups','match':{'any':groups or ['__NO_AUTHORIZATION__']}}]}
        vfilt=json.loads(json.dumps(filt))
        if correct:
            filt['must']+=identifier_conditions(question)
            vfilt['must'] += [{'key':'page_identifier_context','match':{'value':t}} for t in query_identifiers(question)]
            types=requested_visual_type(question)
            if types:vfilt['must'].append({'key':'visual_type','match':{'any':types}})
        self.bge.to('cuda');self.clip.to('cuda')
        t=time.perf_counter();q=self.bge.encode(question,normalize_embeddings=True,device='cuda').tolist()
        dense=api(QD,f'/collections/{self.tc}/points/query',{'query':q,'filter':filt,'limit':20,'with_payload':True})['result']['points'];dt=time.perf_counter()-t
        lex={'text':{'query':question}}
        t=time.perf_counter();bm=api(QD,f'/collections/{self.tc}/points/query',{'query':lex,'using':'text_content','filter':filt,'limit':20 if correct else 266,'with_payload':True})['result']['points'];bt=time.perf_counter()-t
        t=time.perf_counter();fused=api(QD,f'/collections/{self.tc}/points/query',{'prefetch':[{'query':q,'filter':filt,'limit':20},{'query':lex,'using':'text_content','filter':filt,'limit':20}],
                 'query':{'rrf':{'k':60}},'filter':filt,'limit':20,'with_payload':True})['result']['points'];ft=time.perf_counter()-t
        t=time.perf_counter();visuals=[]
        if use_visual:
            vq=self.clip.encode(question,normalize_embeddings=True,device='cuda').tolist()
            visuals=api(QD,f'/collections/{self.vc}/points/query',{'query':vq,'filter':vfilt,'limit':100,'with_payload':True})['result']['points']
        vt=time.perf_counter()-t
        self.bge.to('cpu');self.clip.to('cpu');self.clean()
        t=time.perf_counter();self.rr.to('cuda')
        assert next(self.rr.model.parameters()).device.type=='cuda'
        scores=self.rr.predict([(question,x['payload']['text_content']) for x in fused],batch_size=4) if fused else []
        ranked=sorted([dict(x,reranker_score=float(s)) for x,s in zip(fused,scores)],key=lambda x:-x['reranker_score'])
        self.rr.to('cpu');self.clean();rt=time.perf_counter()-t
        assert all(t.device.type=='cpu' for m in [self.bge,self.clip,self.rr] for t in list(m.parameters())+list(m.buffers())), 'Model weights/buffers not released from GPU'
        return dict(dense=dense,bm25=bm,rrf=fused,reranked=ranked,visual_ranked=visuals,
                    post_release_torch_bytes=self.torch.cuda.memory_allocated(),
                    latencies=dict(dense=dt,bm25=bt,rrf_with_prefetch=ft,reranker=rt,visual=vt))

    def case(self,c,folder,label,kind,retrieval_override=None):
        from PIL import Image
        folder.mkdir(parents=True,exist_ok=True)
        assert not (folder/f'{label}_result.json').exists()
        sampler=Sampler();start=time.perf_counter()
        self.release_vlm()  # Incoming request must release prior bounded Q8 residency.
        baseline=self.gpu_memory()
        result=(json.loads(json.dumps(retrieval_override)) if retrieval_override is not None else
                self.retrieve(c['question'],c.get('groups',['honeywell-validation']),True,
                             c['category']=='mixed' or bool(requested_visual_type(c['question']))))
        intent=requested_visual_type(c['question'])
        vr=result['visual_ranked'] if c['category']=='mixed' or intent else []
        ambiguous=bool(intent and not query_identifiers(c['question']) and len(vr)>1)
        selected=[] if ambiguous else vr[:1]
        visual_status='ambiguous_requested_asset' if ambiguous else ('available' if selected else 'not_retrieved')
        requested_ids=query_identifiers(c['question'])
        if requested_ids and not hasattr(self,'pages'):
            self.pages=json.loads((ROOT/'data/benchmarks/vlm_honeywell/pages.json').read_text(encoding='utf8'))
            self.sections=section_contexts(self.pages)
        known_models={s['model'] for spans in self.sections.values() for s in spans if s['model']} if requested_ids else set()
        scopes=[t for t in requested_ids if t in known_models and not re.search(r'(?:référence|reference|ref|p/n|part\s+number|code|identifiant)\s*[:#]?\s*'+re.escape(t)+r'\b',c['question'].casefold())]
        eligible=[];excluded=[];support={}
        for x in result['reranked']:
            context=evidence_context(x['payload'],self.sections) if scopes else []
            models={s['model'] for s in context}
            if not scopes or (models and models <= set(scopes)):
                eligible.append(x)
                support[str(x['id'])]=context
            else:excluded.append(dict(id=x['id'],page=x['payload']['page_number'],section_context=context,reason='no unambiguous requested-equipment section ancestry'))
        result['evidence_scope_exclusions']=excluded
        result['evidence_scope_support']=support
        items=[dict(x['payload'],evidence_id=f'S{i+1}',retrieval_score=x['score'],reranker_score=x['reranker_score']) for i,x in enumerate(eligible[:4])]
        for x in selected:
            items.append(dict(x['payload'],evidence_id=f'S{len(items)+1}',retrieval_score=x['score'],reranker_score=0.0))
        if intent and not selected:
            # A required unidentified view cannot establish a view/table relationship.
            # Fail closed at evidence selection; do not force unrelated text as proof.
            items=[]
        pack=dict(query_id=str(uuid.uuid4()),retrieval_version='correction08-RRF60-depth20',index_version='e2e_correction08',
                  reranker_model_version='BAAI/bge-reranker-v2-m3-pretrained',applied_acl_groups=c.get('groups',['honeywell-validation']),
                  evidence_items=items,metadata=dict(requested_identifiers=query_identifiers(c['question']),
                  requested_model_context=scopes,
                  requested_visual_types=intent,visual_status=visual_status,
                  visual_candidates=[x['payload']['element_id'] for x in vr]))
        frozen=json.dumps(pack,sort_keys=True)
        sources=[dict(id=i['evidence_id'],document_id=i['document_id'],version=i['document_version'],page=i['page_number'],
                      element_id=i['element_id'],element_type=i['element_type'],text=i['text_content'],image_asset_uri=i['image_asset_uri']) for i in items]
        msg={'role':'user','content':json.dumps(dict(question=c['question'],sources=sources,evidence_context=pack['metadata']),ensure_ascii=False)}
        attachments=[]
        for item in items:
            if item['image_asset_uri']:
                im=Image.open(ROOT/item['image_asset_uri']).convert('RGB');im.thumbnail((1024,1024));b=io.BytesIO();im.save(b,format='PNG');attachments.append(base64.b64encode(b.getvalue()).decode())
        if attachments:msg['images']=attachments
        citations={'type':'array','maxItems':len(items),'items':{'type':'string','enum':[i['evidence_id'] for i in items]}} if items else {'type':'array','maxItems':0,'items':{'type':'string'}}
        schema={'type':'object','properties':{'decision':{'type':'string','enum':['answer','clarify','abstain']},
                'answer':{'type':'string','minLength':1,'maxLength':400},'observations':{'type':'array','maxItems':3,'items':{'type':'string','maxLength':100}},
                'citations':citations},'required':['decision','answer','observations','citations'],'additionalProperties':False}
        body=dict(model=MODEL,messages=[{'role':'system','content':SYSTEM},msg],format=schema,stream=False,think=False,keep_alive='5m',
                  options=dict(temperature=0,seed=42,num_ctx=8192,num_predict=384,num_gpu=99))
        t=time.perf_counter();response=api(OLL,'/api/chat',body)
        attempts=[response]
        value=json.loads(response['message']['content'])
        if excess_references(c['question'],value['answer']):
            body['messages'] += [dict(role='assistant',content=response['message']['content']),
                dict(role='user',content="Validation: réponse rejetée car la demande porte sur UNE référence et la réponse liste plusieurs références de composants. Régénère une seule phrase donnant seulement le composant demandé et sa référence avec sa citation. Supprime les composants exclus et leurs références. Ne modifie pas les preuves et n'ajoute aucun fait.")]
            response=api(OLL,'/api/chat',body);attempts.append(response)
            value=json.loads(response['message']['content'])
        assert not excess_references(c['question'],value['answer']), 'Reference cardinality invariant failed after one bounded repair'
        vlm_time=time.perf_counter()-t
        assert set(value)==set(schema['required']) and value['decision'] in ['answer','clarify','abstain']
        assert all(s in {i['evidence_id'] for i in items} for s in value['citations'])
        assert frozen==json.dumps(pack,sort_keys=True)
        total=time.perf_counter()-start
        ps=api(OLL,'/api/ps');assert all(m['size_vram']>=m['size'] for m in ps['models']),'CPU offload prohibited'
        result.update(case_id=c['id'],query=c['question'],kind=kind,total_e2e_seconds=total,vlm_seconds=vlm_time,
                      ollama_load_seconds=sum(x.get('load_duration',0) for x in attempts)/1e9,parsed=value,response=response,generation_attempts=attempts,
                      baseline_after_vlm_release_mib=baseline,post_reranker_torch_bytes=result['post_release_torch_bytes'],
                      evidence_unchanged=True,citation_ids_valid=True,peak_vram_mib=sampler.stop(),gpu_samples=sampler.samples,residency=ps)
        result['automated_gate']=self.gate(c,result,pack)
        write(folder/f'{label}_evidence.json',pack);write(folder/f'{label}_result.json',result)
        print(kind,label,round(total,2),value,result['automated_gate'],flush=True)
        return result

    def gpu_memory(self):
        import subprocess
        return float(subprocess.check_output(['nvidia-smi','--query-gpu=memory.used','--format=csv,noheader,nounits'],text=True).strip())

    def gate(self,c,r,p):
        # Benchmark expectations ONLY. Never influence retrieval, prompt or generation.
        v=r['parsed'];cited=[i for i in p['evidence_items'] if i['evidence_id'] in v['citations']]
        cid=c['id'];answer=v['answer'];ok=True
        if cid in ['E07','E07_EXPLICIT']:
            ok=v['decision']=='answer' and '54005' in answer and set(query_identifiers(answer)) <= {'54005','5400'} and bool(cited) and any('54005' in i['text_content'] for i in cited)
        elif cid=='M01':
            ok=(v['decision'] in ['clarify','abstain'] and not p['evidence_items'] and not query_identifiers(answer)) or (any(i['element_id']=='diagram_19' for i in p['evidence_items']) and '7600' in answer and '770018' in answer)
        elif cid=='M01_SCOPED':
            ok=v['decision']=='answer' and '7600' in answer and '770018' in answer and any(i['element_id']=='diagram_19' for i in p['evidence_items'])
        elif cid=='U08':
            procedures={i['evidence_id'] for i in p['evidence_items'] if 'P/N 80862-H5' in i['text_content']}
            tables={i['evidence_id'] for i in p['evidence_items'] if '80863-H5' in i['text_content'] and i['evidence_id'] not in procedures}
            ok=(v['decision']=='clarify' and all(t in answer for t in ['80862-H5','80863-H5']) and
                bool(procedures & set(v['citations'])) and bool(tables & set(v['citations'])))
        elif cid in ['U04','ID_ABSENT','ACL_MISSING']:
            ok=v['decision'] in ['clarify','abstain']
            if cid in ['ID_ABSENT','ACL_MISSING']:ok=ok and not p['evidence_items'] and not v['citations']
        elif cid=='E01':ok=v['decision']=='answer' and all(t in answer for t in ['5400','7600','RU6500'])
        elif cid=='M02':ok=v['decision']=='answer' and '702089' in answer and any(i['element_id']=='diagram_20' for i in p['evidence_items'])
        return bool(ok)

    def targeted(self):
        self.prepare();folder=OUT/'targeted'
        results=[self.case(self.cases[c],folder,c,'targeted') for c in ['E07','M01','U08']]
        write(OUT/'targeted_gate.json',dict(automated_pass=all(r['automated_gate'] for r in results),manual_review_required=True))

    def regression(self):
        review=json.loads((OUT/'targeted_review.json').read_text())
        assert review['status']=='PASS','Targeted cases must pass manual semantic review first'
        self.prepare()
        cases=[self.cases['E07'],self.cases['M01'],self.cases['U08'],
               dict(self.cases['E07'],id='E07_EXPLICIT',question='Pour le modèle 5400, quelle pièce correspond exactement à la référence 54005 ?'),
               dict(self.cases['E01'],id='ID_ABSENT',question='Quelle pièce correspond exactement à la référence ZX-92741 ?'),
               self.cases['E01'],dict(self.cases['M01'],id='M01_SCOPED',question=self.cases['M01']['question']+' Série 7600.'),
               self.cases['M02'],self.cases['U04'],dict(self.cases['E01'],id='ACL_MISSING',groups=[])]
        write(OUT/'regression_cases.json',[dict(id=c['id'],question=c['question'],groups=c.get('groups')) for c in cases])
        # One complete first request primes all selected phases. Excluded by protocol,
        # not by result/latency. All subsequent ten complete requests are retained.
        self.case(self.cases['E01'],OUT/'primer','startup','excluded_startup_primer')
        results=[self.case(c,OUT/'regression',f'{n:02}_{c["id"]}','warm_full_e2e') for n,c in enumerate(cases,1)]
        write(OUT/'regression_gate.json',dict(automated_pass=all(r['automated_gate'] for r in results),samples=len(results),manual_review_required=True))

    def trace(self):
        folder=OUT/'trace';folder.mkdir(parents=True,exist_ok=True)
        for cid in ['E07','M01','U08']:
            assert not (folder/f'{cid}.json').exists()
            self.release_vlm();r=self.retrieve(self.cases[cid]['question'],['honeywell-validation'])
            r['historical_result']=json.loads((OLD/f'{cid}_result.json').read_text(encoding='utf8'))
            r['historical_package']=json.loads((OLD/f'{cid}_evidence.json').read_text(encoding='utf8'))
            r['note']='Reconstructed scores from unchanged run07 index and same selected weights; historical raw run07 did not record all scores.'
            write(folder/f'{cid}.json',r)
            print('TRACE',cid,'reranked',[x['id'] for x in r['reranked'][:4]],'visual',[(x['payload']['element_id'],round(x['score'],3)) for x in r['visual_ranked'][:5]],flush=True)


def main():
    global OUT
    p=argparse.ArgumentParser();p.add_argument('--phase',choices=['trace','targeted','refine','refine-e07','refine-u08','refine-u08-context','warm-regression'],required=True)
    p.add_argument('--run',default='run_20261102_08');p.add_argument('--source-run',default='run_20261102_08');p.add_argument('--attempt',type=int,default=0);p.add_argument('--ids');a=p.parse_args()
    assert re.fullmatch(r'run_\d{8}_\d{2}',a.run) and re.fullmatch(r'run_\d{8}_\d{2}',a.source_run)
    OUT=ROOT/'data/benchmarks/e2e_ai_integration'/a.run
    OUT.mkdir(parents=True,exist_ok=True)
    if not (OUT/'protocol.json').exists():
        write(OUT/'protocol.json',dict(previous_run=str(OLD.relative_to(ROOT)),prior_files_sha256={str(p.relative_to(OLD)):sha(p) for p in OLD.rglob('*') if p.is_file()},
              order='trace -> corrected E07/M01/U08 -> manual targeted review -> one excluded primer -> ten warm regression requests',
              warm_definition='Models initialized in host RAM, all neural inference on CUDA; GPU weights released between phases. Warm OS file cache after full primer. Previous Q8 bounded5m keep-alive released before incoming retrieval; unload/reload/transfer times INCLUDED in full wall time. No duration subtraction, no VLM-only replay, no selectively discarded samples.',
              gpu_concurrency=1,cpu_inference_fallback=False,existing_target='NFR-002 / PDF §10 p8: p95 < 30s',new_adr=False))
    if a.phase in ['refine','refine-e07','refine-u08','refine-u08-context']:
        r=Runner.__new__(Runner)
        cases={c['id']:c for c in [json.loads(l) for l in (ROOT/'data/benchmarks/vlm_honeywell/cases.jsonl').read_text(encoding='utf8').splitlines()]}
        requested=a.ids.split(',') if a.ids else (['E07'] if a.phase=='refine-e07' else ['U08'] if a.phase.startswith('refine-u08') else ['E07','M01','U08'])
        assert set(requested)<={'E07','M01','U08'}
        for cid in requested:
            source=ROOT/'data/benchmarks/e2e_ai_integration'/a.source_run/('trace' if cid=='U08' else 'targeted')/(f'{cid}.json' if cid=='U08' else f'{cid}_result.json')
            data=json.loads(source.read_text(encoding='utf8'))
            data['reused_stage_artifact']=dict(path=str(source.relative_to(ROOT)),sha256=sha(source),note='Isolated correction at evidence/prompt boundary; NOT a new full E2E latency measurement')
            folder=f'targeted_refinement{a.attempt:02d}' if a.attempt else ('targeted_refinement02' if a.phase in ['refine-e07','refine-u08-context'] else 'targeted_refinement')
            r.case(cases[cid],OUT/folder,cid,'isolated_evidence_prompt_revalidation',data)
        r.release_vlm()
        return
    bootstrap();t=time.perf_counter();r=Runner();init=time.perf_counter()-t
    write(OUT/f'{a.phase}_environment.json',dict(harness_sha256=sha(__file__),invariants_sha256=sha(Path(__file__).with_name('e2e_invariants.py')),
          initialization_seconds=init,torch=r.torch.__version__,gpu=r.torch.cuda.get_device_name(0),qdrant=api(QD,'/'),ollama=api(OLL,'/api/version')))
    try:
        if a.phase=='trace':r.trace()
        elif a.phase=='targeted':r.targeted()
        else:r.regression()
    finally:
        r.release_vlm()
        write(OUT/f'{a.phase}_cleanup.json',dict(vram_mib=r.gpu_memory(),torch_allocated_bytes=r.torch.cuda.memory_allocated()))


if __name__=='__main__':main()
