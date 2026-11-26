"""Read-only phase1 demonstration over the tested S4 source and isolated targets."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from s4_runtime import ROOT,service,spec,start
from maintidoc.ingestion import IngestionError
from maintidoc.indexing.vectors import COLLECTIONS
from maintidoc.recovery import Recovery


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def denied(call):
    try:call()
    except IngestionError as e:
        assert e.code=='ACCESS_DENIED';return True
    raise AssertionError('Expected refusal did not occur')


def disk_usage():
    result=[]
    for number in range(8):
        project=spec(number)['project']
        for name in ['postgres','minio','qdrant']:
            container=project+'-'+name+'-1'
            inspected=subprocess.run(['docker','inspect','--format','{{json .Mounts}}',container],capture_output=True,text=True,timeout=15)
            if inspected.returncode:continue
            for mount in json.loads(inspected.stdout):
                if mount['Type']!='volume':continue
                measured=subprocess.run(['docker','exec',container,'du','-sk',mount['Destination']],capture_output=True,text=True,timeout=30)
                row={'container':container,'volume':mount['Name'],'destination':mount['Destination']}
                if measured.returncode==0:
                    row['used_bytes_from_du_kib']=int(measured.stdout.split()[0])*1024
                else:row['measurement']='du unavailable; no size inferred'
                result.append(row)
    return result


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--evidence-dir',type=Path,required=True);args=parser.parse_args()
    folder=args.evidence_dir.resolve();output=folder/'demonstration.json'
    if output.exists():raise FileExistsError('Preserve existing demonstration evidence')
    manifest=json.loads((folder/'initial-index.json').read_text(encoding='utf-8'))
    cumulative=json.loads((folder/'cumulative-manifest.json').read_text(encoding='utf-8'))
    os.environ['MAINTIDOC_S4_RUN']=cumulative['run_id']
    assert all(sha(ROOT/p)==value for p,value in cumulative['code'].items())
    suites={}
    for name,relative,expected in [('s4','tests.xml',22),('contracts','contracts/tests.xml',18),('s2','regression-s2/tests.xml',20),('s3','regression-s3/tests.xml',16)]:
        path=folder/relative;suite=next(ET.parse(path).getroot().iter('testsuite'))
        if name=='s2' and int(suite.attrib['failures'])==1:
            assert int(suite.attrib['tests'])==expected and int(suite.attrib['errors'])==int(suite.attrib['skipped'])==0
            failed=[case.attrib['name'] for case in ET.parse(path).getroot().iter('testcase') if case.find('failure') is not None]
            assert failed==['test_real_qdrant_outage_fails_closed']
            proof=json.loads((folder/'qdrant-readiness-corrective.json').read_text())
            correction=(folder/proof['junit_relative_path']).resolve()
            assert correction.is_relative_to(folder)
            corrected=next(ET.parse(correction).getroot().iter('testsuite'))
            assert int(corrected.attrib['tests'])==1 and all(int(corrected.attrib[k])==0 for k in ['failures','errors','skipped'])
            assert json.loads((folder/'qdrant-readiness-corrective.json').read_text())['status']=='PASS'
            lineage=json.loads((folder/'readiness-correction-lineage-final.json').read_text())
            assert lineage['other_19_test_cases_unchanged'] and not lineage['runtime_application_modified']
            suites[name]={'tests':expected,'status':'19 initial PASS +1 corrected outage PASS','xml_sha256':sha(path),'corrective_xml_sha256':sha(correction)}
        else:
            assert int(suite.attrib['tests'])==expected and all(int(suite.attrib[k])==0 for k in ['failures','errors','skipped'])
            suites[name]={'tests':expected,'xml_sha256':sha(path)}
    record=json.loads((folder/'backup.json').read_text(encoding='utf-8'))
    archive,data=Recovery.verify(record['directory'],record['manifest_sha256'])
    scopes={};page_image=None
    for number,name in [(0,'source'),(1,'restored_snapshot'),(2,'rebuilt_cuda')]:
        start(number);idx=service(number,initialize=False)
        counts={kind:len(idx.read('reader',manifest['index_id'],kind)) for kind in COLLECTIONS}
        assert counts=={'text':1457,'visual':184}
        for kind in COLLECTIONS:
            records=idx.read('reader',manifest['index_id'],kind)
            assert {str(p.id):p.payload['vector_sha256'] for p in records}==manifest['vectors'][kind]
            denied(lambda:idx.read('other',manifest['index_id'],kind))
        raw=idx.ingestion.source('reader',manifest['extraction_generation'])
        assert hashlib.sha256(raw).hexdigest()==cumulative['source_sha256']
        report=idx.ingestion.report('reader',manifest['extraction_generation'])
        page=next(e for e in report['elements'] if e['element_type']=='page' and e['page']==19)
        image=idx.source('reader',manifest['index_id'],page['element_id'])
        assert hashlib.sha256(image).hexdigest()==page['asset_sha256'];page_image=image
        denied(lambda:idx.source('other',manifest['index_id'],page['element_id']))
        scopes[name]={'counts':counts,'source_and_page19_verified':True,'unauthorized_reads_and_source_denied':True,'same_ids_and_vector_hashes':True,'index_id':manifest['index_id']}
    for number,label in [(4,'fully_revoked_document'),(5,'interrupted_import'),(6,'missing_backend_object')]:
        idx=service(number,initialize=False)
        denied(lambda:idx.read('writer',manifest['index_id'],'text'))
        denied(lambda:idx.ingestion.source('writer',manifest['extraction_generation']))
        scopes[label]={'binary_and_vector_access_denied':True}
    stale=service(3,initialize=False)
    denied(lambda:stale.read('reader',manifest['index_id'],'text'))
    assert len(stale.read('other',manifest['index_id'],'text'))==1457
    scopes['stale_snapshot']={'original_group_a_denied':True,'group_b_at_that_isolated_restore_cutover_preserved':True,'continuous_cross_namespace_acl_sync_claimed':False}
    (folder/'honeywell-page19.png').write_bytes(page_image)
    volumes=disk_usage();(folder/'disk-measurements.json').write_text(json.dumps({'volumes':volumes,'total_measured_volume_bytes':sum(v.get('used_bytes_from_du_kib',0) for v in volumes),'archive_artifact_bytes':record['bytes'],'measurement':'Observed allocated volume content via du -sk after tests; not a storage/RPO/RTO target'},indent=2),encoding='utf-8')
    prototype=ROOT.parent/'lab2/MaintiDoc_SAN'
    imported=[]
    for module in list(sys.modules.values()):
        file=getattr(module,'__file__',None)
        if file:
            try:
                if Path(file).resolve().is_relative_to(prototype.resolve()):imported.append(str(file))
            except (OSError,ValueError):pass
    assert not imported
    source_pdf=ROOT/'data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf'
    assert sha(source_pdf)==cumulative['source_sha256']
    result={'status':'PASS','source_sha256':cumulative['source_sha256'],'source_pages':76,'suites':suites,'scopes':scopes,'backup_manifest_sha256':record['manifest_sha256'],'sampled_resources':json.loads((folder/'cumulative-resource-measurements.json').read_text()),'current_state':{'phase1_ingestion_index_recovery_demonstrated':True,'prototype_present':prototype.is_dir(),'prototype_modules_imported_by_this_demo':imported,'full_rag_vlm_mcp_product_delivered':False,'two_family_final_corpus_certified':False},'human_sprint_approval':'PENDING','human_phase1_approval':'PENDING','phase2':'NOT_OPEN'}
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'status':'PASS','tests':sum(s['tests'] for s in suites.values()),'scopes':list(scopes),'phase1_approval':'PENDING'}))

if __name__=='__main__':main()
