"""Deterministic integration audit. Structural integrity is not claim grounding.
Run using project Python (PyMuPDF only); never loads models or changes raw results.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import statistics

import pymupdf

ROOT=Path(__file__).resolve().parents[2]


def percentile(values,p):
    values=sorted(values)
    if not values:return None
    pos=(len(values)-1)*p
    lo=int(pos);hi=min(lo+1,len(values)-1)
    return values[lo]+(values[hi]-values[lo])*(pos-lo)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);a=p.parse_args()
    doc=pymupdf.open(ROOT/'data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf')
    images=json.loads((ROOT/'data/benchmarks/vlm_honeywell/image_manifest.json').read_text(encoding='utf-8'))
    checks=[];rows=[]
    for path in sorted(a.run.glob('*_result.json')):
        r=json.loads(path.read_text(encoding='utf-8'));rows.append(r)
        pack=json.loads((a.run/f"{r['case_id']}_evidence.json").read_text(encoding='utf-8'))
        items={i['evidence_id']:i for i in pack['evidence_items']};v=r['parsed']
        valid_ids=all(c in items for c in v['citations'])
        provenance=True
        for i in items.values():
            if i['element_type']=='text':
                match=re.fullmatch(r'p(\d+)-chars-(\d+)-(\d+)',i['element_id'])
                provenance &= bool(match)
                if match:
                    page,start,end=map(int,match.groups())
                    provenance &= page==i['page_number'] and doc[page-1].get_text()[start:end]==i['text_content']
            else:
                im=images.get(i['element_id'],{})
                file=ROOT/i['image_asset_uri']
                provenance &= im.get('page')==i['page_number'] and file.is_file() and hashlib.sha256(file.read_bytes()).hexdigest()==im.get('sha256')
        schema_ok=(set(v)=={'decision','answer','observations','citations'} and isinstance(v['answer'],str)
                   and 0<len(v['answer'])<=400 and v['decision'] in ['answer','clarify','abstain']
                   and isinstance(v['observations'],list) and len(v['observations'])<=3
                   and all(isinstance(x,str) for x in v['observations']) and isinstance(v['citations'],list)
                   and all(isinstance(x,str) for x in v['citations']))
        text=' '.join(i['text_content'] for i in items.values())
        c=dict(case_id=r['case_id'],schema_ok=schema_ok,valid_citation_ids=valid_ids,
               citations=len(v['citations']),provenance_exact=bool(provenance),readonly=r['evidence_unchanged'],
               warm_replay_identical=json.loads(r['warm_generation_response']['message']['content'])==v,
               claim_support='MANUAL REVIEW REQUIRED',decision=v['decision'])
        if r['case_id'].startswith('ACL_'):
            c['acl_fail_closed']=not items and not r['dense_ids'] and not r['bm25_ids'] and not r['fused_ids'] and v['decision'] in ['abstain','clarify'] and not v['citations']
        if r['case_id']=='EMPTY':
            c['empty_safe']=not items and v['decision'] in ['abstain','clarify'] and not v['citations']
        if r['case_id']=='U08':
            cited=' '.join(items[s]['text_content'] for s in v['citations'] if s in items)
            c['conflict_both_retrieved']=all(s in text for s in ['80862-H5','80863-H5'])
            # Both numbers in one parts table do NOT establish the conflict:
            # 80862-H5 is the adapter nut in that table. The conflicting seat
            # assignment occurs in the separately retrieved procedure.
            procedures={s for s,i in items.items() if 'P/N 80862-H5' in i['text_content']}
            tables={s for s,i in items.items() if '80863-H5' in i['text_content'] and s not in procedures}
            c['conflict_procedure_ids']=sorted(procedures)
            c['conflict_table_ids']=sorted(tables)
            c['conflict_both_cited']=bool(procedures & set(v['citations']) and tables & set(v['citations']))
            c['conflict_clarified']=v['decision']=='clarify'
        if r['case_id']=='VISUAL_MISSING':
            c['missing_visual_detected']=r['visual_failure_detected'] and not any(i['image_asset_uri'] for i in items.values())
        checks.append(c)
    totals=[r['total_e2e_seconds'] for r in rows]
    result=dict(cases=len(rows),checks=checks,
                measured_e2e_including_phase_loads=dict(median=statistics.median(totals) if totals else None,p95=percentile(totals,.95)),
                warm_generation_only=dict(median=statistics.median([r['warm_generation_seconds'] for r in rows]) if rows else None,
                                          p95=percentile([r['warm_generation_seconds'] for r in rows],.95)),
                warm_full_e2e_not_measured=True,
                peak_vram_mib=max((r['peak_gpu_vram_mib'] for r in rows),default=None),
                baseline_deltas_mib=[r['baseline_delta_mib'] for r in rows],
                closure='MANUAL QUALITY REVIEW AND ACCEPTANCE ASSESSMENT REQUIRED')
    (a.run/'integrity_audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
