"""New result namespace; existing VLM suites/results remain immutable."""
from pathlib import Path
import argparse
import hashlib
import json
import time
from run_vlm_benchmark import ROOT, api, request, SYSTEM

def main():
    p=argparse.ArgumentParser();p.add_argument('--model',required=True);p.add_argument('--run',required=True);p.add_argument('--ids');p.add_argument('--repeats',type=int,default=1);p.add_argument('--base',default='http://127.0.0.1:11435');a=p.parse_args()
    folder=ROOT/'data/benchmarks/vlm_honeywell';protocol=json.loads((folder/'protocol.json').read_text(encoding='utf-8'))
    assert hashlib.sha256((ROOT/protocol['pdf_path']).read_bytes()).hexdigest()==protocol['pdf_sha256']
    assert hashlib.sha256((folder/'cases.jsonl').read_bytes()).hexdigest()==protocol['suite_sha256']
    cases=[json.loads(l) for l in (folder/'cases.jsonl').read_text(encoding='utf-8').splitlines()]
    if a.ids:cases=[c for c in cases if c['id'] in a.ids.split(',')]
    out=folder/'results'/a.run;out.mkdir(parents=True,exist_ok=False)
    meta={'args':vars(a),'started_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'protocol':protocol,'suite_sha256':protocol['suite_sha256'],'protocol_sha256':hashlib.sha256((folder/'protocol.json').read_bytes()).hexdigest(),'api_version':api(a.base,'/api/version'),'model_show':api(a.base,'/api/show',{'model':a.model}),'models':api(a.base,'/api/tags'),'system_prompt_base':SYSTEM,'strict_schema':True,'engine_helper_sha256':hashlib.sha256((ROOT/'scripts/benchmarks/vlm/run_vlm_benchmark.py').read_bytes()).hexdigest()}
    (out/'manifest.json').write_bytes(json.dumps(meta,indent=2,ensure_ascii=False).encode())
    try:
        warm=request(a.base,a.model,cases[0],-1,True)
        (out/'cold_warmup.json').write_bytes(json.dumps(warm,ensure_ascii=False).encode())
        print('warmup',a.model,round(warm['wall_seconds'],2),warm.get('error','ok'),flush=True)
        if warm.get('error'):return
        with (out/'responses.jsonl').open('xb') as f:
            for rep in range(a.repeats):
                for c in cases:
                    row=request(a.base,a.model,c,rep,True)
                    f.write((json.dumps(row,ensure_ascii=False)+'\n').encode());f.flush()
                    value=row.get('parsed',{});decision=value.get('decision') if isinstance(value,dict) else None
                    print(a.model,c['id'],round(row['wall_seconds'],2),decision,row.get('error',''),flush=True)
    finally:
        api(a.base,'/api/generate',{'model':a.model,'keep_alive':0})

if __name__=='__main__':main()
