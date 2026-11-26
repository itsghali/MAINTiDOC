"""Real MCP creation/idempotency demo; all approval gestures are TEST_ONLY.

Does not approve a real maintenance request. Tokens stay in memory, never reports.
"""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3

import anyio

from maintidoc.maintenance.client import connect, create_ticket
from maintidoc.maintenance.contracts import MaintenanceError
from maintidoc.maintenance.creation import CreationService, initialize_creation_demo

PAYLOAD = dict(equipment_id='DEMO-E1', title='TEST_ONLY — revue documentaire',
               description='DEMO FICTIF : création simulée pour tester MCP. Aucune intervention réelle.')


async def demonstrate(out):
    database=out/'fictional-creation.sqlite3'
    initialize_creation_demo(database)
    trusted=CreationService(database,'demo-tech')
    preview=trusted.prepare(PAYLOAD)
    assert preview.ticket.model_dump()==PAYLOAD
    # TEST_ONLY: simulated trusted UI approval, not an actual owner's ticket click.
    token=trusted.approve(preview,confirmed=True)
    results=[]
    async def attempt():
        async with connect(database,enable_creation=True) as client:
            results.append(await create_ticket(client,**PAYLOAD,approval_token=token))
    async with anyio.create_task_group() as group:
        group.start_soon(attempt)
        group.start_soon(attempt)
    assert len(results)==2 and sum(not r['replayed'] for r in results)==1
    assert results[0]['ticket']==results[1]['ticket']
    async with connect(database,enable_creation=True) as client:
        tools=[t.model_dump() for t in (await client.list_tools()).tools]
        replay=await create_ticket(client,**PAYLOAD,approval_token=token)
        assert replay['replayed'] and replay['ticket']==results[0]['ticket']
        try:
            await create_ticket(client,**(PAYLOAD|{'title':'altéré'}),approval_token=token)
            raise AssertionError('Altered content accepted')
        except MaintenanceError as exc:
            assert exc.code=='APPROVAL_INVALID'
    # A second draft edited back to the original still invalidates old approval.
    edited_preview=trusted.prepare(PAYLOAD)
    stale=trusted.approve(edited_preview,confirmed=True)
    trusted.edit(edited_preview.draft_id,0,PAYLOAD|{'title':'autre'})
    trusted.edit(edited_preview.draft_id,1,PAYLOAD)
    async with connect(database,enable_creation=True) as client:
        try:
            await create_ticket(client,**PAYLOAD,approval_token=stale)
            raise AssertionError('Stale token accepted')
        except MaintenanceError as exc:
            assert exc.code=='APPROVAL_INVALID'
    # Test epoch invalidation after a permission revoke + restoration.
    pending=trusted.prepare(PAYLOAD)
    revoked=trusted.approve(pending,confirmed=True)
    with closing(sqlite3.connect(database)) as db:
        db.execute("DELETE FROM permissions WHERE user_id='demo-tech' AND equipment_id='DEMO-E1' AND tool='create_ticket'")
        db.execute("INSERT INTO permissions VALUES ('demo-tech','DEMO-E1','create_ticket')")
        db.commit()
    async with connect(database,enable_creation=True) as client:
        try:
            await create_ticket(client,**PAYLOAD,approval_token=revoked)
            raise AssertionError('Restored authority resurrected old token')
        except MaintenanceError as exc:
            assert exc.code=='APPROVAL_INVALID'
    with closing(sqlite3.connect(database)) as db:
        assert db.execute('SELECT COUNT(*) FROM creation_receipts').fetchone()[0]==1
        assert db.execute("SELECT COUNT(*) FROM tickets WHERE ticket_id LIKE 'DEMO-C-%'").fetchone()[0]==1
    summary=dict(status='PASS',timestamp=datetime.now(timezone.utc).isoformat(),transport='real_stdio_subprocess',
                 approval_gestures='TEST_ONLY_SIMULATED_NOT_REAL_HUMAN_APPROVAL',preview=preview.model_dump(),
                 tools=tools,concurrent_results=results,reconnected_replay=replay,
                 altered_content='REFUSED',edit_revert='REFUSED',revoked_restored='REFUSED',
                 created_fictional_tickets=1,created_real_tickets=0,model_calls=0,
                 limitations=['No product UI or real human ticket validation', 'Trusted local launch identity; no HTTP IAM'])
    # Never include any bearer token in the persisted report.
    output=json.dumps(summary,ensure_ascii=False,indent=2)+'\n'
    assert all(secret not in output for secret in (token,stale,revoked))
    (out/'summary.json').write_text(output,encoding='utf-8')
    print('P4-S2 REAL MCP DEMO PASS — TEST_ONLY fictional ticket:',out)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output-root',type=Path,default=Path('data/phase4/s2'))
    args=parser.parse_args()
    out=args.output_root/datetime.now(timezone.utc).strftime('demo-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True,exist_ok=False)
    anyio.run(demonstrate,out)


if __name__=='__main__':main()
