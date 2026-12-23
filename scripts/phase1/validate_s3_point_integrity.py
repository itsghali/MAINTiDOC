"""Inject one control-field fault on an isolated Honeywell test point; restore exactly."""
import argparse
import json
import os
from pathlib import Path
from maintidoc.ingestion.model import IngestionError
from maintidoc.indexing.vectors import VectorStore,COLLECTIONS

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--evidence-dir',type=Path,required=True);args=parser.parse_args()
    folder=args.evidence_dir;out=folder/'existing-point-integrity.json'
    if out.exists():raise FileExistsError('Preserve evidence')
    manifest=json.loads((folder/'initial-index.json').read_text())
    env=dict(line.split('=',1) for line in (Path(__file__).resolve().parents[2]/'.env.s1').read_text().splitlines() if '=' in line)
    pid=next(iter(manifest['vectors']['text']));store=VectorStore(os.environ.get('MAINTIDOC_PHASE1_QDRANT','http://127.0.0.1:6337'),api_key=env.get('QDRANT_API_KEY'));name=COLLECTIONS['text'][0]
    before=store.client.retrieve(name,ids=[pid],with_payload=True,with_vectors=True)[0]
    element=dict(before.payload);element.pop('index_id');element.pop('vector_sha256')
    try:
        store.client.set_payload(name,{'version':'s3-integrity-fault'},points=[pid],wait=True)
        try:store.write('text',manifest['index_id'],[element],[before.vector])
        except IngestionError as e:assert e.code=='CONSISTENCY_FAILED'
        else:raise AssertionError('Existing divergent point was overwritten')
        failed=store.client.retrieve(name,ids=[pid],with_payload=True,with_vectors=True)[0]
        assert failed.payload['version']=='s3-integrity-fault' and failed.vector==before.vector
    finally:store.client.set_payload(name,{'version':element['version']},points=[pid],wait=True)
    after=store.client.retrieve(name,ids=[pid],with_payload=True,with_vectors=True)[0]
    assert before.payload==after.payload and before.vector==after.vector
    out.write_text(json.dumps({'status':'PASS','point':pid,'divergent_existing_point_refused':True,'no_implicit_overwrite':True,'original_point_restored':True},indent=2))

if __name__=='__main__':main()
