"""Synthetic unit tests for a generic candidate, not product-specific fixtures."""
from copy import deepcopy
from types import SimpleNamespace
import pytest

from maintidoc.assistant.generic_ranking import plan
from maintidoc.assistant.corpus import rank_candidate_corpus
from maintidoc.ingestion.model import IngestionError


def corpus_fixture(groups):
    candidates, retrieved, owners = [], [], {}
    for n, rows in enumerate(groups):
        source = dict(job=dict(index_id=str(n)), profile=dict(title=f'random-{n}.pdf'))
        records = [SimpleNamespace(id=f'{n}-{i}', payload={'text':text})
                   for i,(text,score) in enumerate(rows)]
        dense = sorted(zip(records, rows), key=lambda pair:-pair[1][1])
        trace = dict(candidate=dict(
            dense_ranked=[dict(id=r.id,score=row[1]) for r,row in dense],
            channels=dict(hybrid=[r.id for r,_ in dense])))
        retrieved.append((source,dict(candidates=records,trace=trace)))
        candidates.extend(records)
        owners.update({r.id:source for r in records})
    return candidates,retrieved,owners


def test_ranking_uses_passage_content_and_not_filenames():
    args=corpus_fixture([
        [('Equipment identification GX-42.',0.71),('Service schedule every month.',0.35)],
        [('GX-42 operating pressure limit: 12 bar.',0.89),('Warranty is one year.',0.20)],
    ])
    query='GX-42 operating pressure limit'
    ordered,depth,reason=plan(query,*args)
    assert ordered[0]=='1-0' and depth==0
    assert reason=='independent_heads_full_coverage'
    for source,_ in args[1]:
        source['profile']={'title':'Completely unrelated file.pdf','description':query}
    assert plan(query,*args)==(ordered,depth,reason)
    assert set(ordered)==set(args[2])


def test_ambiguity_and_procedure_keep_neural_ranking():
    args=corpus_fixture([
        [('Pump maximum operating pressure is 12 bar.',0.90)],
        [('Pump maximum operating pressure is 18 bar.',0.89)],
    ])
    ordered,depth,reason=plan('pump maximum operating pressure',*args)
    assert depth==2 and reason=='complex_or_competing_or_weak_evidence'
    assert set(ordered)==set(args[2])
    args=corpus_fixture([[('How to replace a cartridge: steps 1, 2, 3.',0.91)],
                         [('Other information.',0.40)]])
    assert plan('how to replace a cartridge',*args)[1]>0


def test_cross_language_dense_leader_preserved_without_lexical_overlap():
    args=corpus_fixture([[('Maximum permissible temperature: 70 C.',0.90)],
                         [('Manuel technique.',0.30)]])
    ordered,depth,reason=plan('Quelle température maximale ?',*args)
    assert ordered[0]=='0-0' and depth==2
    assert reason=='insufficient_independent_signals'


def test_invalid_channel_identity_is_refused():
    args=corpus_fixture([[('Some evidence.',0.91)]])
    args[1][0][1]['trace']['candidate']['dense_ranked'][0]['id']='foreign'
    with pytest.raises(IngestionError,match='CONSISTENCY_FAILED'):
        plan('some evidence',*args)


def test_generic_neural_call_uses_original_passage_not_filename(tmp_path):
    args=corpus_fixture([[('first source passage',0.8),('second source passage',0.7)]])
    candidates,retrieved,owners=args
    calls=[]
    def worker(index,folder,phase,**kwargs):
        calls.append(kwargs)
        return dict(scores=[float(n) for n in range(len(kwargs['texts']))],execution={})
    app=SimpleNamespace(CANDIDATE_GENERIC_RANKING=True,worker=worker)
    execution={}
    result=rank_candidate_corpus(app,None,tmp_path,'compare the source passages',
        candidates,['fake filename prefix']*2,retrieved,owners,execution)
    assert len(calls)==1
    assert set(calls[0]['texts'])=={r.payload['text'] for r in candidates}
    assert set(r.id for r,_ in result)==set(owners)
    assert execution['candidate_route']=='generic'
    assert execution['candidate_rerank_depth']==2
