"""Pinned, isolated local S4 environment; secrets stay in ignored .env.s1."""
import json
from ipaddress import IPv4Network
import os
from pathlib import Path
import subprocess
from maintidoc.ingestion import Config,Principal,IngestionService
from maintidoc.ingestion.storage import Postgres,Objects
from maintidoc.indexing.service import IndexService
from maintidoc.indexing.vectors import VectorStore

ROOT=Path(__file__).resolve().parents[2]
IPAM=ROOT/'docker/s4.ipam.override.yaml'

def spec(number):
    if not 0<=number<=8:raise ValueError('Dedicated S4 instance number must be 0..8')
    return {'project':'maintidoc-s4-'+os.environ.get('MAINTIDOC_S4_RUN','dev01')+'-'+str(number),'pg_port':15441+number,'minio_port':19101+number*10,'console_port':19102+number*10,'qdrant_port':16347+number}

def compose(number):
    command=['docker','compose','-p',spec(number)['project'],'--env-file',str(ROOT/'.env.s1'),'-f',str(ROOT/'docker/s4.yaml')]
    if os.environ.get('MAINTIDOC_S4_SUBNET_POOL'):
        command.extend(('-f',str(IPAM)))
    return command

def environment(number):
    value=spec(number)
    env=dict(os.environ,MAINTIDOC_S4_PG_PORT=str(value['pg_port']),MAINTIDOC_S4_MINIO_PORT=str(value['minio_port']),MAINTIDOC_S4_CONSOLE_PORT=str(value['console_port']),MAINTIDOC_S4_QDRANT_PORT=str(value['qdrant_port']))
    if pool := env.get('MAINTIDOC_S4_SUBNET_POOL'):
        network=IPv4Network(pool)
        local_ranges=(IPv4Network('10.0.0.0/8'),IPv4Network('172.16.0.0/12'),IPv4Network('192.168.0.0/16'))
        if network.prefixlen!=24 or not any(network.subnet_of(local) for local in local_ranges):
            raise ValueError('MAINTIDOC_S4_SUBNET_POOL must be a dedicated private IPv4 /24')
        env['MAINTIDOC_S4_SUBNET']=str(list(network.subnets(new_prefix=28))[number])
    return env

def start(number):
    result=subprocess.run(compose(number)+['up','-d','--wait','--pull','never'],cwd=ROOT,env=environment(number),capture_output=True,timeout=180)
    if result.returncode:
        if b'all predefined address pools have been fully subnetted' in result.stderr:
            raise RuntimeError('Dedicated S4 services need an unused private MAINTIDOC_S4_SUBNET_POOL')
        raise RuntimeError('Dedicated S4 services failed readiness; no original volumes modified')

def service(number,initialize=True):
    ports=spec(number);env=dict(x.split('=',1) for x in (ROOT/'.env.s1').read_text().splitlines() if '=' in x)
    db=Postgres('host=127.0.0.1 port='+str(ports['pg_port'])+' dbname=maintidoc user=maintidoc password='+env['POSTGRES_PASSWORD'])
    objects=Objects('127.0.0.1:'+str(ports['minio_port']),env['MINIO_ROOT_USER'],env['MINIO_ROOT_PASSWORD'],bucket='maintidoc-s4')
    runtime=json.loads((ROOT/'data/phase1/s1/environment.json').read_text())
    principals={'writer':Principal(frozenset({'honeywell_a','honeywell_b'}),True),'reader':Principal(frozenset({'honeywell_a'})),'other':Principal(frozenset({'honeywell_b'})),'empty':Principal(frozenset()),'unknown_group':Principal(frozenset({'unknown'}))}
    ing=IngestionService(db,objects,principals,{'honeywell_a','honeywell_b'},{'honeywell_ffm_validation'},Config(max_pages=100,**runtime))
    index=IndexService(ing,VectorStore('http://127.0.0.1:'+str(ports['qdrant_port']),api_key=env.get('QDRANT_API_KEY')))
    if initialize:ing.initialize();index.initialize()
    return index

def configure_regression(number):
    value=spec(number)
    os.environ.update(environment(number))
    os.environ.update(MAINTIDOC_PHASE1_BUCKET='maintidoc-s4',MAINTIDOC_PHASE1_PROJECT=value['project'],MAINTIDOC_PHASE1_COMPOSE=json.dumps(compose(number)),MAINTIDOC_PHASE1_PG_PORT=str(value['pg_port']),MAINTIDOC_PHASE1_MINIO='127.0.0.1:'+str(value['minio_port']),MAINTIDOC_PHASE1_QDRANT='http://127.0.0.1:'+str(value['qdrant_port']))
