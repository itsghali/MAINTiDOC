"""Provision an isolated local qualification corpus with the generic S1/S2 pipeline."""
import argparse, hashlib, json, os, socket, time
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'data/phase6/s4/qualification-50-v1'
SUBJECT='p6s4-qualification-owner'
GROUP='p6s4_qualification_only'
FAMILY='qualification_documentary_corpus'

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def wait(port):
    for _ in range(60):
        try:
            with socket.create_connection(('127.0.0.1',port),timeout=1): return
        except OSError: time.sleep(1)
    raise RuntimeError(f'QUALIFICATION_STORE_UNAVAILABLE:{port}')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=BASE)
    parser.add_argument("--enhanced-layout", action="store_true",
                        help="Opt-in layout profile: borderless tables, heading geometry, vector proposals")
    args = parser.parse_args()
    directory = args.directory.resolve()
    manifest_path = directory / "manifest.json"
    if (directory / "corpus-index.json").exists():
        raise FileExistsError("Reuse the active recorded indexes and run the read-only audit")
    group = GROUP
    if directory != BASE:
        suffix = "holdout" if directory.name == "qualification-holdout-v1" else sha(directory / "manifest.json")[:12]
        group = f"{GROUP}_{suffix}"
    purpose = ("Owner-authorized isolated P6-S4 qualification corpus" if directory == BASE
               else "Synthetic independent P6-S4 qualification holdout")
    started_at = datetime.now(timezone.utc).isoformat()
    from manual_import import inspect_pdf
    from maintidoc.ingestion import Config, Principal, Request, IngestionService
    from maintidoc.ingestion.storage import Postgres, Objects
    from maintidoc.indexing.service import IndexService
    from maintidoc.indexing.vectors import VectorStore
    for port in (25490,29190,26390): wait(port)
    manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
    frozen_hash=sha(manifest_path)
    env=dict(line.split('=',1) for line in (ROOT/'.env.s1').read_text(encoding='utf-8').splitlines() if '=' in line)
    runtime=json.loads((ROOT/'data/phase1/s1/environment.json').read_text(encoding='utf-8'))
    runtime['worker_pythonpath']=runtime['worker_pythonpath']+';'+str(ROOT/'src')+';'+str(ROOT/'scripts/phase1')+';'+str(ROOT/'scripts/phase6')
    cfg=Config(max_bytes=50_000_000,max_pages=500,timeout_seconds=600,worker_python=runtime['worker_python'],
               worker_pythonpath=runtime['worker_pythonpath'],enhanced_layout=args.enhanced_layout,**{k:v for k,v in runtime.items() if k not in {'worker_python','worker_pythonpath','enhanced_layout'}})
    db=Postgres(f"host=127.0.0.1 port=25490 dbname=maintidoc user=maintidoc password={env['POSTGRES_PASSWORD']}")
    objects=Objects('127.0.0.1:29190',env['MINIO_ROOT_USER'],env['MINIO_ROOT_PASSWORD'],bucket='maintidoc-p6s4-qualification')
    ingestion=IngestionService(db,objects,{SUBJECT:Principal(frozenset({group}),True)},{group},{FAMILY},cfg)
    vectors=VectorStore('http://127.0.0.1:26390')
    index=IndexService(ingestion,vectors)
    started=time.perf_counter(); ingestion.initialize(); index.initialize()
    records=[]
    for key,entry in manifest['documents'].items():
        source=directory/'sources'/entry['sha256']/'source.pdf'
        if sha(source)!=entry['sha256']: raise ValueError(f'SOURCE_DIGEST_MISMATCH:{key}')
        inspection=inspect_pdf(source.read_bytes(),entry['file'])
        if inspection['pages']!=entry['pages']: raise ValueError(f'SOURCE_PAGE_COUNT_MISMATCH:{key}')
        request=Request(document_id=f'qualification-{entry["sha256"]}',version=manifest['revision'],equipment_type=FAMILY,
                        authorized_groups=(group,),usage_authorization=purpose)
        t=time.perf_counter(); report=ingestion.ingest(SUBJECT,request,source.read_bytes()); extracted=time.perf_counter()-t
        t=time.perf_counter(); idx=index.build(SUBJECT,report['generation_id']); indexed=time.perf_counter()-t
        row={'key':key,'file':entry['file'],'sha256':entry['sha256'],'pages':len({e['page'] for e in report['elements'] if e['element_type']=='page'}),
             'generation_id':report['generation_id'],'index_id':idx['index_id'],'elements':len(report['elements']),
             'indexed_text':idx['counts']['text'],'indexed_visual':idx['counts']['visual'],
             'extraction_seconds':extracted,'index_seconds':indexed,'source_accessible':hashlib.sha256(ingestion.source(SUBJECT,report['generation_id'])).hexdigest()==entry['sha256']}
        records.append(row); print(json.dumps({'status':'INDEXED','document':key,'elements':row['elements'],'text':row['indexed_text'],'visual':row['indexed_visual'],'seconds':round(extracted+indexed,2)}),flush=True)
    check=vectors.client.get_collections().collections
    active=[c.name for c in check]
    expected={'maintidoc_text_chunks','maintidoc_visual_assets'}
    if not expected.issubset(active): raise RuntimeError('QUALIFICATION_COLLECTIONS_MISSING')
    result={'status':'CORPUS_READY','manifest_sha256':frozen_hash,'started_at':started_at,
            'elapsed_seconds':time.perf_counter()-started,'database':'isolated compose volume','bucket':'maintidoc-p6s4-qualification',
            'qdrant_collections':sorted(active),'documents':records,'principal':SUBJECT,'authorization_group':group,
            'ingestion_profile':{'enhanced_layout':cfg.enhanced_layout,'optimized_extraction':cfg.optimized_extraction,
                                 'structural_catalogue_rows':cfg.structural_catalogue_rows}}
    target = directory/'corpus-index.json'
    with target.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
    print(json.dumps(result,ensure_ascii=False),flush=True)
if __name__=='__main__': main()

