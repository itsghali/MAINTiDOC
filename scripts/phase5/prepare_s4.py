"""Fresh S4 stores; reuse only the existing fictional Keycloak realm."""
import argparse,json,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);a=p.parse_args()
    root=Path(__file__).resolve().parents[2]
    out=root/'data/phase5/s4'/datetime.now(timezone.utc).strftime('real-%Y%m%dT%H%M%S%fZ')
    subprocess.run([sys.executable,str(root/'scripts/phase5/prepare_s3.py'),'--source',str(a.source),'--output',str(out)],check=True)
    config=out/'private/runtime.json';value=json.loads(config.read_text(encoding='utf-8'));value['MAINTIDOC_NETWORK_PROFILE']='local-v1';config.write_text(json.dumps(value,indent=2),encoding='utf-8')
    infra=out/'infrastructure.json';value=json.loads(infra.read_text(encoding='utf-8'));value['sprint']='P5-S4';infra.write_text(json.dumps(value,indent=2),encoding='utf-8')
    print('Fresh S4 configuration:',out)

if __name__=='__main__':main()
