"""Isolated bounded PDF extraction worker. stdout never contains source text."""
import base64
import gc
import hashlib
import json
import os
from pathlib import Path
from contextlib import closing, contextmanager, ExitStack
import sys
import time

from maintidoc.config import get_runtime_settings
from .model import Config, IngestionError, digest
from .chunking import bind_catalogue_rows
from .page_cpu import prepare_pages
from .job_guard import install_job_guard
from .layout_geometry import bind_adaptive_catalogue_rows
from .heading_geometry import assess_heading
from .table_quality import assess_table
from .text_normalization import normalize_search_text


def resolve_ocr_model(config):
    """Resolve OCR assets inside the authorized model root."""
    try:
        settings = get_runtime_settings()
        return settings.validate_model_path(config.model_dir)
    except (ValueError, TypeError, OSError, RuntimeError):
        raise IngestionError("MODEL_UNAVAILABLE") from None


def configure_ocr_environment(model_dir):
    """Configure offline caches before importing ML libraries."""
    try:
        settings = get_runtime_settings()
        model_dir = settings.validate_model_path(model_dir)
        environment = settings.offline_environment()
    except (ValueError, TypeError, OSError, RuntimeError):
        raise IngestionError("MODEL_UNAVAILABLE") from None

    # Preserve the existing docTR-specific cache behavior.
    environment.update(
        DOCTR_CACHE_DIR=str(model_dir),
        TORCH_HOME=str(model_dir),
    )

    os.environ.update(environment)


def ocr_image(image_bytes, config):
    model_dir = resolve_ocr_model(config)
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
    configure_ocr_environment(model_dir)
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


@contextmanager
def reusable_ocr(config):
    model_dir = resolve_ocr_model(config)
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
    configure_ocr_environment(model_dir)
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

    with FileLock(str(lock), timeout=10):
        model = None

        def predict(image_bytes):
            nonlocal model

            for attempt in range(2):
                reused = model is not None
                load_seconds = 0.0

                try:
                    if model is None:
                        started = time.monotonic()

                        model = ocr_predictor(
                            det_arch='db_resnet50',
                            reco_arch='crnn_vgg16_bn',
                            pretrained=False,
                            pretrained_backbone=False
                        ).cuda().eval()

                        model.det_predictor.model.load_state_dict(
                            torch.load(
                                model_dir / weights[0][0],
                                map_location='cuda',
                                weights_only=True
                            )
                        )

                        model.reco_predictor.model.load_state_dict(
                            torch.load(
                                model_dir / weights[1][0],
                                map_location='cuda',
                                weights_only=True
                            )
                        )

                        torch.cuda.synchronize()
                        load_seconds = time.monotonic() - started

                    started = time.monotonic()

                    with torch.inference_mode():
                        result = model(
                            DocumentFile.from_images(image_bytes)
                        ).export()

                    torch.cuda.synchronize()

                    return result, dict(
                        weights=hashes,
                        doctr=doctr.__version__,
                        torch=torch.__version__,
                        device=torch.cuda.get_device_name(0),
                        peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                        model_reused=reused,
                        model_load_seconds=load_seconds,
                        inference_seconds=time.monotonic()-started,
                        retries=attempt
                    )

                except torch.cuda.OutOfMemoryError:
                    model = None
                    gc.collect()
                    torch.cuda.empty_cache()

                    if attempt:
                        raise IngestionError('OCR_FAILED') from None

            raise IngestionError('OCR_FAILED')

        try:
            yield predict
        finally:
            model = None
            gc.collect()
            torch.cuda.empty_cache()



class BoundedArtifacts(dict):
    def __init__(self, limit):
        super().__init__()
        self.limit = limit
        self.total = 0

    def __setitem__(self, key, value):
        total = self.total - len(self.get(key, "")) + len(value)

        if total > self.limit:
            raise IngestionError("RESOURCE_LIMIT")

        super().__setitem__(key, value)
        self.total = total


class BoundedWriter:
    def __init__(self, stream, limit):
        self.stream = stream
        self.limit = limit
        self.total = 0

    def write(self, text):
        raw = text.encode("utf-8")

        if self.total + len(raw) > self.limit:
            raise IngestionError("RESOURCE_LIMIT")

        self.stream.write(raw)
        self.total += len(raw)


def extract(path, config, *, cpu_workers=1, reuse_ocr=False):
    import pymupdf
    started=time.monotonic()
    try:
        doc=pymupdf.open(path)
    except Exception:
        raise IngestionError('INVALID_PDF') from None
    with doc, closing(prepare_pages(
        doc, path, config, cpu_workers,
        started + config.timeout_seconds
    )) as prepared_pages, ExitStack() as resources:
        if not doc.is_pdf or doc.needs_pass or not len(doc):
            raise IngestionError('INVALID_PDF')
        if len(doc)>config.max_pages:
            raise IngestionError('RESOURCE_LIMIT')
        pages=[];elements=[];artifacts=BoundedArtifacts(config.max_result_bytes);warnings=[];ocr_meta=[];heading=None
        pending_rows = []
        ocr_predict = None

        for prepared in prepared_pages:
            number = prepared["number"]

            if time.monotonic()-started>config.timeout_seconds:
                raise IngestionError('RESOURCE_LIMIT')

            pages.append(dict(
                page=number,
                width=prepared["width"],
                height=prepared["height"],
                rotation=prepared["rotation"]
            ))

            image = prepared["image"]
            key=f'p{number}-page.png'
            artifacts[key]=base64.b64encode(image).decode()
            def add(kind,text,bbox,method='native',asset=key,extra=None):
                element_id=f'p{number}-{kind}-{len(elements)+1}'
                e=dict(page=number,element_id=element_id,element_type=kind,text=text,bbox=list(bbox),
                       coordinate_space='pdf_points_top_left',extraction_method=method,
                       asset=asset,asset_sha256=digest(base64.b64decode(artifacts[asset])),
                       section_anchor=heading)
                if extra:e.update(extra)
                elements.append(e)
                return element_id

            page_id=add(
                'page','',prepared["bbox"],
                extra={'render_dpi':config.render_dpi}
            )

            if prepared["native"]:
                blocks=prepared["blocks"]
                spans=[sp for block in blocks if block['type']==0 for line in block['lines'] for sp in line['spans'] if sp['text'].strip()]
                sizes=sorted(sp['size'] for sp in spans)
                median=sizes[len(sizes)//2] if sizes else 12
                for block in blocks:
                    if block['type']!=0:continue
                    text='\n'.join(''.join(sp['text'] for sp in line['spans']) for line in block['lines']).strip()
                    if not text:continue
                    if config.enhanced_layout and not prepared["rotation"]:
                        is_heading, _ = assess_heading(
                            block, median, prepared["bbox"], number
                        )
                    else:
                        is_heading = any(
                            sp['size'] >= median * 1.3
                            for line in block['lines']
                            for sp in line['spans']
                        )
                    if is_heading:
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
                    records = bind_catalogue_rows(
                        prepared["words"], parents
                    )

                    if config.enhanced_layout and not prepared["rotation"]:
                        adaptive = bind_adaptive_catalogue_rows(
                            prepared["words"], parents
                        )

                        def record_key(record):
                            return json.dumps(
                                record, sort_keys=True,
                                ensure_ascii=False
                            )

                        legacy_keys = {
                            record_key(r) for r in records
                        }
                        adaptive_keys = {
                            record_key(r) for r in adaptive
                        }

                        if legacy_keys <= adaptive_keys:
                            records = adaptive

                    pending_rows.extend(records)

                for table in prepared["tables"]:
                    cells = table["cells"]

                    add(
                        'table',
                        '\n'.join(
                            ' | '.join(v or '' for v in row)
                            for row in cells
                        ),
                        table["bbox"],
                        extra={
                            'cells': cells,
                            **(
                                {'table_quality': assess_table(cells)}
                                if config.enhanced_layout else {}
                            )
                        }
                    )

                if prepared["table_error"]:
                    warnings.append(dict(
                        page=number,
                        code='TABLE_STRUCTURE_UNAVAILABLE'
                    ))

                for figure in prepared["figures"]:
                    xref = figure["xref"]
                    name = f'p{number}-image-{xref}.{figure["ext"]}'

                    artifacts[name] = base64.b64encode(
                        figure["image"]
                    ).decode()

                    add(
                        'figure','',figure["bbox"],
                        asset=name,
                        extra={'identification':'embedded_image_only'}
                    )
            else:
                if reuse_ocr:
                    if ocr_predict is None:
                        ocr_predict = resources.enter_context(
                            reusable_ocr(config)
                        )
                    result, meta = ocr_predict(image)
                else:
                    result, meta = ocr_image(image, config)

                ocr_meta.append(dict(page=number, **meta))
                lines=0
                for block in result['pages'][0]['blocks']:
                    for line in block['lines']:
                        words=line['words'];text=' '.join(w['value'] for w in words).strip()
                        if not text:continue
                        (x0,y0),(x1,y1)=line['geometry']
                        add('ocr_text',text,(x0*prepared["width"],y0*prepared["height"],x1*prepared["width"],y1*prepared["height"]),
                            method='doctr',extra={'parent_element_id':page_id})
                        lines+=1
                if not lines:raise IngestionError('OCR_FAILED')
        for row in pending_rows:
            row["element_id"] = (
                f'p{row["page"]}-paragraph-{len(elements)+1}'
            )
            elements.append(row)

        if config.enhanced_layout:
            for element in elements:
                if element["element_type"] in {
                    "paragraph", "ocr_text"
                }:
                    element["normalized_text"] = normalize_search_text(
                        element["text"]
                    )

                if element["element_type"] == "ocr_text":
                    element["ocr_quality"] = "UNVERIFIED_OCR"

        return dict(pages=pages,elements=elements,artifacts=artifacts,warnings=warnings,
                    extraction=dict(pymupdf=pymupdf.VersionBind,ocr=ocr_meta,seconds=time.monotonic()-started))



def main():
    request = Path(sys.argv[1])
    output = Path(sys.argv[2])

    try:
        payload = json.loads(
            request.read_text(encoding="utf-8")
        )

        config = Config(**payload["config"])
        config.validate()

        protected = False
        workers = 1
        reuse = False

        if config.optimized_extraction:
            protected = install_job_guard(
                config.job_memory_bytes
            )

            if protected:
                import pymupdf

                try:
                    pdf = pymupdf.open(payload["path"])
                except Exception:
                    raise IngestionError("INVALID_PDF") from None

                with pdf:
                    workers = 2 if len(pdf) >= 16 else 1

                reuse = True

        result = extract(
            payload["path"],
            config,
            cpu_workers=workers,
            reuse_ocr=reuse
        )

        result["extraction"].update(
            cpu_workers=workers,
            ocr_reuse_enabled=reuse,
            job_protected=protected
        )

        with output.open("wb") as stream:
            json.dump(
                result,
                BoundedWriter(
                    stream, config.max_result_bytes
                ),
                ensure_ascii=False
            )

    except IngestionError as error:
        output.write_text(
            json.dumps({"error": error.code}),
            encoding="utf-8"
        )

    except MemoryError:
        output.write_text(
            '{"error":"RESOURCE_LIMIT"}',
            encoding="utf-8"
        )

    except Exception:
        output.write_text(
            '{"error":"EXTRACTION_FAILED"}',
            encoding="utf-8"
        )


if __name__=='__main__':main()
