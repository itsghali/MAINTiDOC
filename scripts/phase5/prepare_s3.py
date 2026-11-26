"""Reuse the isolated fictional IdP, create fresh S3 private runtime stores."""
import argparse,json,shutil
from datetime import datetime,timezone
from pathlib import Path
from cryptography.fernet import Fernet
from maintidoc.maintenance.store import initialize_demo

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output',type=Path);args=parser.parse_args()
    root=Path(__file__).resolve().parents[2]
    out=args.output or root/'data/phase5/s3'/datetime.now(timezone.utc).strftime('real-%Y%m%dT%H%M%S%fZ')
    private=out/'private';private.mkdir(parents=True,exist_ok=False)
    def read(p):return json.loads(p.read_text(encoding='utf-8'))
    def write(p,v):
        with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2)
    config=read(args.source/'private/runtime.json')
    for key in ('MAINTIDOC_AUTH_JWKS_FILE','MAINTIDOC_AUTH_AUTHORITY_FILE'):
        source=Path(config[key]);target=private/source.name;shutil.copy2(source,target);config[key]=str(target.resolve())
    authority=Path(config['MAINTIDOC_AUTH_AUTHORITY_FILE']);policy=read(authority)
    policy['revision']+=1
    for row in policy['subjects'].values():row.update(active=True,tokens_valid_after=0)
    authority.write_text(json.dumps(policy,indent=2),encoding='utf-8')
    config['MAINTIDOC_MCP_DATABASE']=str((private/'fictional-maintenance.sqlite3').resolve())
    initialize_demo(Path(config['MAINTIDOC_MCP_DATABASE']))
    config['MAINTIDOC_WEB_SESSION_DB']=str((private/'web.sqlite3').resolve())
    config['MAINTIDOC_WEB_ENCRYPTION_KEY']=Fernet.generate_key().decode()
    config['MAINTIDOC_OBSERVABILITY_MODE']='off'
    write(private/'runtime.json',config)
    shutil.copy2(args.source/'private/credentials.json',private/'credentials.json')
    infrastructure=read(args.source/'infrastructure.json');infrastructure['sprint']='P5-S3'
    infrastructure['idp_reused_from']=str(args.source.resolve());write(out/'infrastructure.json',infrastructure)
    print(out)

if __name__=='__main__':main()
