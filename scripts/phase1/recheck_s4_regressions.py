"""Correct one preserved Qdrant readiness case, then complete S3 regression.

Runtime/configuration and all previously passing test bodies must be unchanged.
Original failing JUnit is retained; it is never overwritten or labelled all-green.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from run_s4_validation import execute,sha
from s4_runtime import ROOT,configure_regression,start


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--evidence-dir',type=Path,required=True);args=parser.parse_args()
    folder=args.evidence_dir.resolve();previous=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    allowed={'tests/test_s2_honeywell.py','scripts/phase1/demo_s4_honeywell.py'}
    assert all(sha(ROOT/path)==value for path,value in previous['code'].items() if path not in allowed)
    actual_src={str(p.relative_to(ROOT)).replace('\\','/') for p in (ROOT/'src/maintidoc').rglob('*.py')}
    assert actual_src=={p for p in previous['code'] if p.startswith('src/')}
    suites={}
    for label,relative,expected in [('s4','tests.xml',22),('contracts','contracts/tests.xml',18)]:
        path=folder/relative;suite=next(ET.parse(path).getroot().iter('testsuite'))
        assert int(suite.attrib['tests'])==expected and all(int(suite.attrib[k])==0 for k in ['failures','errors','skipped'])
        suites[label]={'junit':suite.attrib,'junit_sha256':sha(path),'exit_code':0}
    failed=ET.parse(folder/'regression-s2/tests.xml').getroot()
    assert [c.attrib['name'] for c in failed.iter('testcase') if c.find('failure') is not None]==['test_real_qdrant_outage_fails_closed']
    lineage=json.loads((folder/'readiness-correction-lineage-final.json').read_text())
    assert lineage['other_19_test_cases_unchanged'] and not lineage['runtime_application_modified']
    assert lineage['before_test_file_sha256']==previous['code']['tests/test_s2_honeywell.py']
    assert lineage['after_test_file_sha256']==sha(ROOT/'tests/test_s2_honeywell.py')
    output=folder/'cumulative-manifest.json'
    if output.exists():raise FileExistsError('Keep existing cumulative evidence')
    files=list((ROOT/'src/maintidoc').rglob('*.py'))+list((ROOT/'tests').glob('*.py'))+list((ROOT/'scripts/phase1').glob('*.py'))+[ROOT/'pyproject.toml',ROOT/'docker/s4.yaml']
    frozen={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in files}
    manifest=dict(previous,code=frozen,parent_manifest_sha256=sha(folder/'manifest.json'),declared_nonruntime_changes=sorted(allowed),runtime_and_configuration_unchanged=True,original_failed_s2_junit_sha256=sha(folder/'regression-s2/tests.xml'))
    output.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    os.environ['MAINTIDOC_S4_RUN']=previous['run_id'];configure_regression(0);start(0)
    env=dict(os.environ,PYTHONPATH=str(ROOT/'src'),PYTHONUNBUFFERED='1',PYTHONIOENCODING='utf-8',MAINTIDOC_S4_OUTPUT=str(folder))
    metrics=json.loads((folder/'resource-measurements.json').read_text(encoding='utf-8'))
    metrics['scope_note']='Includes initial S4/contracts/S2 attempt plus corrective readiness and S3; all runtime code/config unchanged, first failed JUnit retained'
    for label,test,expected in [('regression-s2-recheck02','tests/test_s4_qdrant_readiness.py',1),('regression-s3','tests/test_s3_honeywell.py',16)]:
        out=folder/label;out.mkdir(exist_ok=False);env['MAINTIDOC_S2_OUTPUT']=str(out);env['MAINTIDOC_READINESS_CASE_DIR']=label
        command=[sys.executable,'-m','pytest',test,'-vv','--tb=short','--junitxml='+str(out/'tests.xml')]
        result=execute(command,folder/(label+'.log'),env,metrics)
        if (out/'tests.xml').exists():
            suite=next(ET.parse(out/'tests.xml').getroot().iter('testsuite'));result['junit']=suite.attrib;result['junit_sha256']=sha(out/'tests.xml')
        suites[label]=result
        assert all(sha(ROOT/p)==value for p,value in frozen.items())
        (folder/'cumulative-resource-measurements.json').write_text(json.dumps(metrics,indent=2),encoding='utf-8')
        (folder/'cumulative-status.json').write_text(json.dumps({'suites':suites,'s2_effective_cases':20,'s2_original_passed':19,'s2_original_failure_retained':'regression-s2/tests.xml','corrected_case':'test_real_qdrant_outage_fails_closed','human_sprint_approval':'PENDING','human_phase1_approval':'PENDING'},indent=2),encoding='utf-8')
        if result['exit_code']:return result['exit_code']
        assert int(suite.attrib['tests'])==expected and all(int(suite.attrib[k])==0 for k in ['failures','errors','skipped'])
    print('PASS: 22 S4 +18 contracts +19 unchanged S2 cases +1 corrected actual outage +16 S3; original failure retained')
    return 0

if __name__=='__main__':sys.exit(main())
