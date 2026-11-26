"""Read existing live indexes; exercise the application's retrieval + CUDA reranker.

No ingestion, ACL mutation, VLM, new model download, or phase approval.
Each execution creates a new evidence directory, including failed executions.
"""
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys
import time
import traceback
import uuid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/phase1'))
sys.path.insert(0, str(ROOT / 'src'))
import assistant_service as assistant
from manual_processing import SUBJECT, current_document, documents, ready_service, state
from maintidoc.assistant.retrieval import search, rerank
from maintidoc.ingestion.model import IngestionError, canonical, digest
from maintidoc.indexing.vectors import COLLECTIONS


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_rrf(branches, actual, k, depth):
    """Bound independent RRF scores over equal-score rank permutations.

    Equal-score ordering is not stable across independent Qdrant requests.
    Exact verification is reported separately from tie-bounded verification.
    Larger reference pools expose ties crossing the prefetch cutoff.
    """
    bounds={}
    for branch in branches:
        for n,hit in enumerate(branch):
            tied=[j for j,p in enumerate(branch) if p['score']==hit['score']]
            first,last=min(tied),max(tied)
            if first>=depth:continue
            assert last<len(branch)-1 or len(branch)<depth or last<depth, 'Tie extends beyond reference pool'
            low=1/(k+last) if last<depth else 0
            high=1/(k+first)
            old=bounds.get(hit['id'],(0,0))
            bounds[hit['id']]=(old[0]+low,old[1]+high)
    assert len(actual)==min(depth,len(bounds))
    exact,ties=0,0
    for hit in actual:
        assert hit['id'] in bounds, hit
        low,high=bounds[hit['id']]
        assert low-1e-7<=hit['score']<=high+1e-7,(hit,(low,high))
        if math.isclose(low,high,abs_tol=1e-12):exact+=1
        else:ties+=1
    assert all(actual[n]['score']>=actual[n+1]['score'] for n in range(len(actual)-1))
    if actual:
        selected={h['id'] for h in actual}
        assert all(low<=actual[-1]['score']+1e-7 for pid,(low,_) in bounds.items() if pid not in selected)
    return dict(exact_score_checks=exact,tie_bounded_score_checks=ties,
                native_zero_based_rrf_bounds_verified=True)


def parity(index, result, folder=None):
    """Independent requests, then scalar RRF reference (Qdrant rank starts at 0).

    Native lexical tokenization/BM25 is not claimed equivalent to the historical
    Python benchmark. See https://qdrant.tech/documentation/search-tuning/how-to-tune-hybrid-search/
    """
    q = result['trace']['text_query']
    branches = []
    for prefetch in q['prefetch']:
        body = dict(prefetch, with_payload=True, limit=100)
        points = assistant.api(index.vectors.url,
            '/collections/' + COLLECTIONS['text'][0] + '/points/query', body)['result']['points']
        branches.append([dict(id=str(h['id']), score=h['score']) for h in points])
    actual = result['trace']['text_ranked']
    if folder:write(folder/'parity-inputs.json',dict(branches=branches,trace=result['trace']))
    checks=check_rrf(branches,actual,q['query']['rrf']['k'],q['limit'])
    return dict(branches=branches, **checks,
                historical_one_based_benchmark_equivalence=False)


def main():
    folder = ROOT/'data/phase2/s1'/('real-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8])
    folder.mkdir(parents=True)
    sources = [ROOT/'src/maintidoc/assistant/retrieval.py', ROOT/'src/maintidoc/assistant/worker.py',
               ROOT/'scripts/phase1/assistant_service.py', Path(__file__)]
    sources += sorted((ROOT/'src/maintidoc/indexing').glob('*.py'))
    sources += sorted((ROOT/'src/maintidoc/ingestion').glob('*.py'))
    before = {str(p.relative_to(ROOT)): file_hash(p) for p in sources}
    code = folder/'code';code.mkdir()
    for p in sources:
        target=code/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(p.read_bytes())
    report = dict(status='RUNNING', started_at=datetime.now(timezone.utc).isoformat(),
                  scope='P2-S1 retrieval integration; not final relevance evaluation or VLM latency',
                  code_sha256=before, cases=[], delivery_approved=False)
    write(folder/'summary.json',report)
    print('EVIDENCE '+str(folder.relative_to(ROOT)),flush=True)
    try:
        manuals = documents()
        searchline = next(d for d in manuals if d['pages']==110)
        honeywell = next(d for d in manuals if d['pages']==76)
        cases = [
            (searchline, 'supply_fr', 'Quelle est la plage de tension d’alimentation du Searchline Excel ?',
             'Searchline Excel gas detector power supply', [24]),
            (searchline, 'table_power', 'Quelle est la consommation maximale du récepteur toutes portées ?', '', [24]),
            (honeywell, 'part_reference', 'À quelle pièce correspond la référence 80849-H5 du masque 7600 ?',
             '7600 full facepiece replacement parts diagram', [19]),
            (honeywell, 'fr_to_en', 'Quelle est la référence du nozzle cover du respirateur RU6500 ?', '', [20]),
            (searchline, 'unknown_reference', 'Quelle est la référence de la pièce ZXQ-999999 ?', '', []),
        ]
        services = {}
        for manual, name, question, visual_query, expected_pages in cases:
            print('CASE '+name,flush=True)
            case_folder=folder/name;case_folder.mkdir()
            current_document(manual)
            job=state(manual)
            assert job['status']=='INDEXED', 'Existing index required; no automatic ingestion'
            index=services.get(manual['sha256'])
            if index is None:
                index=ready_service(manual);services[manual['sha256']]=index
                row,_=index._active(SUBJECT,job['index_id'])
                model_manifest=index.config.manifest()['models']
                assert model_manifest==row['manifest']['models']['models']
                index._assistant_model_stamp=digest(canonical(model_manifest).encode())
            row,_=index._active(SUBJECT,job['index_id'])
            manifest_before=json.loads(json.dumps(row['manifest']))
            pdf_before=file_hash(ROOT/manual['path'])
            assert pdf_before==manual['sha256']
            # Real denied principal must be stopped before any search transport call.
            def forbidden(*args):raise AssertionError('Unauthorized search reached Qdrant')
            try:
                search(index,'denied',job['index_id'],question,{'text':[1.0]+[0.0]*1023},forbidden)
            except IngestionError as error:
                assert error.code=='ACCESS_DENIED'
            else:raise AssertionError('Denied subject accepted')
            start=time.monotonic()
            with assistant.gpu_session(index):
                # Release only the dedicated assistant VLM, if present, before CUDA retrieval.
                # Retrieval itself works without Ollama running.
                try:assistant.api(assistant.OLLAMA,'/api/generate',dict(model=assistant.MODEL,keep_alive=0),timeout=5)
                except IngestionError:pass
                encoded=assistant.worker(index,case_folder,'query',question=question,visual_query=visual_query,photo=None)
                result=search(index,SUBJECT,job['index_id'],question,encoded,
                              lambda path,body:assistant.api(index.vectors.url,path,body))
                native=parity(index,result,case_folder)
                candidates=result['candidates']
                assert candidates
                reranked=assistant.worker(index,case_folder,'rerank',question=question,
                                          texts=[r.payload['text'] for r in candidates])
                ranked=rerank(candidates,reranked['scores'])
                assert encoded['execution']['cpu_fallback'] is False
                assert reranked['execution']['cpu_fallback'] is False
            top=[dict(id=str(r.id),page=r.payload['page'],element_id=r.payload['element_id'],
                      element_type=r.payload['element_type'],score=score,text=r.payload['text'])
                 for r,score in ranked[:5]]
            # Diagnostic observations, not a silently narrowed quality acceptance gate.
            observed=not expected_pages or any(p['page'] in expected_pages for p in top)
            assert file_hash(ROOT/manual['path'])==pdf_before
            now,_=index._active(SUBJECT,job['index_id'])
            assert now['manifest']==manifest_before and now['policy_revision']==row['policy_revision']
            case=dict(name=name,source_sha256=pdf_before,index_id=job['index_id'],question=question,
                      expected_pages=expected_pages,expected_page_in_top5=observed,top5=top,
                      trace=result['trace'],native_parity=native,
                      execution=dict(query=encoded['execution'],rerank=reranked['execution']),
                      elapsed_seconds=time.monotonic()-start,denied_before_search=True,
                      index_and_source_unchanged=True,
                      visual_ids=list(result['visual_records']))
            write(case_folder/'case.json',case);report['cases'].append(case)
            write(folder/'summary.json',report)
            print(json.dumps(dict(case=name,page_hit=observed,pages=[p['page'] for p in top],
                                  seconds=case['elapsed_seconds']),ensure_ascii=True),flush=True)
        after={str(p.relative_to(ROOT)):file_hash(p) for p in sources}
        assert before==after,'Code changed during verification'
        report.update(status='PASS',code_unchanged=True,finished_at=datetime.now(timezone.utc).isoformat(),
                      relevance_gaps=[c['name'] for c in report['cases'] if not c['expected_page_in_top5']],
                      no_vlm_inference=True,full_phase_validated=False)
    except Exception:
        report.update(status='FAILED',diagnostic=traceback.format_exc())
        raise
    finally:
        assistant.release_worker()
        write(folder/'summary.json',report)


def replay():
    """Storage integration only. Reuse traced vectors; never claim fresh CUDA."""
    folder=ROOT/'data/phase2/s1'/('replay-'+uuid.uuid4().hex)
    folder.mkdir(parents=True)
    report=dict(status='RUNNING',fresh_neural_inference=False,delivery_approved=False,cases=[])
    code_paths=[ROOT/'src/maintidoc/assistant/retrieval.py',Path(__file__),
                ROOT/'scripts/phase1/assistant_service.py']
    before={str(p.relative_to(ROOT)):file_hash(p) for p in code_paths}
    report['code_sha256']=before
    manual=next(d for d in documents() if d['pages']==110)
    index=ready_service(manual);job=state(manual)
    print('EVIDENCE '+str(folder.relative_to(ROOT)),flush=True)
    try:
        for run in ['6426f166f0de49aabcf790bc553723b9','421434e2d5fb4d12a4c6221fcc20e290',
                    '699b51d08f384cabbec98063ac5945f9']:
            old=ROOT/'data/presentation/live'/manual['sha256']/'assistant_runs'/run
            paths=[old/name for name in ['query-request.json','query-result.json',
                   'rerank-request.json','rerank-result.json']]
            request,encoded,rerank_request,rerank_result=[json.loads(p.read_text(encoding='utf-8')) for p in paths]
            assert request['question']==rerank_request['question']
            assert len(rerank_request['texts'])==len(rerank_result['scores'])
            snapshot=json.loads(json.dumps(index._active(SUBJECT,job['index_id'])[0]['manifest']))
            result=search(index,SUBJECT,job['index_id'],request['question'],encoded,
                          lambda path,body:assistant.api(index.vectors.url,path,body))
            native=parity(index,result)
            score_map=dict(zip(rerank_request['texts'],rerank_result['scores']))
            current_texts=[r.payload['text'] for r in result['candidates']]
            covered=all(text in score_map for text in current_texts)
            ranked=rerank(result['candidates'],[score_map[text] for text in current_texts]) if covered else []
            # Denied identity is checked against real PostgreSQL authority.
            calls=[]
            def forbidden(*args):calls.append(args);raise AssertionError('Unauthorized transport')
            try:search(index,'denied',job['index_id'],request['question'],encoded,forbidden)
            except IngestionError as e:assert e.code=='ACCESS_DENIED'
            else:raise AssertionError('Denied principal accepted')
            assert not calls
            assert index._active(SUBJECT,job['index_id'])[0]['manifest']==snapshot
            assert file_hash(ROOT/manual['path'])==manual['sha256']
            case=dict(historical_run=run,input_hashes={str(p.relative_to(ROOT)):file_hash(p) for p in paths},
                      trace=result['trace'],parity=native,denied_before_transport=True,
                      rerank_reused_by_exact_question_and_text=covered,
                      top5=[dict(id=str(r.id),page=r.payload['page'],score=s) for r,s in ranked[:5]],
                      visual_count=len(result['visual_records']),source_and_index_unchanged=True)
            report['cases'].append(case)
            write(folder/'summary.json',report)
            print(json.dumps(dict(run=run,covered=covered,visual=case['visual_count'])),flush=True)
        assert before=={str(p.relative_to(ROOT)):file_hash(p) for p in code_paths}
        report.update(status='PASS',scope='Storage integration with explicitly reused neural outputs only',
                      code_unchanged=True,full_sprint_validated=False)
    except Exception:
        report.update(status='FAILED',diagnostic=traceback.format_exc())
        raise
    finally:write(folder/'summary.json',report)


if __name__=='__main__':
    if sys.argv[1:]==['--replay']:replay()
    elif not sys.argv[1:]:main()
    else:raise SystemExit('Usage: verify_retrieval.py [--replay]')
