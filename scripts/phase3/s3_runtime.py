"""Dedicated P3-S3 validation stores, separate from UI and historical S4 volumes."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from maintidoc.ingestion import Config,Principal,IngestionService
from maintidoc.ingestion.storage import Postgres,Objects
from maintidoc.ingestion.model import IngestionError
from maintidoc.indexing.service import IndexService
from maintidoc.indexing.vectors import VectorStore

PROJECT='maintidoc-p3-s3'
PORTS=dict(MAINTIDOC_S4_PG_PORT='15493',MAINTIDOC_S4_MINIO_PORT='19196',
           MAINTIDOC_S4_CONSOLE_PORT='19197',MAINTIDOC_S4_QDRANT_PORT='16393')
SUBJECT='local_owner'
GROUP='p3_s3_validation'


def start():
    command=['docker','compose','-p',PROJECT,'--env-file',str(ROOT/'.env.s1'),
        '-f',str(ROOT/'docker/s4.yaml'),'-f',str(ROOT/'docker/presentation.override.yaml'),
        'up','-d','--wait','--pull','never']
    result=subprocess.run(command,cwd=ROOT,env=dict(os.environ,**PORTS),capture_output=True,timeout=120)
    if result.returncode:raise IngestionError('STORAGE_UNAVAILABLE')


def service(initialize=True):
    env=dict(line.split('=',1) for line in (ROOT/'.env.s1').read_text().splitlines() if '=' in line)
    db=Postgres('host=127.0.0.1 port=15493 dbname=maintidoc user=maintidoc password='+env['POSTGRES_PASSWORD'])
    objects=Objects('127.0.0.1:19196',env['MINIO_ROOT_USER'],env['MINIO_ROOT_PASSWORD'],bucket='maintidoc-p3-s3')
    runtime=json.loads((ROOT/'data/phase1/s1/environment.json').read_text(encoding='utf-8'))
    principals={SUBJECT:Principal(frozenset({GROUP}),True),'denied':Principal(frozenset({'other'}))}
    ing=IngestionService(db,objects,principals,{GROUP,'other'},{'honeywell_ffm_validation'},Config(max_pages=5,**runtime))
    index=IndexService(ing,VectorStore('http://127.0.0.1:16393',api_key=env.get('QDRANT_API_KEY')))
    if initialize:ing.initialize();index.initialize()
    return index


def ready():
    start()
    for attempt in range(20):
        try:return service()
        except IngestionError as e:
            if e.code!='STORAGE_UNAVAILABLE' or attempt==19:raise
            time.sleep(1)
