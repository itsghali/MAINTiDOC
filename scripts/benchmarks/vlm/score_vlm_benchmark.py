"""Transparent diagnostic scores; never substitutes manual claim-support review."""
from pathlib import Path
import argparse
import collections
import json
import math
import statistics

ROOT=Path(__file__).resolve().parents[3]
p=argparse.ArgumentParser();p.add_argument('run');a=p.parse_args()
folder=ROOT/'data/benchmarks/vlm/results'/a.run
cases={c['id']:c for c in map(json.loads,(ROOT/'data/benchmarks/vlm/cases.jsonl').read_text(encoding='utf-8').splitlines())}
rows=[]
for x in map(json.loads,(folder/'responses.jsonl').read_text(encoding='utf-8').splitlines()):
    c=cases[x['case_id']];o=x.get('parsed',{});valid=isinstance(o,dict)
    text=json.dumps(o,ensure_ascii=False).casefold();groups=c['required_fact_groups'];allowed={s['id'] for s in c['sources']}
    cited=o.get('citations',[]) if valid else []
    rows.append({'case_id':c['id'],'repeat':x['repeat'],'category':c['category'],'valid_json':valid and 'decision' in o and 'answer' in o,
      'complete_schema':valid and isinstance(o.get('answer'),str) and o.get('decision') in ['answer','clarify','abstain'] and isinstance(o.get('observations'),list) and isinstance(o.get('citations'),list),
      'decision_correct':o.get('decision')==c['expected_decision'] if valid else False,
      'fact_groups_hit':sum(any(w.casefold() in text for w in group) for group in groups),'fact_groups_total':len(groups),
      'citation_ids_valid':isinstance(cited,list) and all(isinstance(i,str) and i in allowed for i in cited),
      'expected_citation_present':all(i in cited for i in c['expected_citations']) if isinstance(cited,list) else False,
      'wall_seconds':x['wall_seconds'],'peak_global_gpu_mib':x['peak_global_gpu_mib'],'done_reason':x.get('response',{}).get('done_reason'),
      'error':x.get('error'),'output':o,'raw_content':x.get('response',{}).get('message',{}).get('content','')})
lat=sorted(x['wall_seconds'] for x in rows)
summary={'run':a.run,'requests':len(rows),'valid_json':sum(x['valid_json'] for x in rows),'complete_schema':sum(x['complete_schema'] for x in rows),'decision_correct':sum(x['decision_correct'] for x in rows),
 'fact_groups_hit':sum(x['fact_groups_hit'] for x in rows),'fact_groups_total':sum(x['fact_groups_total'] for x in rows),
 'invalid_citation_ids':sum(not x['citation_ids_valid'] for x in rows),'missing_expected_citations':sum(not x['expected_citation_present'] for x in rows),
 'errors':sum(bool(x['error']) for x in rows),'length_stops':sum(x['done_reason']=='length' for x in rows),
 'p50_seconds':statistics.median(lat),'p95_seconds':lat[max(0,math.ceil(.95*len(lat))-1)],'peak_global_gpu_mib':max((x['peak_global_gpu_mib'] or 0 for x in rows),default=0),
 'manual_review_required':True,'citation_support_rate':'NOT COMPUTED BY ID CHECKS'}
(folder/'diagnostic_scores.json').write_text(json.dumps({'summary':summary,'cases':rows},indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps(summary,indent=2))
