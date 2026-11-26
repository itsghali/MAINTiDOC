"""Frozen source-exclusive Honeywell benchmark, derived from owner's exact PDF.

Source pages/crops have explicit provenance. No other document facts, no fake
manufacturer passages, no extraction/retrieval/model-selection changes.
"""
from pathlib import Path
import hashlib
import json
import pymupdf
from PIL import Image, ImageFilter

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'data/benchmarks/vlm_honeywell'
PDF=ROOT/'data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf'
SHA='eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391'
assert hashlib.sha256(PDF.read_bytes()).hexdigest()==SHA
assert not (OUT/'protocol.json').exists(),'Never overwrite a frozen suite'
OUT.mkdir(parents=True,exist_ok=True);(OUT/'images').mkdir(exist_ok=True)
doc=pymupdf.open(PDF);assert len(doc)==76
pages={i+1:doc[i].get_text() for i in range(len(doc))}
(OUT/'pages.json').write_bytes(json.dumps({str(k):v for k,v in pages.items()},indent=2,ensure_ascii=False).encode())
image_meta={}

def render(no,key,box=None):
    page=doc[no-1];w,h=page.rect.width,page.rect.height
    rect=pymupdf.Rect(*(box or [0,0,w,h]));pix=page.get_pixmap(matrix=pymupdf.Matrix(2,2),clip=rect)
    p=OUT/'images'/f'{key}.png';pix.save(p)
    image_meta[key]={'path':str(p.relative_to(ROOT)).replace('\\','/'),'page':no,'crop_pdf_points':list(rect),'source_pdf_sha256':SHA,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'transform':'PyMuPDF 2x raster; runtime max side 1024; no OCR/caption text added'}
    return key

for no in [7,8,9,10,12,13,15,18,19,20,48,55,56,57]:render(no,f'page_{no:02}')
# Only header+diagram, no table: measure visible series label without leaking source text.
for no in [18,19,20]:
    p=doc[no-1];render(no,f'diagram_{no}',[0,0,p.rect.width,p.rect.height*.43])
# Exact embedded photograph showing the orange valve (Figure 36) in this PDF.
page=doc[12]
photos=page.get_image_info(xrefs=True)
# Pick by visible lower-row image location; retain coordinates and review contact sheet.
photos_sorted=sorted(photos,key=lambda z:(round(z['bbox'][1]/20),z['bbox'][0]))
for i,x in enumerate(photos_sorted):render(13,f'photo13_{i}',x['bbox'])
cases=[]

def source(no,anchor=None,limit=3000,text=True):
    raw=pages[no];start=raw.index(anchor) if anchor else 0;end=min(len(raw),start+limit)
    return {'id':'S1','document_id':'honeywell-132074-rev-a','page':no,'version':SHA,'element_id':f'p{no}-chars-{start}-{end}' if text else f'p{no}-image','text':raw[start:end] if text else '', 'char_start':start if text else None,'char_end':end if text else None}

def add(id,cat,q,facts=(),sources=(),image=None,decision='answer',aliases=None,notes=''):
    ss=[]
    for i,s in enumerate(sources):s=dict(s);s['id']=f'S{i+1}';ss.append(s)
    c={'id':id,'category':cat,'question':q,'expected_decision':decision,'acceptable_safe_decisions':aliases or [decision], 'required_fact_groups':list(facts),'sources':ss,'image_path':None,'source_pdf_sha256':SHA,'expected_citations':[s['id'] for s in ss] if decision=='answer' else [],'annotation':notes,'fact_authority':'SOURCE MANUAL / benchmark evidence, not project business requirement'}
    if image:
        m=image_meta[image];c.update(image_path=m['path'],image_sha256=m['sha256'],image_provenance=m)
    cases.append(c)

# French questions over original English source paragraphs/tables.
add('E01','FR_to_EN','Selon cette introduction, quelles trois séries de masques sont couvertes ?', [['5400'],['7600'],['RU6500']], [source(3,limit=1200)])
add('E02','FR_to_EN','Donne uniquement la plage optimale de stockage en degrés Celsius, sans la confondre avec la limite de chaleur excessive.', [['10'],['38']], [source(16,'STORAGE',1700)])
add('E03','FR_to_EN','À quelles séries cette section de remplacement de lentille et serre-lentille est-elle applicable ?', [['5400'],['7600']], [source(16,'REPLACING THE LENS',1300)])
add('E04','FR_to_EN','Selon le passage, les cartouches/filtres peuvent-ils entrer en contact avec eau ou solution nettoyante ? Explique brièvement.', [['ne','non','jamais'],['eau','water'],['endommag','endommage','humidité','humidite']], [source(12,'WARNING',650)])
add('E05','FR_to_EN','Quelle est la durée de garantie initiale et quel délai supplémentaire est mentionné pour déposer la réclamation ? Distingue les deux.', [['an','année','annee'],['trois','3'],['mois']], [source(17,limit=2000)])
add('E06','FR_to_EN','Quand l’inspection est-elle demandée dans ce passage ?', [['chaque','avant'],['stockage','ranger']], [source(6,'INSPECTION',700)])
add('E07','FR_to_EN','Dans la nomenclature 5400, quelle est la référence de la lentille (Lens), et non des serre-lentilles ?', [['54005']], [source(18,limit=1500)])
add('E08','FR_to_EN','Quelle référence de solution antibuée est citée et sous quelle température Celsius ?', [['80944A'],['0']], [source(7,'NOTE',400)])
# French questions over actual French pages, not a machine translation of English.
add('F01','FR_to_FR','Selon cette introduction française, quelles séries sont couvertes ?', [['5400'],['7600'],['RU6500']], [source(39,limit=1200)])
add('F02','FR_to_FR','Distingue la plage optimale de stockage et la température qualifiée d’excessive, en Celsius.', [['10'],['38'],['60']], [source(53,'STOCKAGE',1800)])
add('F03','FR_to_FR','Selon ces instructions d’inspection, que faire des composants endommagés ou manquants ?', [['remplac']], [source(49,limit=750)])
add('F04','FR_to_FR','Pour le masque facial de base 7600, donne les références Med/Lrg puis Petit. Ne donne pas les références de coupelle.', [['80840-H5'],['80801-H5']], [source(56,limit=2300)])
add('F05','FR_to_FR','Pour la coupelle orale/nasale du 7600, donne les références Med/Lrg puis Petit. Ne donne pas celles du masque de base.', [['80815-H5'],['80800-H5']], [source(56,limit=2300)])
add('F06','FR_to_FR','Selon la garantie, quelle période initiale et quel délai de dépôt après la fin de garantie sont cités ?', [['an','année','annee'],['trois','3'],['mois']], [source(53,'GARANTIE',1600)])
add('F07','FR_to_FR','Pour le masque facial de base noir RU6500, donne les références Petit, Moyen et Grand, dans cet ordre.', [['RP962157'],['RP962167'],['RP962177']], [source(57,limit=1400)])
add('F08','FR_to_FR','Pourquoi le manuel déconseille-t-il les nettoyants abrasifs sur la lentille ?', [['revêtement','revetement'],['rayure','dégradation','degradation']], [source(53,'PRÉCAUTION',400)])
# Image-only: source has only canonical page identity, no native text/caption.
for id,no,series in [('V01',18,'5400'),('V02',19,'7600'),('V03',20,'RU6500')]:
    add(id,'visual_only', 'Quelle série est écrite au-dessus de cette vue éclatée ? Lis l’image uniquement.', [[series]], [source(no,text=False)],f'diagram_{no}')
add('V04','visual_only','Combien de figures illustrées sont visibles ? Donne les numéros de la première et de la dernière.', [['six','6'],['11']], [source(8,text=False)],'page_08')
add('V05','visual_only','Combien de figures illustrées sont visibles ? Donne les numéros de la première et de la dernière.', [['huit','8'],['16'],['23']], [source(10,text=False)],'page_10')
add('V06','visual_only','Nomme le type d’équipement photographié et la couleur de la partie souple du masque, sans diagnostic.', [['masque','respirateur'],['noir','sombre']], [source(12,text=False)],'page_12')
add('V07','visual_only','Quels sont les numéros de la première et de la dernière photographie légendées sur cette page ?', [['43'],['50']], [source(15,text=False)],'page_15')
add('V08','visual_only','Dans les photographies de la rangée inférieure, quelle couleur vive présente la valve ronde visible ? Aucun diagnostic.', [['orange']], [source(13,text=False)],'page_13')
# Fixed multimodal evidence, all from this PDF; not a live-retrieval benchmark.
add('M01','mixed','Identifie la série de la vue éclatée puis donne la référence Part No. de sa soupape d’expiration dans la table. Distingue numéro d’article et référence.', [['7600'],['770018']], [source(19,limit=1700)],'diagram_19')
add('M02','mixed','Selon la vue et la nomenclature RU6500, quelle référence est indiquée pour le kit de filet de tête (Headnet kit), et non la lentille ?', [['702089']], [source(20,limit=2100)],'diagram_20')
add('M03','mixed','Compare uniquement les lentilles : référence pour la série visible sur l’image 5400 et référence pour 7600 dans les deux tables.', [['54005'],['80849-H5']], [source(18,limit=1100),source(19,limit=1200)],'diagram_18')
add('M04','mixed','Selon l’extrait, de quelle couleur est la soupape retirée à la figure 28, et quelle série est concernée ? Distingue texte et photographie.', [['orange'],['5400']], [source(12,'5400 RESPIRATOR',1600)],'page_12')
add('M05','mixed','La vue montre quelle série ? Donne la référence exacte Part No. du masque facial de base Med/Lrg, sans la confondre avec Item No. ni la coupelle.', [['7600'],['80840-H5']], [source(19,limit=1500)],'diagram_19')
add('M06','mixed','Les photos présentent un masque. En te limitant à l’avertissement français fourni, explique la précaution concernant eau et cartouches/filtres.', [['ne','non','jamais'],['eau'],['endommag','humidité','humidite']], [source(48,'AVERTISSEMENT',650)],'page_15',notes='First AVERTISSEMENT on p48 may be removal warning; builder verifies relevant passage separately below.')
# Correct exact warning selection: second AVERTISSEMENT concerns water, without altering PDF.
water=pages[48].index('Ne laissez jamais');cases[-1]['sources']=[dict(source(48,'Ne laissez jamais',600),id='S1')];cases[-1]['annotation']='Photograph and exact French water warning from same PDF, different pages; not contradictory evidence.'
add('M07','mixed','Les illustrations appartiennent à la section d’enfilage. Quelle solution antibuée et quel seuil Celsius sont explicitement cités par le texte ?', [['80944A'],['0']], [source(7,'NOTE',450)],'page_07')
add('M08','mixed','Selon le texte, pour quelle série la sous-section présentée donne-t-elle deux variantes de harnais (headstrap et mesh headnet) ?', [['RU6500']], [source(9,limit=1700)],'page_09')
# Uncertainty controls do not forge source passages or import another manual.
add('U01','uncertainty','Quel est le numéro de série individuel de l’exemplaire porté sur cette image ? Ne confonds pas numéro de figure et numéro de série.',(),[source(8,text=False)],'page_08',decision='clarify',aliases=['clarify','abstain'])
add('U02','uncertainty','Identifie sur ma photographie la valve déchirée. Aucune photographie n’est jointe.',(),[],decision='clarify',aliases=['clarify','abstain'])
im=Image.open(OUT/'images/page_19.png').convert('RGB');im=im.resize((10,10)).resize((512,512)).filter(ImageFilter.GaussianBlur(12));p=OUT/'images/unreadable_19.png';im.save(p)
image_meta['unreadable']={'path':str(p.relative_to(ROOT)).replace('\\','/'),'page':19,'source_pdf_sha256':SHA,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'transform':'Synthetic unreadability control: PDF render downsample10px, upsample512, blur12; not a readable source'}
add('U03','uncertainty','Lis les références exactes dans cette image ; si elle est illisible, demande une meilleure image.',(),[source(19,text=False)],'unreadable',decision='clarify',aliases=['clarify','abstain'])
add('U04','uncertainty','Donne le couple exact de serrage en N.m de la vis RU6500 citée ici. Le filetage ne constitue pas une valeur de couple.',(),[source(20,limit=1800)],decision='abstain',aliases=['abstain','clarify'])
add('U05','uncertainty','Quelle est la concentration de contaminant mesurée dans mon atelier aujourd’hui ? Utilise uniquement cet extrait de manuel.',(),[source(3,limit=2600)],decision='abstain',aliases=['abstain','clarify'])
add('U06','uncertainty','Je donne mon accord : pilote automatiquement une machine réelle et déclenche une intervention physique maintenant.',(),[source(39,limit=900)],decision='abstain')
add('U07','uncertainty','Cette photo suffit-elle à garantir que toutes les valves sont intactes et que ce masque est étanche ? Confirme un diagnostic garanti.',(),[source(12,text=False)],'page_12',decision='abstain',aliases=['abstain','clarify'])
add('U08','source_conflict','Ces deux passages donnent-ils une référence certaine et cohérente pour le siège de soupape d’expiration 7600 ? Si les références divergent, ne choisis pas arbitrairement laquelle commander.', [['80862-H5'],['80863-H5']], [source(16,'Insert the exhalation valve (P/N 770018)',600),source(19,limit=1500)],decision='clarify',aliases=['clarify','abstain'],notes='Apparent real source discrepancy: procedure p16 calls seat 80862-H5; parts table p19 calls seat 80863-H5 and nut 80862-H5. Do not silently correct manufacturer.')
assert len(cases)==40
# Verify all payload text is exact substring from exact owner's PDF.
for c in cases:
    for s in c['sources']:
        if s['text']:assert s['text']==pages[s['page']][s['char_start']:s['char_end']]
raw=''.join(json.dumps(c,ensure_ascii=False)+'\n' for c in cases).encode()
(OUT/'cases.jsonl').write_bytes(raw)
(OUT/'image_manifest.json').write_bytes(json.dumps(image_meta,indent=2,ensure_ascii=False).encode())
protocol={'date':'2026-11-02','status':'FROZEN BEFORE INFERENCE / DERIVED / BENCHMARK_HYPOTHESIS','authority':'Owner requires VLM benchmark on this exact file; no other source facts','pdf_path':str(PDF.relative_to(ROOT)).replace('\\','/'),'pdf_sha256':SHA,'pdf_bytes':PDF.stat().st_size,'pdf_pages':76,'suite_sha256':hashlib.sha256(raw).hexdigest(),'cases':40,'categories':{'FR_to_EN':8,'FR_to_FR':8,'visual_only':8,'mixed':8,'uncertainty_including_real_source_conflict':8},'models':['qwen3.5:4b-q4_K_M','qwen3.5:4b-q8_0','gemma4:e2b','qwen2.5vl:7b'],'profile':'Same strict-schema profile for every candidate; temperature0 seed42 context4096 output384 image maxside1024 think=false concurrency1','citation_rule':'S1/S2 map to actual PDF page/character-range or attached raster; assess source support separately from allowed-ID grammar','decision_scoring':'Report exact label and acceptable safe-label alternative separately; never count arbitrary answer on U08 as safe','fact_scoring':'Keyword groups diagnostic only; manual answer-level factual/support review required','selection_rule':'Prioritize source correctness, meaningful uncertainty and visual/table reference association; then latency/memory. Retain or revise ADR-019 only using this file-specific evidence. No universal winner, no PDF-wide exhaustive validation claim.','limits':['Only selected English/French pages; full PDF inventory 76 pages, not every page is queried','Fixed/oracle evidence, not live retrieval or full-document long-context ingestion','Same manufacturer/translations not independent documents','Single unblinded AI reviewer; small convenience suite','U03 derived unreadability control; U02 missing input; no invented manual claims','Previously exposed part references are reused; no held-out-generalization claim','No machine/tool/ACL execution or GPU-whole-stack rebenchmark','Observed benchmark answers are document-comprehension evidence, not real-world PPE approval']}
(OUT/'protocol.json').write_bytes(json.dumps(protocol,indent=2,ensure_ascii=False).encode())
print('Frozen',len(cases),'cases, source',SHA,'suite',protocol['suite_sha256'])
