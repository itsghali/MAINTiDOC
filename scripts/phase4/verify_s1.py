"""Repeatable real stdio demonstration; every invocation uses a new evidence folder."""
import argparse
import hashlib
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import anyio

from maintidoc.maintenance.client import connect, read
from maintidoc.maintenance.store import initialize_demo


def code(result):
    assert result.is_error
    return json.loads(result.content[0].text)['error']['code']


async def demonstrate(out: Path):
    database = out / 'fictional-maintenance.sqlite3'
    initialize_demo(database)
    before = hashlib.sha256(database.read_bytes()).hexdigest()
    async with connect(database) as client:
        info = client.server_info.model_dump()
        protocol = client.protocol_version
        tools = [t.model_dump() for t in (await client.list_tools()).tools]
        assert {t['name'] for t in tools} == {'get_equipment_history', 'get_open_tickets'}
        history = await read(client, 'get_equipment_history', 'DEMO-E1')
        tickets = await read(client, 'get_open_tickets', 'DEMO-E1')
        empty = await read(client, 'get_equipment_history', 'DEMO-EMPTY')
        unavailable = code(await client.call_tool('create_ticket', dict(equipment_id='DEMO-E1', title='forged', description='forged', approval_token='forged')))
        assert history['records'] and len(tickets['tickets']) == 1 and not empty['records']
        assert unavailable == 'TOOL_NOT_AVAILABLE'
        assert hashlib.sha256(database.read_bytes()).hexdigest() == before
        # An explicit administrator change proves a running server rereads rights.
        with closing(sqlite3.connect(database)) as db:
            db.execute("DELETE FROM permissions WHERE user_id='demo-tech' AND tool='get_equipment_history'")
            db.commit()
        revoked = code(await client.call_tool('get_equipment_history', {'equipment_id': 'DEMO-E1'}))
        assert revoked == 'ACCESS_DENIED'
    async with connect(database, 'demo-denied') as client:
        denied = code(await client.call_tool('get_open_tickets', {'equipment_id': 'DEMO-E1'}))
        assert denied == 'ACCESS_DENIED'
    async with connect(out / 'absent.sqlite3') as client:
        missing = code(await client.call_tool('get_equipment_history', {'equipment_id': 'DEMO-E1'}))
        assert missing == 'STORAGE_UNAVAILABLE'
    summary = dict(status='PASS', timestamp=datetime.now(timezone.utc).isoformat(), transport='real_stdio_subprocess',
                   server=info, protocol=protocol, tools=tools, history=history, open_tickets=tickets, empty_history=empty,
                   denied=denied, revoked_in_live_server=revoked, unavailable_storage=missing, create_refused=unavailable,
                   read_only_sha256=before, data='DEMO_FICTIONAL', model_calls=0, created_tickets=0,
                   limitations=['Trusted local launch identity, not HTTP authentication', 'No graph/UI integration or ticket creation in S1'])
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print('P4-S1 REAL STDIO DEMO PASS:', out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-root', type=Path, default=Path('data/phase4/s1'))
    args = parser.parse_args()
    out = args.output_root / datetime.now(timezone.utc).strftime('demo-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True, exist_ok=False)
    anyio.run(demonstrate, out)


if __name__ == '__main__':
    main()
