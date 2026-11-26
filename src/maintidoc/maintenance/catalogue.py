"""Explicit fictional catalogue, document provenance and permission-filtered UI list.

Registration is a trusted local administrative operation, never an MCP tool.
Product references come from PDFs; DEMO IDs do not identify physical assets.
"""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
from typing import Annotated, Literal

from pydantic import Field, ValidationError

from .contracts import EquipmentId, MaintenanceError, StrictModel
from .creation import CreationService


class CatalogueEntry(StrictModel):
    equipment_id: EquipmentId
    label: Annotated[str, Field(min_length=1,max_length=250)]
    product_reference: Annotated[str, Field(min_length=1,max_length=100)]
    source_sha256: Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
    source_page: Annotated[int, Field(ge=1,le=500)]
    id_origin: Literal['local_demo','illustrative_pdf_example']
    demo_fictional: Literal[True] = True


HONEYWELL='eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391'
SEARCHLINE='33a6a2999c1d8b0b61dc257675472da4573118c40ad3fc8ad1e95f4757435f94'
SAN='caec09fa5cadf68924ac1c75194498aaa9329d8c5e5cf1071939b3b50002b3f9'
DEMO_ENTRIES=[
    dict(equipment_id='DEMO-GAZ-001',label='Détecteur de gaz infrarouge — Searchline Excel',
         product_reference='Searchline Excel',source_sha256=SEARCHLINE,source_page=1,id_origin='local_demo'),
    *[dict(equipment_id='DEMO-MASQUE-'+model,label='Masque facial complet — Honeywell '+model,
           product_reference=model,source_sha256=HONEYWELL,source_page=39,id_origin='local_demo')
      for model in ('5400','7600','RU6500')],
    dict(equipment_id='SAN-LAB-2000',label='Baie de stockage SAN à deux contrôleurs — SAN-LAB-2000 (fictif)',
         product_reference='SAN-LAB-2000',source_sha256=SAN,source_page=7,id_origin='illustrative_pdf_example'),
]

DDL='''CREATE TABLE IF NOT EXISTS equipment_catalogue (
    equipment_id TEXT PRIMARY KEY REFERENCES equipment(equipment_id),
    label TEXT NOT NULL, product_reference TEXT NOT NULL, source_sha256 TEXT NOT NULL,
    source_page INTEGER NOT NULL, id_origin TEXT NOT NULL, registered_for TEXT NOT NULL)'''


def verify_sources(entries,sources):
    """Sources are original authorized PDF bytes supplied by the trusted host."""
    import pymupdf
    for item in entries:
        raw=sources.get(item.source_sha256)
        if raw is None or hashlib.sha256(raw).hexdigest()!=item.source_sha256:
            raise MaintenanceError('CATALOGUE_SOURCE_UNAVAILABLE')
        try:
            with pymupdf.open(stream=raw,filetype='pdf') as pdf:
                if item.source_page>len(pdf):raise ValueError()
                text=' '.join(pdf[item.source_page-1].get_text().split())
                if item.product_reference not in text:raise ValueError()
        except Exception:
            raise MaintenanceError('CATALOGUE_SOURCE_MISMATCH') from None


def register_catalogue(database,user_id,entries,sources):
    """Add verified fictional records atomically; never overwrite or regrant."""
    try:items=[CatalogueEntry.model_validate(e) for e in entries]
    except ValidationError:raise MaintenanceError('INVALID_ARGUMENTS') from None
    if not items or len(items)>100 or len({e.equipment_id for e in items})!=len(items):
        raise MaintenanceError('INVALID_ARGUMENTS')
    verify_sources(items,sources)
    service=CreationService(Path(database),user_id)
    added=[];unchanged=[]
    with service.transaction() as db:
        user=db.execute('SELECT active FROM principals WHERE user_id=?',(user_id,)).fetchone()
        if user is None or user['active']!=1:raise MaintenanceError('ACCESS_DENIED')
        def existing_data():
            return [list(tuple(r) for r in db.execute('SELECT * FROM '+table+' ORDER BY 1')) for table in ('history','tickets')]
        before=json.dumps(existing_data(),ensure_ascii=False)
        db.execute(DDL)
        for item in items:
            values=item.model_dump(exclude={'demo_fictional'})|dict(registered_for=user_id)
            old=db.execute('SELECT * FROM equipment_catalogue WHERE equipment_id=?',(item.equipment_id,)).fetchone()
            exists=db.execute('SELECT 1 FROM equipment WHERE equipment_id=?',(item.equipment_id,)).fetchone()
            if old is not None:
                if not exists or dict(old)!=values:raise MaintenanceError('CATALOGUE_CONFLICT')
                # Do not restore permissions removed after an earlier registration.
                unchanged.append(item.equipment_id);continue
            if exists:raise MaintenanceError('CATALOGUE_CONFLICT')
            db.execute('INSERT INTO equipment VALUES (?)',(item.equipment_id,))
            db.execute('INSERT INTO equipment_catalogue VALUES (?,?,?,?,?,?,?)',tuple(values[k] for k in
                ('equipment_id','label','product_reference','source_sha256','source_page','id_origin','registered_for')))
            db.executemany('INSERT INTO permissions VALUES (?,?,?)',
                [(user_id,item.equipment_id,tool) for tool in ('get_equipment_history','get_open_tickets','create_ticket')])
            added.append(item.equipment_id)
        if json.dumps(existing_data(),ensure_ascii=False)!=before:raise MaintenanceError('STORAGE_INVALID')
        epoch=db.execute('SELECT authority_epoch FROM approval_policy').fetchone()[0]
    return dict(added=added,unchanged=unchanged,authority_epoch=epoch,existing_history_and_tickets_unchanged=True)


def list_catalogue(database,user_id):
    """Read only: authorized named entries; legacy fallback on older demo bases."""
    try:
        with closing(sqlite3.connect(Path(database).resolve().as_uri()+'?mode=ro',uri=True,timeout=1)) as db:
            db.row_factory=sqlite3.Row;db.execute('BEGIN')
            if db.execute('PRAGMA user_version').fetchone()[0]!=1:raise MaintenanceError('STORAGE_INVALID')
            user=db.execute('SELECT active FROM principals WHERE user_id=?',(user_id,)).fetchone()
            if user is None or user['active']!=1:raise MaintenanceError('ACCESS_DENIED')
            named=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='equipment_catalogue'").fetchone()
            allowed=''' JOIN permissions p ON p.equipment_id=e.equipment_id
                WHERE p.user_id=? AND p.tool IN ('get_equipment_history','get_open_tickets')
                GROUP BY e.equipment_id HAVING COUNT(DISTINCT p.tool)=2'''
            if named:
                rows=db.execute('''SELECT c.equipment_id,c.label,c.product_reference,c.source_sha256,c.source_page,c.id_origin
                    FROM equipment e JOIN equipment_catalogue c ON c.equipment_id=e.equipment_id'''+allowed+
                    ' ORDER BY c.label LIMIT 101',(user_id,)).fetchall()
                result=[CatalogueEntry.model_validate(dict(row)).model_dump() for row in rows]
            else:
                rows=db.execute('SELECT e.equipment_id FROM equipment e'+allowed+' ORDER BY e.equipment_id LIMIT 101',(user_id,)).fetchall()
                result=[dict(equipment_id=row['equipment_id'],label='Équipement fictif — '+row['equipment_id'],
                             product_reference=None,source_sha256=None,source_page=None,id_origin='legacy_demo',demo_fictional=True) for row in rows]
            if len(result)>100:raise MaintenanceError('DATA_LIMIT_EXCEEDED')
            return result
    except sqlite3.Error:raise MaintenanceError('STORAGE_UNAVAILABLE') from None
    except ValidationError:raise MaintenanceError('STORAGE_INVALID') from None
