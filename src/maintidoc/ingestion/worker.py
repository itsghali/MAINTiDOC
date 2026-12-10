"""Isolated bounded PDF extraction worker. stdout never contains source text."""
import base64
import gc
import hashlib
import json
import os
from pathlib import Path
import sys
import time

from .model import Config, IngestionError, digest
from .chunking import bind_catalogue_rows


def ocr_image(image_bytes, config):
    model_dir=Path(config.model_dir).resolve()
    if not model_dir.is_relative_to(Path('D:/models').resolve()):
        raise IngestionError('MODEL_UNAVAILABLE')
    weights=[('db_resnet50-79bd7d70.pt','79bd7d70'),('crnn_vgg16_bn-0417f351.pt','0417f351')]
    hashes={}
    for name,prefix in weights:
        path=model_dir/name
        if not path.is_file():
            raise IngestionError('MODEL_UNAVAILABLE')
        sha=digest(path.read_bytes())
        if not sha.startswith(prefix):
            raise IngestionError('MODEL_UNAVAILABLE')
        hashes[name]=sha
    # Set all model cache roots BEFORE importing libraries; never pretrained downloads.
    os.environ.update(DOCTR_CACHE_DIR=str(model_dir),TORCH_HOME=str(model_dir),
                      HF_HOME='D:/models/huggingface',HF_HUB_CACHE='D:/models/huggingface/hub',
                      HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
    import torch
    if not torch.cuda.is_available():
        raise IngestionError('MODEL_UNAVAILABLE')
    from filelock import FileLock
    import doctr
    from doctr.models import ocr_predictor
    from doctr.io import DocumentFile
    if doctr.__version__.lstrip('v')!='1.1.0':
        raise IngestionError('MODEL_UNAVAILABLE')
    lock=Path('D:/models/locks/maintidoc-gpu.lock');lock.parent.mkdir(exist_ok=True)
    with FileLock(str(lock),timeout=10):
        for attempt in range(2):
            model=None
            try:
                model=ocr_predictor(det_arch='db_resnet50',reco_arch='crnn_vgg16_bn',
                                    pretrained=False,pretrained_backbone=False).cuda().eval()
                model.det_predictor.model.load_state_dict(torch.load(model_dir/weights[0][0],map_location='cuda',weights_only=True))
                model.reco_predictor.model.load_state_dict(torch.load(model_dir/weights[1][0],map_location='cuda',weights_only=True))
                with torch.inference_mode():
                    result=model(DocumentFile.from_images(image_bytes)).export()
                return result,dict(weights=hashes,doctr=doctr.__version__,torch=torch.__version__,
                                   device=torch.cuda.get_device_name(0),peak_allocated_bytes=torch.cuda.max_memory_allocated())
            except torch.cuda.OutOfMemoryError:
                if attempt:raise IngestionError('OCR_FAILED') from None
            finally:
                del model
                gc.collect();torch.cuda.empty_cache()
    raise IngestionError('OCR_FAILED')


def extract(path, config):
    import pymupdf
    started=time.monotonic()
    try:
        doc=pymupdf.open(path)
    except Exception:
        raise IngestionError('INVALID_PDF') from None
    with doc:
        if not doc.is_pdf or doc.needs_pass or not len(doc):
            raise IngestionError('INVALID_PDF')
        if len(doc)>config.max_pages:
            raise IngestionError('RESOURCE_LIMIT')
        pages=[];elements=[];artifacts={};warnings=[];ocr_meta=[];heading=None
        pending_rows = []
        for number,page in enumerate(doc,1):
            if time.monotonic()-started>config.timeout_seconds:
                raise IngestionError('RESOURCE_LIMIT')
            scale=config.render_dpi/72
            if int(page.rect.width*scale+1)*int(page.rect.height*scale+1)>config.max_pixels:
                raise IngestionError('RESOURCE_LIMIT')
            pages.append(dict(page=number,width=page.rect.width,height=page.rect.height,rotation=page.rotation))
            image=page.get_pixmap(dpi=config.render_dpi,alpha=False).tobytes('png')
            key=f'p{number}-page.png';artifacts[key]=base64.b64encode(image).decode()
            def add(kind,text,bbox,method='native',asset=key,extra=None):
                element_id=f'p{number}-{kind}-{len(elements)+1}'
                e=dict(page=number,element_id=element_id,element_type=kind,text=text,bbox=list(bbox),
                       coordinate_space='pdf_points_top_left',extraction_method=method,
                       asset=asset,asset_sha256=digest(base64.b64decode(artifacts[asset])),
                       section_anchor=heading)
                if extra:e.update(extra)
                elements.append(e)
                return element_id
            page_id=add('page','',page.rect,extra={'render_dpi':config.render_dpi})
            raw=page.get_text().strip()
            native=len(''.join(c for c in raw if c.isalnum()))>=config.native_min_chars
            if native:
                blocks=page.get_text('dict',flags=pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES)['blocks']
                spans=[sp for block in blocks if block['type']==0 for line in block['lines'] for sp in line['spans'] if sp['text'].strip()]
                sizes=sorted(sp['size'] for sp in spans)
                median=sizes[len(sizes)//2] if sizes else 12
                for block in blocks:
                    if block['type']!=0:continue
                    text='\n'.join(''.join(sp['text'] for sp in line['spans']) for line in block['lines']).strip()
                    if not text:continue
                    if any(sp['size']>=median*1.3 for line in block['lines'] for sp in line['spans']):
                        heading=dict(page=number,text=text)
                    # Deterministic nonoverlapping chunks within one source block/page.
                    for start in range(0,len(text),config.chunk_chars):
                        add('paragraph',text[start:start+config.chunk_chars],block['bbox'],extra={'source_char_start':start})
                if config.structural_catalogue_rows:
                    parents = [
                        e for e in elements
                        if e["page"] == number
                        and e["element_type"] == "paragraph"
                    ]
                    pending_rows.extend(
                        bind_catalogue_rows(
                            page.get_text("words"), parents
                        )
                    )
                try:
                    tables=page.find_tables(use_layout=False).tables
                    for table in tables:
                        cells=[[page.get_textbox(pymupdf.Rect(cell)).strip() if cell else None
                                for cell in row.cells] for row in table.rows]
                        add('table','\n'.join(' | '.join(v or '' for v in row) for row in cells),table.bbox,extra={'cells':cells})
                except Exception:
                    warnings.append(dict(page=number,code='TABLE_STRUCTURE_UNAVAILABLE'))
                for info in page.get_image_info(xrefs=True):
                    xref=info.get('xref',0)
                    if info['width']*info['height']>config.max_pixels:
                        raise IngestionError('RESOURCE_LIMIT')
                    if xref:
                        original=doc.extract_image(xref)
                        name=f'p{number}-image-{xref}.{original["ext"]}'
                        artifacts[name]=base64.b64encode(original['image']).decode()
                        add('figure','',info['bbox'],asset=name,extra={'identification':'embedded_image_only'})
            else:
                result,meta=ocr_image(image,config);ocr_meta.append(dict(page=number,**meta))
                lines=0
                for block in result['pages'][0]['blocks']:
                    for line in block['lines']:
                        words=line['words'];text=' '.join(w['value'] for w in words).strip()
                        if not text:continue
                        (x0,y0),(x1,y1)=line['geometry']
                        add('ocr_text',text,(x0*page.rect.width,y0*page.rect.height,x1*page.rect.width,y1*page.rect.height),
                            method='doctr',extra={'parent_element_id':page_id})
                        lines+=1
                if not lines:raise IngestionError('OCR_FAILED')
        for row in pending_rows:
            row["element_id"] = (
                f'p{row["page"]}-paragraph-{len(elements)+1}'
            )
            elements.append(row)
        return dict(pages=pages,elements=elements,artifacts=artifacts,warnings=warnings,
                    extraction=dict(pymupdf=pymupdf.VersionBind,ocr=ocr_meta,seconds=time.monotonic()-started))


def main():
    request=Path(sys.argv[1]);output=Path(sys.argv[2])
    payload=json.loads(request.read_text(encoding='utf-8'))
    try:
        result=extract(payload['path'],Config(**payload['config']))
    except IngestionError as e:
        result={'error':e.code}
    except Exception:
        result={'error':'EXTRACTION_FAILED'}
    output.write_text(json.dumps(result,ensure_ascii=False),encoding='utf-8')


if __name__=='__main__':main()
