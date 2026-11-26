"""Content-free host inspection of the controlled S4 verification runtime."""
import argparse,hashlib,json,sqlite3
from pathlib import Path
from maintidoc.security.storage import StorageCodec

def inspect(out):
    config=json.loads((out/'private/runtime.json').read_text(encoding='utf-8'));root=out/'private/governance-v3'
    codec=StorageCodec(config['MAINTIDOC_WEB_ENCRYPTION_KEY'])
    secrets=[config[k].encode() for k in ('MAINTIDOC_OIDC_CLIENT_SECRET','MAINTIDOC_WEB_ENCRYPTION_KEY')]
    authority=json.loads(Path(config['MAINTIDOC_AUTH_AUTHORITY_FILE']).read_text(encoding='utf-8'))
    canaries=secrets+[s.encode() for s in authority['subjects']]
    files=[p for p in root.rglob('*') if p.is_file()]
    skipped=0
    for path in files:
        try:raw=path.read_bytes()
        except PermissionError:
            assert path.suffix=='.lock' and path.stat().st_size<=1
            skipped+=1;continue
        assert not any(c in raw for c in canaries)
    with sqlite3.connect(root/'governance.sqlite3') as c:
        jobs=[dict(zip(('id','status','session_id','error','cancelled'),r)) for r in c.execute('SELECT id,status,session_id,error,cancelled FROM jobs ORDER BY rowid')]
        assert all(r[0] is None or r[0].startswith('fernet-v1:') for r in c.execute('SELECT payload FROM jobs'))
        usage=[list(r) for r in c.execute('SELECT kind,window,amount FROM usage ORDER BY kind,window')]
        audit=c.execute('SELECT count(*) FROM audit').fetchone()[0]
    sessions=[]
    with sqlite3.connect(root/'documentary-v3/sessions.sqlite') as c:
        for sid,status,payload in c.execute('SELECT id,status,payload FROM sessions'):
            assert payload is None or payload.startswith('fernet-v1:')
            if payload:
                value=codec.decode(payload)
                flags=[]
                def walk(v):
                    if isinstance(v,dict):
                        for key,item in v.items():
                            if key=='cpu_fallback':flags.append(item)
                            walk(item)
                    elif isinstance(v,list):
                        for item in v:walk(item)
                walk(value.get('execution',{}));assert all(x is False for x in flags)
                sessions.append(dict(id=sid,status=status,seconds=value.get('elapsed_seconds'),budget=value['execution']['budget'],source_count=len(value.get('corpus_sources',[])),cpu_fallback_flags=flags))
            else:sessions.append(dict(id=sid,status=status,payload_present=False))
        assert all(r[0]=='fernet-v1' for r in c.execute('SELECT type FROM checkpoints'))
        assert all('sealed_v1' in json.loads(r[0]) for r in c.execute('SELECT metadata FROM checkpoints'))
    with sqlite3.connect(Path(config['MAINTIDOC_MCP_DATABASE'])) as c:assert c.execute('SELECT count(*) FROM tickets').fetchone()[0]==2
    return dict(status='PASS',jobs=jobs,usage=usage,audit_events=audit,sessions=sessions,scanned_private_files=len(files)-skipped,locked_empty_control_files=skipped,known_runtime_secrets_and_raw_subjects_absent=True,technical_runtime_file_count=sum(p.is_file() for p in (root/'runtime').rglob('*')),http_ticket_creations=0)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--save',required=True);a=p.parse_args()
    target=a.output/a.save
    value=inspect(a.output)
    with target.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2)
    print('S4 private-state inspection PASS:',a.save)
