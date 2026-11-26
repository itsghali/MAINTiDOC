"""Freeze source-anchored development/control cases before measuring retrieval.

Agent-checked anchors are partial judgments, never human annotations or a final
document-disjoint test set. Existing model-selection evaluation is not tuned on.
"""
from pathlib import Path
import hashlib
import json
import sys
import unicodedata
import pymupdf

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/phase1'))
from manual_processing import documents,ready_service,state,SUBJECT


def normalized(text):
    return ' '.join(unicodedata.normalize('NFKC',text).replace('|',' ').split()).casefold()


def main():
    path=ROOT/'data/phase2/s2/cases.json'
    if path.exists():raise SystemExit('Frozen dataset already exists; do not overwrite')
    manuals={d['pages']:d for d in documents()}
    cases=[]
    prepared=json.loads((ROOT/'docs/02_retrieval/preparation_s2/candidate_questions.json').read_text(encoding='utf-8'))
    for c in prepared['candidates']:
        cases.append(dict(id=c['id'],split='development',manual_pages=110,question=c['question'],
            category=c['category'],anchor_page=c['page'],anchor=c['source_quote'],
            needles=[c['source_quote']],visual_query=('Searchline Excel transmitter receiver certification diagram' if c['id']=='DEV-C07' else '')))
    additions=[
        ('D-H01','development',76,'Quelle référence est indiquée pour le speech diaphragm du masque 7600 ?',19,'80870-H5','reference_fr_to_en'),
        ('D-H02','development',76,'Quelle référence désigne le locking ring du masque 7600 ?',19,'80855-H5','reference_fr_to_en'),
        ('D-H03','development',76,'Quelle référence est indiquée pour le head strap RU6500 ?',20,'RP805011','reference_fr_to_en'),
        ('D-H04','development',76,'Quelle référence porte le joint O-ring de connecteur du RU6500 ?',20,'RP805003','reference_fr_to_en'),
        ('C-S01','control',110,'Quels indices IP sont donnés pour le conduit ?',70,'IP66 et IP67','table_reference'),
        ('C-S02','control',110,'Quelle tension de rupture est indiquée pour le conduit ?',70,'Plus de 24 kV','table_numeric'),
        ('C-S03','control',110,'Quelle répétabilité est donnée pour le détecteur ?',66,'±0,4 LIEm','table_numeric'),
        ('C-H01','control',76,'Quelle référence est indiquée pour la valve d’inhalation du masque 7600 ?',19,'770017','reference_fr_to_en'),
        ('C-H02','control',76,'Quelle référence correspond au neck strap assembly du 7600 ?',19,'80848-H5','reference_fr_to_en'),
        ('C-H03','control',76,'Quel code est associé au headnet kit du RU6500 ?',20,'702089','reference_fr_to_en'),
    ]
    for ident,split,manual,question,page,anchor,category in additions:
        cases.append(dict(id=ident,split=split,manual_pages=manual,question=question,anchor_page=page,
             anchor=anchor,needles=[anchor],category=category,
             visual_query='7600 respirator exploded replacement parts' if ident=='D-H01' else ''))
    # A paraphrase of a development case is a known weak control, not hidden leakage.
    # Replace C-S01's duplicated fact with a distinct source value before any results.
    c=next(c for c in cases if c['id']=='C-S01')
    c.update(question='Quel courant de sortie est associé à l’état Désactivé ?',anchor_page=66,
             anchor='2 mA',needles=['Désactivé','2 mA'],category='table_state_numeric')
    inventory={}
    for pages,manual in manuals.items():
        blob=(ROOT/manual['path']).read_bytes()
        assert hashlib.sha256(blob).hexdigest()==manual['sha256']
        index=ready_service(manual);job=state(manual)
        records=index.read(SUBJECT,job['index_id'],'text')
        pdf=pymupdf.open(stream=blob,filetype='pdf')
        inventory[pages]=(manual,index,job,records,pdf)
    for c in cases:
        manual,index,job,records,pdf=inventory[c['manual_pages']]
        text=pdf[c['anchor_page']-1].get_text()
        assert all(normalized(n) in normalized(text) for n in c['needles']),c['id']
        # The same part reference may recur on translated pages of the same manual.
        # Keep all exact anchors as positive IDs; do not use an oracle page filter.
        positives=[r for r in records if all(normalized(n) in normalized(r.payload['text']) for n in c['needles'])]
        if not positives:
            # Native extraction splits some phrases into multiple units. Partial
            # page anchors remain explicit; do not invent positive element IDs.
            c['judgment_kind']='page_only_no_contiguous_index_anchor'
        else:c['judgment_kind']='partial_exact_anchor_elements'
        c.update(source_sha256=manual['sha256'],index_id=job['index_id'],
            generation_id=job['generation_id'],document_path=manual['path'],
            source_page_text_sha256=hashlib.sha256(text.encode('utf-8')).hexdigest(),
            positive_element_ids=[r.payload['element_id'] for r in positives],
            positive_pages=sorted({c['anchor_page']}|{r.payload['page'] for r in positives}),
            annotation_review='AGENT_SOURCE_CHECKED_HUMAN_PENDING',
            exhaustive_judgments=False)
    value=dict(scope='S2 development and query-disjoint control on already seen documents, not final evaluation',
        frozen_before_measurement=True,annotation_authority='DERIVED / INDICATIVE; human review pending',
        historical_queries_used_for_tuning=False,cases=cases,
        selection=dict(grid_depth=[10,20,40],grid_rrf_k=[20,60,61,100],baseline=[20,60],
            min_development_anchor_mrr_gain=.02,allow_slice_hit_regression=False),
        limitations=['partial anchor judgments','documents and some facts already exposed',
          'query split is not document/family split','FR questions with English part terminology are not pure FR→EN transfer'])
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
    print('FROZEN',len(cases),'cases; exact anchor IDs available',sum(bool(c['positive_element_ids']) for c in cases))


if __name__=='__main__':main()
