"""P4-S3 trusted workflow/UI bridge. No token persisted or returned to browser."""
from contextlib import closing
from copy import deepcopy
import os
from pathlib import Path
import sqlite3
from typing import TypedDict

import anyio
from filelock import FileLock, Timeout
from langgraph.graph import StateGraph, START, END

from maintidoc.assistant.budget import charge
from maintidoc.assistant.sessions import SessionStore
from maintidoc.ingestion.model import IngestionError
from .client import connect, read, create_ticket
from .contracts import MaintenanceError, ReadArguments, Ticket
from .creation import CreationService, Preview, CreationResult, initialize_creation_demo


def initialize_workflow_demo(database: Path):
    initialize_creation_demo(database)
    with closing(sqlite3.connect(database)) as db:
        db.execute("INSERT INTO principals VALUES ('local_owner',1)")
        db.execute("INSERT INTO permissions SELECT 'local_owner',equipment_id,tool FROM permissions WHERE user_id='demo-tech'")
        db.execute('''CREATE TABLE workflow_bindings(session_id TEXT PRIMARY KEY,owner TEXT NOT NULL,
            draft_id TEXT UNIQUE NOT NULL,source_receipt TEXT NOT NULL,runtime_stamp TEXT NOT NULL,
            mcp_attempts INTEGER NOT NULL DEFAULT 0 CHECK(mcp_attempts BETWEEN 0 AND 1))''')
        db.commit()


def grouped_public_code(error):
    """SDK task groups may wrap a tool refusal; never expose mixed/raw errors."""
    if isinstance(error,ExceptionGroup):
        codes={grouped_public_code(child) for child in error.exceptions}
        return codes.pop() if len(codes)==1 else None
    known={'ACCESS_DENIED','APPROVAL_EXPIRED','APPROVAL_INVALID','APPROVAL_REQUIRED',
           'CONSISTENCY_FAILED','DATA_LIMIT_EXCEEDED','DRAFT_CONFLICT','DRAFT_NOT_FOUND',
           'EQUIPMENT_NOT_FOUND','INVALID_ARGUMENTS','MAINTENANCE_UNAVAILABLE',
           'MCP_INVALID_RESPONSE','MCP_RESPONSE_MISMATCH','MCP_TOOL_ERROR','RESOURCE_LIMIT',
           'STORAGE_INVALID','STORAGE_UNAVAILABLE','TOOL_NOT_AVAILABLE','UNVERIFIED_RESPONSE'}
    if isinstance(error,(MaintenanceError,IngestionError)) and isinstance(error.code,str) and error.code in known:
        return error.code
    return None


def safe_call(function):
    try:return function()
    except MaintenanceError as exc:raise IngestionError(exc.code) from None
    except IngestionError:raise
    except Exception as error:
        code=grouped_public_code(error) if isinstance(error,ExceptionGroup) else None
        raise IngestionError(code or 'MAINTENANCE_UNAVAILABLE') from None


class Bridge:
    def __init__(self,database,user_id):
        self.database=Path(database).resolve();self.user_id=user_id
        self.service=CreationService(self.database,user_id)
        self.epoch=None;self.tickets=[]

    def check_access(self,equipment_id,expected_epoch=None):
        def check():
            ReadArguments(equipment_id=equipment_id)
            with self.service.transaction() as db:
                active=db.execute('SELECT active FROM principals WHERE user_id=?',(self.user_id,)).fetchone()
                if active is None or active['active']!=1:raise MaintenanceError('ACCESS_DENIED')
                for tool in ('get_equipment_history','get_open_tickets'):
                    if db.execute('SELECT 1 FROM permissions WHERE user_id=? AND equipment_id=? AND tool=?',
                                  (self.user_id,equipment_id,tool)).fetchone() is None:raise MaintenanceError('ACCESS_DENIED')
                if db.execute('SELECT 1 FROM equipment WHERE equipment_id=?',(equipment_id,)).fetchone() is None:
                    raise MaintenanceError('EQUIPMENT_NOT_FOUND')
                epoch=db.execute('SELECT authority_epoch FROM approval_policy').fetchone()[0]
                if expected_epoch is not None and epoch!=expected_epoch:raise MaintenanceError('ACCESS_DENIED')
                return epoch
        return safe_call(check)

    def history(self,request):
        async def fetch():
            async with connect(self.database,self.user_id) as client:
                history=await read(client,'get_equipment_history',request.equipment_id)
                charge('mcp','get_open_tickets')
                tickets=await read(client,'get_open_tickets',request.equipment_id)
                return history,tickets
        epoch=self.check_access(request.equipment_id)
        history,tickets=safe_call(lambda:anyio.run(fetch))
        self.check_access(request.equipment_id,epoch)
        self.epoch=epoch;self.tickets=tickets['tickets']
        return dict(equipment_id=history['equipment_id'],records=history['records'])


def configured_bridge(app):
    path=os.environ.get('MAINTIDOC_MCP_DATABASE')
    return Bridge(Path(path) if path else app.ROOT/'data/phase4/local/service.sqlite3',app.SUBJECT)


class FinalState(TypedDict,total=False):
    approved: bool
    receipt: dict


class WorkflowService:
    """All inputs except session ID/displayed preview come from trusted host code."""
    def __init__(self,bridge,loader,runtime_stamp):
        self.bridge=bridge;self.service=bridge.service
        self.loader=loader;self.runtime_stamp=runtime_stamp

    def lock(self,session_id):
        SessionStore.valid(session_id)
        directory=self.bridge.database.parent/'workflow-locks';directory.mkdir(exist_ok=True)
        return FileLock(directory/(session_id+'.lock'),timeout=0,thread_local=False)

    def source(self,session_id):
        result=self.loader(session_id)
        state=result.get('orchestration',{})
        if (state.get('session_id')!=session_id or state.get('history_mode')!='REAL_MCP_DEMO'
            or state.get('maintenance_user')!=self.bridge.user_id
            or state.get('status')!='awaiting_approval' or not state.get('ticket_draft')
            or result['answer']['decision']!='answer' or not result['answer']['claims']
            or result['execution']['budget']['mcp']!=2):raise IngestionError('UNVERIFIED_RESPONSE')
        self.bridge.check_access(result['request']['equipment_id'],state['maintenance_epoch'])
        return result

    def binding(self,session_id):
        result=self.source(session_id)
        with self.service.transaction() as db:
            row=db.execute('SELECT * FROM workflow_bindings WHERE session_id=? AND owner=?',
                           (session_id,self.bridge.user_id)).fetchone()
            if row is None:
                return result,None
            if row['source_receipt']!=result['verification']['sha256'] or row['runtime_stamp']!=self.runtime_stamp:
                raise IngestionError('CONSISTENCY_FAILED')
            return result,dict(row)

    def ensure(self,session_id):
        result,row=self.binding(session_id)
        if row is None:
            preview=self.service.prepare(result['orchestration']['ticket_draft'])
            self.source(session_id)
            with self.service.transaction() as db:
                db.execute('INSERT INTO workflow_bindings VALUES (?,?,?,?,?,0)',
                           (session_id,self.bridge.user_id,preview.draft_id,result['verification']['sha256'],self.runtime_stamp))
            _,row=self.binding(session_id)
        return row

    def completed(self,row):
        with self.service.transaction() as db:
            draft=self.service.draft(db,row['draft_id'])
            receipt=db.execute('SELECT * FROM creation_receipts WHERE idempotency_key=?',(row['draft_id'],)).fetchone()
            if receipt is None:return None
            preview=self.service._preview(db,draft)
            if receipt['owner']!=self.bridge.user_id or receipt['content_sha']!=preview.content_sha256 or draft['status']!='created':
                raise MaintenanceError('STORAGE_INVALID')
            ticket=db.execute('SELECT * FROM tickets WHERE ticket_id=?',(receipt['ticket_id'],)).fetchone()
            if ticket is None or any(ticket[k]!=v for k,v in preview.ticket.model_dump().items()):
                raise MaintenanceError('STORAGE_INVALID')
            return CreationResult(equipment_id=ticket['equipment_id'],
                ticket=Ticket(**{k:ticket[k] for k in ('ticket_id','title','description','status')}),replayed=True).model_dump()

    def view(self,session_id):
        def operation():
            with self.lock(session_id):
                row=self.ensure(session_id)
                preview=self.service.preview(row['draft_id'])
                receipt=self.completed(row)
                self.source(session_id)
                return dict(preview=preview.model_dump(),receipt=receipt,mcp_calls=2+row['mcp_attempts'],
                            uncertain=bool(row['mcp_attempts'] and not receipt))
        return safe_call(operation)

    def edit(self,session_id,displayed,payload):
        def operation():
            with self.lock(session_id):
                row=self.ensure(session_id)
                if row['mcp_attempts']:raise MaintenanceError('DRAFT_CONFLICT')
                expected=Preview.model_validate(displayed)
                current=self.service.preview(row['draft_id'])
                if expected!=current:raise MaintenanceError('DRAFT_CONFLICT')
                if payload.get('equipment_id')!=current.ticket.equipment_id:raise MaintenanceError('INVALID_ARGUMENTS')
                self.service.edit(row['draft_id'],current.revision,payload)
                self.source(session_id)
        safe_call(operation)
        return self.view(session_id)

    def approve_and_create(self,session_id,displayed,*,confirmed):
        def operation():
            with self.lock(session_id):
                row=self.ensure(session_id)
                current=self.service.preview(row['draft_id'])
                if Preview.model_validate(displayed)!=current:raise MaintenanceError('DRAFT_CONFLICT')
                receipt=self.completed(row)
                if receipt is not None:return receipt
                if confirmed is not True:raise MaintenanceError('APPROVAL_REQUIRED')
                if row['mcp_attempts']:raise MaintenanceError('RESOURCE_LIMIT')
                token=None  # Local closure only: never a LangGraph state/checkpoint value.
                def approve(state):
                    nonlocal token
                    self.source(session_id)
                    token=self.service.approve(current,confirmed=True)
                    return dict(approved=True)
                def create(state):
                    if not state.get('approved'):raise MaintenanceError('APPROVAL_REQUIRED')
                    self.source(session_id)
                    with self.service.transaction() as db:
                        updated=db.execute('UPDATE workflow_bindings SET mcp_attempts=1 WHERE session_id=? AND owner=? AND mcp_attempts=0',
                                           (session_id,self.bridge.user_id)).rowcount
                        if updated!=1:raise MaintenanceError('RESOURCE_LIMIT')
                    async def effect():
                        async with connect(self.bridge.database,self.bridge.user_id,enable_creation=True) as client:
                            return await create_ticket(client,**current.ticket.model_dump(),approval_token=token)
                    receipt=anyio.run(effect)
                    self.source(session_id)
                    return dict(receipt=receipt)
                graph=StateGraph(FinalState)
                graph.add_node('approbation_humaine_exacte',approve);graph.add_node('creation_mcp',create)
                graph.add_edge(START,'approbation_humaine_exacte');graph.add_edge('approbation_humaine_exacte','creation_mcp')
                graph.add_edge('creation_mcp',END)
                try:return graph.compile().invoke({},config={'callbacks':[]})['receipt']
                finally:token=None
        return safe_call(operation)


def application():
    import assistant_service as app
    from maintidoc.assistant.live_workflow import load_session,runtime_stamp
    return WorkflowService(configured_bridge(app),lambda sid:load_session(None,sid),runtime_stamp(app))


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='Initialiser une NOUVELLE base de maintenance S3 fictive')
    parser.add_argument('--database',type=Path,required=True)
    args=parser.parse_args()
    initialize_workflow_demo(args.database)
    print('Base de maintenance S3 fictive initialisée :',args.database)
