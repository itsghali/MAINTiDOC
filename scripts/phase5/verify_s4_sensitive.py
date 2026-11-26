"""Exact-token binding between distinct trusted MCP principals, TEST_ONLY."""
import argparse,json,sqlite3
from pathlib import Path
import anyio
from maintidoc.maintenance.creation import CreationService,initialize_creation_demo
from maintidoc.maintenance.client import connect,create_ticket
from maintidoc.maintenance.contracts import MaintenanceError

async def verify(out):
    private=out/'private';config=json.loads((private/'runtime.json').read_text(encoding='utf-8'))
    authority=json.loads(Path(config['MAINTIDOC_AUTH_AUTHORITY_FILE']).read_text(encoding='utf-8'))
    names=[v['maintenance_user'] for v in authority['subjects'].values()]
    assert len(names)==len(set(names))==2
    first,second=names;database=private/'sensitive-binding.sqlite3';initialize_creation_demo(database)
    with sqlite3.connect(database) as conn:
        for tool in ('get_equipment_history','get_open_tickets','create_ticket'):
            conn.execute('INSERT OR IGNORE INTO permissions VALUES (?,?,?)',(second,'DEMO-E1',tool))
    payload=dict(equipment_id='DEMO-E1',title='TEST_ONLY — liaison de principal',description='DEMO FICTIF : aucun équipement piloté.')
    service=CreationService(database,first);preview=service.prepare(payload);token=service.approve(preview,confirmed=True)
    checks=[]
    async def refused(user,values,secret,codes):
        async with connect(database,user,enable_creation=True) as client:
            try:await create_ticket(client,**values,approval_token=secret)
            except MaintenanceError as exc:assert exc.code in codes
            else:raise AssertionError('Sensitive call unexpectedly accepted')
    await refused(second,payload,token,{'APPROVAL_INVALID'});checks.append('foreign_principal_with_permissions_cannot_use_owner_token')
    await refused(first,payload|{'title':'altération'},token,{'APPROVAL_INVALID'});checks.append('exact_content_binding')
    other=CreationService(database,second);other_preview=other.prepare(payload);other_token=other.approve(other_preview,confirmed=True)
    with sqlite3.connect(database) as conn:conn.execute('UPDATE principals SET active=0 WHERE user_id=?',(second,))
    await refused(second,payload,other_token,{'ACCESS_DENIED'});checks.append('revoked_principal_refused')
    with sqlite3.connect(database) as conn:conn.execute('UPDATE principals SET active=1 WHERE user_id=?',(second,))
    await refused(second,payload,other_token,{'APPROVAL_INVALID'});checks.append('restoration_does_not_resurrect_token')
    with sqlite3.connect(database) as conn:assert conn.execute('SELECT count(*) FROM creation_receipts').fetchone()[0]==0
    result=dict(status='PASS',checks=checks,approval_gestures='AUTOMATED_TEST_ONLY_NOT_REAL_HUMAN_APPROVAL',identity_binding='UNIQUE_HOST_AUTHORITY_MAP_TO_STDIO_PRINCIPAL_NOT_HTTP_CREATION',created_fictional_tickets=0,created_real_tickets=0)
    raw=json.dumps(result,indent=2);assert token not in raw and other_token not in raw
    with (out/'sensitive-binding-review.json').open('x') as f:f.write(raw)
    print('Real stdio principal/content/revocation binding PASS:',len(checks))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);a=p.parse_args();anyio.run(verify,a.output)
