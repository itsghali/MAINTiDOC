"""Verify inherited worker GPU file lock between real processes, including owner death."""
import argparse
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
import json
import os
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parents[2]

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():raise FileExistsError('Preserve existing evidence')
    runtime=json.loads((ROOT/'data/phase1/s1/environment.json').read_text())
    env=dict(os.environ,PYTHONPATH=runtime['worker_pythonpath'])
    lock=(MODEL_ROOT/'locks/maintidoc-gpu.lock').as_posix()
    code=f"from filelock import FileLock; import time; lock=FileLock({lock!r},timeout=5); lock.acquire(); print('LOCKED',flush=True); time.sleep(25)"
    challenger=f"from filelock import FileLock; lock=FileLock({lock!r},timeout=.2); lock.acquire(); lock.release()"
    owner=subprocess.Popen([runtime['worker_python'],'-u','-c',code],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        assert owner.stdout.readline().strip()=='LOCKED'
        denied=subprocess.run([runtime['worker_python'],'-c',challenger],env=env,capture_output=True,timeout=15)
        assert denied.returncode!=0 and b'Timeout' in denied.stderr
    finally:
        owner.terminate();owner.wait(timeout=10)
    allowed=subprocess.run([runtime['worker_python'],'-c',challenger],env=env,capture_output=True,timeout=15)
    assert allowed.returncode==0
    args.output.write_text(json.dumps({'status':'PASS','lock':lock,'second_process_denied_while_held':True,'acquired_after_owner_termination':True,'models_loaded':False},indent=2))

if __name__=='__main__':main()
