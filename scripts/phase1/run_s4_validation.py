"""Run isolated, frozen S4 + S2 + S3 checks with sampled RAM/GPU measurements."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
import psutil
from s4_runtime import IPAM,ROOT,configure_regression,spec


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def execute(command,logfile,environment,metrics):
    with logfile.open('xb') as output:
        process=subprocess.Popen(command,cwd=ROOT,env=environment,stdout=output,stderr=subprocess.STDOUT)
        handle=psutil.Process(process.pid);started=time.monotonic()
        while process.poll() is None:
            rss=0
            try:
                for p in [handle]+handle.children(recursive=True):
                    try:rss+=p.memory_info().rss
                    except (psutil.NoSuchProcess,psutil.AccessDenied):pass
            except psutil.NoSuchProcess:pass
            metrics['max_sampled_python_tree_rss_bytes']=max(metrics['max_sampled_python_tree_rss_bytes'],rss)
            try:
                gpu=subprocess.run(['nvidia-smi','--query-gpu=memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=8)
                if gpu.returncode==0:
                    metrics['max_sampled_total_gpu_memory_mib']=max(metrics['max_sampled_total_gpu_memory_mib'],int(gpu.stdout.splitlines()[0].strip()))
                else:metrics['gpu_sampling_errors']+=1
            except (OSError,ValueError,subprocess.TimeoutExpired):metrics['gpu_sampling_errors']+=1
            metrics['samples']+=1
            time.sleep(2)
    return {'exit_code':process.returncode,'seconds':time.monotonic()-started,'log':str(logfile)}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--run-id',required=True);parser.add_argument('--s4-only',action='store_true');parser.add_argument('--resume-after-s4',action='store_true');args=parser.parse_args()
    if not args.run_id.isalnum():raise ValueError('Use an alphanumeric run ID')
    folder=args.output.resolve()
    if args.resume_after_s4 and args.s4_only:raise ValueError('Resume completes the cumulative regression')
    if args.resume_after_s4:
        previous=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
        status=json.loads((folder/'run-status.json').read_text(encoding='utf-8'))
        primary=status['suites']['s4'];suite=next(ET.parse(folder/'tests.xml').getroot().iter('testsuite'))
        assert primary['exit_code']==0 and int(suite.attrib['tests'])==22
        assert all(int(suite.attrib[k])==0 for k in ('failures','errors','skipped'))
        assert sha(folder/'tests.xml')==primary['junit_sha256']
        assert previous['run_id']==args.run_id
        # This launcher revision only adds the missing contract suite and continuation.
        # Runtime code and every previously executed test must remain byte-identical.
        allowed='scripts/phase1/run_s4_validation.py'
        assert all(sha(ROOT/p)==value for p,value in previous['code'].items() if p!=allowed)
        actual_src={str(p.relative_to(ROOT)).replace('\\','/') for p in (ROOT/'src/maintidoc').rglob('*.py')}
        assert actual_src=={p for p in previous['code'] if p.startswith('src/')}
        if (folder/'cumulative-manifest.json').exists():raise FileExistsError('Preserve cumulative evidence; no overwrite')
    else:folder.mkdir(parents=True,exist_ok=False)
    os.environ['MAINTIDOC_S4_RUN']=args.run_id;configure_regression(0)
    env=dict(os.environ,PYTHONPATH=str(ROOT/'src'),PYTHONUNBUFFERED='1',PYTHONIOENCODING='utf-8',MAINTIDOC_S4_OUTPUT=str(folder))
    files=list((ROOT/'src/maintidoc').rglob('*.py'))+list((ROOT/'tests').glob('*.py'))+list((ROOT/'scripts/phase1').glob('*.py'))+[ROOT/'pyproject.toml',ROOT/'docker/s4.yaml']
    if env.get('MAINTIDOC_S4_SUBNET_POOL'):files.append(IPAM)
    frozen={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in files}
    manifest_name='cumulative-manifest.json' if args.resume_after_s4 else 'manifest.json'
    (folder/manifest_name).write_text(json.dumps({'parent_manifest_sha256':sha(folder/'manifest.json') if args.resume_after_s4 else None,'prior_22_s4_checks_preserved':args.resume_after_s4,'code':frozen,'source_sha256':sha(ROOT/'data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf'),'run_id':args.run_id,'project':spec(0)['project'],'scope':'Real Honeywell only; native/scan/mixed views retain exact source provenance; no synthetic manuals. Frozen code, live CUDA, real isolated stores.'},indent=2),encoding='utf-8')
    metrics={'samples':0,'max_sampled_python_tree_rss_bytes':0,'max_sampled_total_gpu_memory_mib':0,'gpu_sampling_errors':0,'measurement_scope':'Sampled process-tree RSS, not guaranteed instantaneous peak; total GPU includes desktop/other processes. Per-model CUDA allocator peaks retained separately in test manifests.'}
    if args.resume_after_s4:metrics=json.loads((folder/'resource-measurements.json').read_text(encoding='utf-8'))
    suites=[] if args.resume_after_s4 else [('s4','tests/test_s4_honeywell.py')]
    suites += [('contracts','tests/test_s4_contracts.py')]
    if not args.s4_only:suites += [('regression-s2','tests/test_s2_honeywell.py'),('regression-s3','tests/test_s3_honeywell.py')]
    results={'s4':primary} if args.resume_after_s4 else {}
    for label,test in suites:
        out=folder if label=='s4' else folder/label
        out.mkdir(exist_ok=True)
        env['MAINTIDOC_S2_OUTPUT']=str(out)
        command=[sys.executable,'-m','pytest',test,'-vv','--tb=short','--junitxml='+str(out/'tests.xml')]
        if args.s4_only:command+=['--maxfail=1']
        result=execute(command,folder/(label+'.log'),env,metrics)
        if (out/'tests.xml').exists():
            result['junit']=next(ET.parse(out/'tests.xml').getroot().iter('testsuite')).attrib
            result['junit_sha256']=sha(out/'tests.xml')
        results[label]=result
        (folder/('cumulative-resource-measurements.json' if args.resume_after_s4 else 'resource-measurements.json')).write_text(json.dumps(metrics,indent=2),encoding='utf-8')
        if any(sha(ROOT/p)!=value for p,value in frozen.items()):raise RuntimeError('Code changed during validation; preserve the mixed run and use a fresh run')
        (folder/('cumulative-status.json' if args.resume_after_s4 else 'run-status.json')).write_text(json.dumps({'suites':results,'human_sprint_approval':'PENDING','human_phase1_approval':'PENDING'},indent=2),encoding='utf-8')
        if result['exit_code']:return result['exit_code']
    print(json.dumps({'status':'PASS','suites':{name:data.get('junit',{}) for name,data in results.items()},'resource_measurements':metrics}))
    return 0

if __name__=='__main__':sys.exit(main())
