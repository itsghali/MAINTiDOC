"""Explicit fictional registrations grounded in the existing authorized manuals."""
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path
import sqlite3

import anyio
import pytest
from streamlit.testing.v1 import AppTest

from maintidoc.maintenance.catalogue import DEMO_ENTRIES,list_catalogue,register_catalogue
from maintidoc.maintenance.contracts import MaintenanceError
from maintidoc.maintenance.creation import CreationService
from maintidoc.maintenance.client import connect,read,create_ticket
from maintidoc.maintenance.workflow import initialize_workflow_demo
from test_mcp_workflow import world,maintenance,query

ROOT=Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.requires_local_assets(kind="manuals")


@pytest.fixture
def originals():
    catalogue=json.loads((ROOT/'data/benchmarks/maintenance/catalogue.json').read_text(encoding='utf-8'))
    required={item['source_sha256'] for item in DEMO_ENTRIES}
    result={doc['sha256']:(ROOT/doc['path']).read_bytes() for doc in catalogue['documents'] if doc['sha256'] in required}
    assert set(result)==required
    return result


@pytest.fixture
def database(tmp_path):
    path=tmp_path/'catalogue.sqlite3';initialize_workflow_demo(path)
    return path


def existing_records(path):
    with closing(sqlite3.connect(path)) as db:
        return [db.execute('SELECT * FROM '+table+' ORDER BY 1').fetchall() for table in ('history','tickets')]


def test_five_named_entries_verified_against_real_manuals_and_real_mcp_reads(database,originals):
    before=existing_records(database)
    result=register_catalogue(database,'local_owner',DEMO_ENTRIES,originals)
    assert len(result['added'])==5 and existing_records(database)==before
    entries=list_catalogue(database,'local_owner')
    assert len(entries)==5 and {e['equipment_id'] for e in entries}=={e['equipment_id'] for e in DEMO_ENTRIES}
    gas=next(e for e in entries if e['equipment_id']=='DEMO-GAZ-001')
    assert gas['product_reference']=='Searchline Excel' and gas['source_page']==1 and gas['demo_fictional']
    async def scenario():
        async with connect(database,'local_owner') as client:
            assert (await read(client,'get_equipment_history','DEMO-GAZ-001'))['records']==[]
            assert (await read(client,'get_open_tickets','DEMO-GAZ-001'))['tickets']==[]
    anyio.run(scenario)


def test_idempotent_registration_never_regrants_revoked_rights(database,originals):
    first=register_catalogue(database,'local_owner',DEMO_ENTRIES,originals)
    again=register_catalogue(database,'local_owner',DEMO_ENTRIES,originals)
    assert again['added']==[] and len(again['unchanged'])==5
    assert again['authority_epoch']==first['authority_epoch']
    with closing(sqlite3.connect(database)) as db:
        db.execute("DELETE FROM permissions WHERE user_id='local_owner' AND equipment_id='DEMO-GAZ-001' AND tool='get_open_tickets'")
        db.commit()
    register_catalogue(database,'local_owner',DEMO_ENTRIES,originals)
    assert 'DEMO-GAZ-001' not in {e['equipment_id'] for e in list_catalogue(database,'local_owner')}


def test_conflict_rolls_back_registration_and_preserves_legacy_data(database,originals):
    before=existing_records(database)
    entries=[deepcopy(DEMO_ENTRIES[0]),deepcopy(DEMO_ENTRIES[1])]
    entries[1]['equipment_id']='DEMO-E1'
    with pytest.raises(MaintenanceError,match='CATALOGUE_CONFLICT'):
        register_catalogue(database,'local_owner',entries,originals)
    assert existing_records(database)==before
    assert {e['equipment_id'] for e in list_catalogue(database,'local_owner')}=={'DEMO-E1','DEMO-EMPTY'}


@pytest.mark.parametrize('change,code',[
    ({'source_page':500},'CATALOGUE_SOURCE_MISMATCH'),
    ({'product_reference':'TEST_ONLY_ABSENT_REFERENCE'},'CATALOGUE_SOURCE_MISMATCH'),
    ({'source_sha256':'0'*64},'CATALOGUE_SOURCE_UNAVAILABLE'),
])
def test_missing_or_unsupported_source_never_registers_equipment(database,originals,change,code):
    entry=DEMO_ENTRIES[0]|change
    with pytest.raises(MaintenanceError,match=code):register_catalogue(database,'local_owner',[entry],originals)
    assert {e['equipment_id'] for e in list_catalogue(database,'local_owner')}=={'DEMO-E1','DEMO-EMPTY'}


def test_listing_respects_identity_and_never_grants_other_users(database,originals):
    register_catalogue(database,'local_owner',DEMO_ENTRIES,originals)
    assert list_catalogue(database,'demo-denied')==[]
    assert list_catalogue(database,'demo-tech')==[]
    with pytest.raises(MaintenanceError,match='ACCESS_DENIED'):list_catalogue(database,'demo-disabled')
    with pytest.raises(MaintenanceError,match='ACCESS_DENIED'):list_catalogue(database,'unknown-user')


def test_catalogue_selection_populates_identifier_and_resets_confirmation(database,originals,monkeypatch):
    register_catalogue(database,'local_owner',DEMO_ENTRIES,originals)
    monkeypatch.setenv('MAINTIDOC_MCP_DATABASE',str(database))
    at=AppTest.from_string("import streamlit as st\nfrom maintenance_ui import request_options\nst.session_state['options']=request_options()",default_timeout=30).run()
    at.checkbox(key='mcp_maintenance_enabled').check().run()
    options=at.selectbox(key='mcp_catalogue_choice').options
    assert any('Détecteur de gaz' in text and 'DEMO-GAZ-001' in text for text in options)
    at.selectbox(key='mcp_catalogue_choice').set_value('DEMO-GAZ-001').run()
    assert not at.exception and at.text_input(key='mcp_equipment').value=='DEMO-GAZ-001'
    assert not at.checkbox(key='mcp_equipment_confirmed').value
    at.checkbox(key='mcp_equipment_confirmed').check().run()
    at.selectbox(key='mcp_catalogue_choice').set_value('DEMO-MASQUE-7600').run()
    assert not at.exception and at.text_input(key='mcp_equipment').value=='DEMO-MASQUE-7600'
    assert not at.checkbox(key='mcp_equipment_confirmed').value


def test_selected_equipment_does_not_restrict_global_documentary_search(maintenance,originals):
    m=maintenance;register_catalogue(m['path'],'local_owner',DEMO_ENTRIES,originals)
    result=query(m,equipment='DEMO-GAZ-001')
    assert result['request']['equipment_id']=='DEMO-GAZ-001'
    assert result['orchestration']['history']['records']==[] and result['orchestration']['open_tickets']==[]
    assert len([e for e in m['world'].events if e.startswith('search:')])==2
    assert result['execution']['budget']['mcp']==2
    assert result['orchestration']['ticket_draft']['equipment_id']=='DEMO-GAZ-001'


def test_exact_approved_ticket_on_new_equipment_is_still_idempotent(database,originals):
    register_catalogue(database,'local_owner',DEMO_ENTRIES,originals)
    service=CreationService(database,'local_owner')
    payload=dict(equipment_id='DEMO-GAZ-001',title='TEST_ONLY revue documentaire',description='Ticket fictif du catalogue lié au modèle.')
    preview=service.prepare(payload);token=service.approve(preview,confirmed=True)
    async def scenario():
        async with connect(database,'local_owner',enable_creation=True) as client:
            first=await create_ticket(client,**payload,approval_token=token)
            second=await create_ticket(client,**payload,approval_token=token)
            assert first['ticket']==second['ticket'] and second['replayed']
    anyio.run(scenario)
