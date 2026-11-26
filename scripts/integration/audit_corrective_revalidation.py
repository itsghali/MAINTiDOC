"""Read-only structural/provenance/performance audit of corrective regression.

Manual semantic review remains separate; this never claims ID membership proves
grounding. No neural models, application services, or benchmark reruns.
"""
import argparse
import json
import re
import statistics
from pathlib import Path

import pymupdf
from audit_ai_results import percentile
from validate_ai_pipeline import ROOT, sha, write


def main():
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);a=p.parse_args()
    files=sorted((a.run/'regression').glob('*_result.json'))
    pdf=pymupdf.open(ROOT/'data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf')
    images=json.loads((ROOT/'data/benchmarks/vlm_honeywell/image_manifest.json').read_text(encoding='utf8'))
    rows=[];checks=[]
    for file in files:
        r=json.loads(file.read_text(encoding='utf8'));rows.append(r)
        pack=json.loads(file.with_name(file.name.replace('_result','_evidence')).read_text(encoding='utf8'))
        items={i['evidence_id']:i for i in pack['evidence_items']};v=r['parsed']
        source_ok=True
        for i in items.values():
            if i['element_type']=='text':
                match=re.fullmatch(r'p(\d+)-chars-(\d+)-(\d+)',i['element_id'])
                if not match:source_ok=False;continue
                page,start,end=map(int,match.groups())
                source_ok &= page==i['page_number'] and pdf[page-1].get_text()[start:end]==i['text_content']
            else:
                im=images[i['element_id']]
                source_ok &= sha(ROOT/i['image_asset_uri'])==im['sha256'] and i['page_number']==im['page']
        anchors_ok=True
        for context in r['evidence_scope_support'].values():
            for span in context:
                anchor=span['anchor']
                anchors_ok &= pdf[anchor['page']-1].get_text()[anchor['char']:].startswith(anchor['label'])
        shape=(set(v)=={'decision','answer','observations','citations'} and v['decision'] in ['answer','clarify','abstain']
               and isinstance(v['answer'],str) and 0<len(v['answer'])<=400 and isinstance(v['observations'],list)
               and len(v['observations'])<=3 and all(isinstance(t,str) and len(t)<=100 for t in v['observations'])
               and isinstance(v['citations'],list) and all(isinstance(s,str) for s in v['citations']))
        checks.append(dict(label=file.stem,case_id=r['case_id'],shape=shape,source_exact=bool(source_ok),
                           heading_anchors_exact=bool(anchors_ok),citations_in_package=all(s in items for s in v['citations']),
                           package_unchanged=r['evidence_unchanged'],citations=len(v['citations']),automated_gate=r['automated_gate'],
                           semantic_support='MANUAL REVIEW REQUIRED'))
    timings=[r['total_e2e_seconds'] for r in rows]
    simple=[r['total_e2e_seconds'] for r in rows if r['case_id'] in ['E07','E07_EXPLICIT','ID_ABSENT','E01','U04','ACL_MISSING']]
    proto=json.loads((a.run/'protocol.json').read_text())
    old=ROOT/proto['previous_run']
    original_unchanged=all(sha(old/path)==digest for path,digest in proto['prior_files_sha256'].items())
    frozen=json.loads((a.run/'final_protocol_addendum.json').read_text())['frozen_code']
    frozen_ok=all(sha(a.run/'code'/name)==digest and sha(ROOT/'scripts/integration'/name)==digest for name,digest in frozen.items())
    baseline=[r['baseline_after_vlm_release_mib'] for r in rows]
    result=dict(samples=len(rows),warm_full_e2e=dict(median=statistics.median(timings) if timings else None,p95=percentile(timings,.95)),
                simple_request_subset=dict(samples=len(simple),median=statistics.median(simple) if simple else None,p95=percentile(simple,.95)),
                existing_target='NFR-002 / FROM PDF §10 p8 / TARGET: p95 < 30s for simple requests',
                target_met=bool(simple and percentile(simple,.95)<30 and percentile(timings,.95)<30),
                initial_primer_excluded=True,slow_samples_discarded=False,
                peak_regression_vram_mib=max((r['peak_vram_mib'] for r in rows),default=None),
                baseline_mib=baseline,baseline_drifts_mib=[b-baseline[0] for b in baseline],
                post_release_torch_bytes=[r['post_reranker_torch_bytes'] for r in rows],
                generation_attempts=[len(r['generation_attempts']) for r in rows],
                ollama_load_seconds=[r['ollama_load_seconds'] for r in rows],
                run07_bytes_unchanged=original_unchanged,frozen_code_matches_executed_source=frozen_ok,
                checks=checks,manual_review_required=True)
    write(a.run/'integrity_performance_audit.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='checks'},indent=2))


if __name__=='__main__':main()
