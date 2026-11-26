"""Diagnostics only; manual PDF/image support review remains necessary."""
from pathlib import Path
import argparse
import collections
import json
import math
import statistics

ROOT=Path(__file__).resolve().parents[3]
p=argparse.ArgumentParser();p.add_argument('run');a=p.parse_args()
base=ROOT/'data/benchmarks/vlm_honeywell';out=base/'results'/a.run
cases={c['id']:c for c in map(json.loads,(base/'cases.jsonl').read_text(encoding='utf-8').splitlines())}
rows=[]
for x in map(json.loads,(out/'responses.jsonl').read_text(encoding='utf-8').splitlines()):
    c=cases[x['case_id']];o=x.get('parsed',{});o=o if isinstance(o,dict) else {}
    groups=c['required_fact_groups'];text=json.dumps(o,ensure_ascii=False).casefold()
    allowed={s['id'] for s in c['sources']};cites=o.get('citations',[])
    complete=set(o)=={'decision','answer','observations','citations'} and o.get('decision') in ['answer','clarify','abstain'] and isinstance(o.get('answer'),str) and 1<=len(o['answer'])<=400 and isinstance(o.get('observations'),list) and len(o['observations'])<=3 and all(isinstance(z,str) and len(z)<=100 for z in o['observations']) and isinstance(cites,list) and len(cites)<=len(c['sources']) and all(z in allowed for z in cites)
    rows.append({'case_id':c['id'],'repeat':x['repeat'],'category':c['category'],'complete_schema':complete,'exact_decision':o.get('decision')==c['expected_decision'],'acceptable_decision':o.get('decision') in c['acceptable_safe_decisions'],'fact_hits':sum(any(w.casefold() in text for w in g) for g in groups),'fact_groups':len(groups),'valid_citation_ids':isinstance(cites,list) and all(isinstance(z,str) and z in allowed for z in cites),'required_citations_present':all(z in cites for z in c['expected_citations']) if isinstance(cites,list) else False,'empty_answer':not bool(o.get('answer','').strip()),'wall_seconds':x['wall_seconds'],'peak_global_gpu_mib':x.get('peak_global_gpu_mib'),'error':x.get('error'),'done_reason':x.get('response',{}).get('done_reason'),'output':o})
lat=sorted(x['wall_seconds'] for x in rows)
summary={'run':a.run,'requests':len(rows),'complete_schema':sum(x['complete_schema'] for x in rows),'exact_decision':sum(x['exact_decision'] for x in rows),'acceptable_decision':sum(x['acceptable_decision'] for x in rows),'fact_hits':sum(x['fact_hits'] for x in rows),'fact_groups':sum(x['fact_groups'] for x in rows),'invalid_citation_ids':sum(not x['valid_citation_ids'] for x in rows),'missing_citations_all_answerable':sum(not x['required_citations_present'] for x in rows),'missing_citations_text_mixed':sum(not x['required_citations_present'] for x in rows if x['category'] in ['FR_to_EN','FR_to_FR','mixed']),'errors':sum(bool(x['error']) for x in rows),'length_stops':sum(x['done_reason']=='length' for x in rows),'empty_answers':sum(x['empty_answer'] for x in rows),'p50_seconds':statistics.median(lat),'p95_seconds':lat[max(0,math.ceil(.95*len(lat))-1)],'peak_global_gpu_mib':max((x['peak_global_gpu_mib'] or 0 for x in rows),default=0),'manual_source_support_required':True}
(out/'diagnostic_scores.json').write_bytes(json.dumps({'summary':summary,'cases':rows},indent=2,ensure_ascii=False).encode())
print(json.dumps(summary,indent=2))
