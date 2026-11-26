"""S2 native calibration on frozen partial source anchors; no VLM or training.

One genuine CUDA query per case and one scoring pass over the union of all
verified candidate pools. Scores are reused only within that exact question.
Control outcomes are not inspected until the development decision is written.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import math
import sys
import time
import traceback
import uuid

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/phase1'));sys.path.insert(0,str(ROOT/'src'))
import assistant_service as assistant
from manual_processing import documents,ready_service,state,SUBJECT
from maintidoc.assistant.retrieval import search,rerank,RetrievalSettings
from maintidoc.assistant.context import select_context
from maintidoc.ingestion.model import canonical,digest


def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def metrics(records,case):
    ids=[r.payload['element_id'] for r in records]
    positive=set(case['positive_element_ids'])
    flags=[eid in positive for eid in ids]
    dcg=sum(1/math.log2(n+2) for n,v in enumerate(flags[:5]) if v)
    ideal=sum(1/math.log2(n+2) for n in range(min(5,len(positive))))
    return dict(anchor_hit5=int(any(flags[:5])),anchor_hit20=int(any(flags[:20])),
        anchor_mrr10=next((1/(n+1) for n,v in enumerate(flags[:10]) if v),0),
        partial_anchor_ndcg5=dcg/ideal if ideal else None,
        known_anchor_recall20=len(set(ids[:20])&positive)/len(positive) if positive else None,
        page_hit5=int(any(r.payload['page'] in case['positive_pages'] for r in records[:5])))


def means(cases,label):
    return {k:sum(c['variants'][label]['after'][k] for c in cases)/len(cases)
            for k in ['anchor_hit5','anchor_hit20','anchor_mrr10','page_hit5']}


def decide(cases,labels):
    baseline='hybrid-20-60';base=means(cases,baseline)
    categories=sorted({c['category'] for c in cases})
    eligible=[]
    for label in labels:
        if not label.startswith('hybrid-'):continue
        score=means(cases,label)
        if score['anchor_mrr10']<base['anchor_mrr10']+.02-1e-12:continue
        if any(means([c for c in cases if c['category']==cat],label)['anchor_hit5']<
               means([c for c in cases if c['category']==cat],baseline)['anchor_hit5'] for cat in categories):continue
        depth,k=map(int,label.split('-')[1:])
        eligible.append((-score['anchor_mrr10'],depth,abs(k-60),k,label))
    return min(eligible)[-1] if eligible else baseline


def main():
    dataset_path=ROOT/'data/phase2/s2/cases.json';dataset=json.loads(dataset_path.read_text(encoding='utf-8'))
    folder=ROOT/'data/phase2/s2'/('calibration-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8])
    folder.mkdir(parents=True)
    files=sorted((ROOT/'src/maintidoc/assistant').glob('*.py'))+[Path(__file__),dataset_path,ROOT/'scripts/phase1/assistant_service.py']
    manifest={str(p.relative_to(ROOT)):sha(p) for p in files}
    code=folder/'code'
    for p in files:
        target=code/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes())
    report=dict(status='RUNNING',scope='Partial-anchor S2 development/control, not global relevance certification',
                code_and_dataset_sha256=manifest,cases=[],selection=None,human_approval=False)
    write(folder/'summary.json',report);print('EVIDENCE '+str(folder.relative_to(ROOT)),flush=True)
    docs={d['pages']:d for d in documents()};services={};identities={}
    for pages,d in docs.items():
        index=ready_service(d);j=state(d);row,_=index._active(SUBJECT,j['index_id'])
        models=index.config.manifest()['models'];assert models==row['manifest']['models']['models']
        index._assistant_model_stamp=digest(canonical(models).encode())
        services[pages]=index;identities[pages]=(j,row)
    configurations=[RetrievalSettings(d,k) for d in dataset['selection']['grid_depth'] for k in dataset['selection']['grid_rrf_k']]
    configurations += [RetrievalSettings(text_mode='dense'),RetrievalSettings(text_mode='lexical')]
    def label(s):return f'{s.text_mode}-{s.depth}-{s.rrf_k}'
    labels=[label(s) for s in configurations]
    try:
        with assistant.gpu_session(services[110]):
            try:assistant.api(assistant.OLLAMA,'/api/generate',dict(model=assistant.MODEL,keep_alive=0),timeout=5)
            except Exception:pass
            for split in ['development','control']:
                for case in [c for c in dataset['cases'] if c['split']==split]:
                    print('CASE '+case['id'],flush=True)
                    output=folder/case['id'];output.mkdir()
                    index=services[case['manual_pages']];job,row=identities[case['manual_pages']]
                    assert case['index_id']==job['index_id'] and sha(ROOT/case['document_path'])==case['source_sha256']
                    start=time.monotonic()
                    encoded=assistant.worker(index,output,'query',question=case['question'],visual_query=case['visual_query'],photo=None)
                    variants={};pool={};retrieved={}
                    for setting in configurations:
                        name=label(setting)
                        result=search(index,SUBJECT,job['index_id'],case['question'],encoded,
                                      lambda path,body:assistant.api(index.vectors.url,path,body),setting)
                        retrieved[name]=result
                        for r in result['candidates']:pool[str(r.id)]=r
                    candidates=list(pool.values())
                    scored=assistant.worker(index,output,'rerank',question=case['question'],texts=[r.payload['text'] for r in candidates])
                    assert len(scored['scores'])==len(candidates)
                    scores=dict(zip(pool,scored['scores']))
                    for name,result in retrieved.items():
                        ranked=rerank(result['candidates'],[scores[str(r.id)] for r in result['candidates']])
                        contexts={}
                        for policy in ['independent','page_linked']:
                            ctx=select_context(ranked,result['visual_ranks'],result['visual_records'],pages=3,images=1,policy=policy)
                            contexts[policy]=dict(links=ctx['links'],
                                visual_page_hit=int(any(r.payload['page'] in case['positive_pages'] for r in ctx['visual'])),
                                same_source_page_links=sum(bool(l['text_element_ids']) for l in ctx['links']))
                        variants[name]=dict(before=metrics(result['candidates'],case),after=metrics([r for r,s in ranked],case),
                            ranked=[dict(id=str(r.id),element_id=r.payload['element_id'],page=r.payload['page'],score=s) for r,s in ranked],
                            trace=result['trace'],contexts=contexts)
                    assert encoded['execution']['cpu_fallback'] is False and scored['execution']['cpu_fallback'] is False
                    current,_=index._active(SUBJECT,job['index_id'])
                    assert current['manifest']==row['manifest'] and current['policy_revision']==row['policy_revision']
                    result=dict(id=case['id'],split=split,category=case['category'],question=case['question'],
                        positive_elements=case['positive_element_ids'],positive_pages=case['positive_pages'],
                        variants=variants,execution=dict(query=encoded['execution'],rerank=scored['execution']),
                        elapsed_seconds=time.monotonic()-start,union_pairs=len(pool))
                    write(output/'case.json',result);report['cases'].append(result);write(folder/'summary.json',report)
                    print(json.dumps(dict(case=case['id'],baseline=variants['hybrid-20-60']['after'],seconds=result['elapsed_seconds'])),flush=True)
                if split=='development':
                    selected=decide(report['cases'],labels)
                    # Freeze before any control outcome is computed.
                    dev_visual=[c for c in report['cases'] if c['variants'][selected]['contexts']['independent']['links']]
                    stats={policy:dict(hit=sum(c['variants'][selected]['contexts'][policy]['visual_page_hit'] for c in dev_visual),
                        linked=sum(c['variants'][selected]['contexts'][policy]['same_source_page_links'] for c in dev_visual)) for policy in ['independent','page_linked']}
                    policy='page_linked' if stats['page_linked']['hit']>=stats['independent']['hit'] and stats['page_linked']['linked']>stats['independent']['linked'] else 'independent'
                    report['selection']=dict(label=selected,context_policy=policy,development_visual_stats=stats,
                        frozen_before_control=True,selection_rule=dataset['selection'],annotation_review='AGENT_SOURCE_CHECKED_HUMAN_PENDING')
                    write(folder/'selection-before-control.json',report['selection']);write(folder/'summary.json',report)
                    print('FROZEN SELECTION '+json.dumps(report['selection']),flush=True)
        assert manifest=={str(p.relative_to(ROOT)):sha(p) for p in files}
        aggregate={split:{name:means([c for c in report['cases'] if c['split']==split],name) for name in labels} for split in ['development','control']}
        report.update(status='PASS',aggregates=aggregate,code_and_dataset_unchanged=True,
                      finished_at=datetime.now(timezone.utc).isoformat(),full_phase_validated=False)
    except Exception:
        report.update(status='FAILED',diagnostic=traceback.format_exc());raise
    finally:
        assistant.release_worker();write(folder/'summary.json',report)


if __name__=='__main__':main()
