"""Isolated bounded PDF extraction worker. stdout never contains source text."""
import base64
import gc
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
from .regional_ocr import novel_line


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
    with reusable_ocr(config) as predict:
        return predict(image_bytes)


@contextmanager
def reusable_ocr(config):
    setup_started = time.monotonic()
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
    lock = get_runtime_settings().gpu_lock
    lock.parent.mkdir(exist_ok=True)
    setup_seconds = time.monotonic() - setup_started

    with FileLock(str(lock), timeout=10):
        model = None

        def predict(image_bytes):
            nonlocal model

            for attempt in range(2):
                reused = model is not None
                load_seconds = 0.0
                transfer_seconds = 0.0

                try:
                    if model is None:
                        if not attempt:
                            torch.cuda.reset_peak_memory_stats()
                        started = time.monotonic()

                        model = ocr_predictor(
                            det_arch='db_resnet50',
                            reco_arch='crnn_vgg16_bn',
                            pretrained=False,
                            pretrained_backbone=False
                        )
                        load_seconds = time.monotonic() - started

                        started = time.monotonic()
                        model.cuda().eval()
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
                        transfer_seconds = time.monotonic() - started

                    started = time.monotonic()
                    images = DocumentFile.from_images(image_bytes)
                    preparation_seconds = time.monotonic() - started
                    started = time.monotonic()
                    with torch.inference_mode():
                        prediction = model(images)
                    torch.cuda.synchronize()
                    inference_seconds = time.monotonic() - started
                    started = time.monotonic()
                    result = prediction.export()
                    normalization_seconds = time.monotonic() - started

                    return result, dict(
                        weights=hashes,
                        doctr=doctr.__version__,
                        torch=torch.__version__,
                        device=torch.cuda.get_device_name(0),
                        peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                        model_reused=reused,
                        model_load_seconds=load_seconds,
                        model_setup_seconds=0.0 if reused else setup_seconds,
                        model_transfer_and_load_seconds=transfer_seconds,
                        image_preparation_seconds=preparation_seconds,
                        inference_seconds=inference_seconds,
                        normalization_seconds=normalization_seconds,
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
        self.hashes = {}
        self.seconds = 0.0

    def register(self, key, data):
        """Record the wire representation and digest of the same bytes."""
        started = time.monotonic()
        total = self.total + 4 * ((len(data) + 2) // 3)

        if total > self.limit:
            raise IngestionError("RESOURCE_LIMIT")

        self.hashes[key] = digest(data)
        self[key] = base64.b64encode(data).decode("ascii")
        self.total = total
        self.seconds += time.monotonic() - started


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


def reading_position(bbox):
    return bbox[1], bbox[0]


def ocr_lines(result, bbox):
    left, top, right, bottom = bbox
    width, height = right - left, bottom - top
    for block in result["pages"][0]["blocks"]:
        for line in block["lines"]:
            text = " ".join(word["value"] for word in line["words"]).strip()
            if text:
                (x0, y0), (x1, y1) = line["geometry"]
                yield text, (left + x0 * width, top + y0 * height,
                             left + x1 * width, top + y1 * height)


def extract(path, config, *, cpu_workers=1, reuse_ocr=False):
    import pymupdf
    from . import structure
    # Read lazily: an unreadable/repaired PDF is refused before any config use.
    structural = getattr(config, 'schema_revision', None) == structure.SCHEMA
    started=time.monotonic()
    try:
        doc=pymupdf.open(path)
        if getattr(doc,'is_repaired',False):
            doc.close()
            raise IngestionError('INVALID_PDF')
    except IngestionError:
        raise
    except Exception:
        raise IngestionError('INVALID_PDF') from None
    parse_seconds = time.monotonic() - started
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
        timings = dict(pdf_open_seconds=parse_seconds, render_seconds=0.0,
                       table_seconds=0.0, native_text_seconds=0.0,
                       chunk_seconds=0.0)

        def run_ocr(image):
            nonlocal ocr_predict
            if not reuse_ocr:
                return ocr_image(image, config)
            if ocr_predict is None:
                ocr_predict = resources.enter_context(reusable_ocr(config))
            return ocr_predict(image)

        for prepared in prepared_pages:
            number = prepared["number"]
            for stage, seconds in prepared["timings"].items():
                timings[stage] += seconds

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
            artifacts.register(key, image)
            def add(kind,text,bbox,method='native',asset=key,extra=None):
                element_id=f'p{number}-{kind}-{len(elements)+1}'
                e=dict(page=number,element_id=element_id,element_type=kind,text=text,bbox=list(bbox),
                       coordinate_space='pdf_points_top_left',extraction_method=method,
                       asset=asset,asset_sha256=artifacts.hashes[asset],
                       section_anchor=heading)
                if extra:e.update(extra)
                elements.append(e)
                return element_id

            page_id=add(
                'page','',prepared["bbox"],
                extra={'render_dpi':config.render_dpi}
            )

            # Preserve vector proposals as page-level evidence.
            # They are not independently published as verified figures.
            if config.enhanced_layout:
                proposals = []

                for index, candidate in enumerate(
                    prepared.get("vector_candidates", []),
                    start=1,
                ):
                    if time.monotonic()-started > config.timeout_seconds:
                        raise IngestionError("RESOURCE_LIMIT")

                    mode = candidate["mode"]

                    if mode == "REGION_CROP":
                        name = f'p{number}-vector-{index}.png'
                        artifacts.register(name, candidate["image"])

                    elif mode == "PAGE_FALLBACK":
                        name = key

                    else:
                        continue

                    metadata = {
                        field: candidate[field]
                        for field in (
                            "bbox",
                            "vector_bbox",
                            "paths",
                            "operations",
                            "coverage",
                            "mode",
                            "identification",
                        )
                    }

                    metadata.update(
                        page=number,
                        parent_element_id=page_id,
                        coordinate_space="pdf_points_top_left",
                        artifact_name=name,
                        artifact_sha256=artifacts.hashes[name],
                        render_dpi=config.render_dpi,
                        verified=False,
                        auto_publish=False,
                    )

                    if mode == "REGION_CROP":
                        metadata.update(
                            width=candidate["width"],
                            height=candidate["height"],
                        )

                    proposals.append(metadata)

                if proposals:
                    elements[-1]["vector_candidates"] = proposals

            if prepared["native"]:
                chunk_started = time.monotonic()
                paragraph_start = len(elements)
                page_anchor = heading
                blocks=prepared["blocks"]
                spans=[sp for block in blocks if block['type']==0 for line in block['lines'] for sp in line['spans'] if sp['text'].strip()]
                sizes=sorted(sp['size'] for sp in spans)
                median=sizes[len(sizes)//2] if sizes else 12
                if structural:
                    prepared["tables"] = structure.split_repeated_tables(prepared["tables"])
                accepted = [table for table in prepared["tables"]
                            if structural and structure.structured_table(table)
                            and not assess_table(table["cells"])["flags"]]
                if structural:
                    native_bbox = prepared["native_bbox"]
                    for text, bbox, extra in structure.native_units(
                        blocks, accepted, native_bbox, number, min(config.chunk_chars, 1600)
                    ):
                        height = native_bbox[3] - native_bbox[1]
                        extra["banner_candidate"] = (
                            len(text) <= 180 and "\n" not in text and (
                                bbox[3] <= native_bbox[1] + height * .08
                                or bbox[1] >= native_bbox[3] - height * .08
                            )
                        )
                        add("paragraph", text, bbox, extra=extra)
                for block in (() if structural else blocks):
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

                    pending_rows.extend(
                        row for row in records
                        if not structural or not any(
                            structure._inside(row["bbox"], table["bbox"]) for table in accepted
                        )
                    )

                timings["chunk_seconds"] += time.monotonic() - chunk_started
                if prepared.get("ocr_regions"):
                    native_paragraphs = elements[paragraph_start:]
                    previous = []
                    for index, region in enumerate(prepared["ocr_regions"], 1):
                        if time.monotonic() - started > config.timeout_seconds:
                            raise IngestionError("RESOURCE_LIMIT")
                        result, meta = run_ocr(region["image"])
                        ocr_meta.append(dict(page=number, region=index, **meta))
                        name = f"p{number}-ocr-{index}.png"
                        for text, bbox in ocr_lines(result, region["bbox"]):
                            if not novel_line(bbox, prepared["words"], previous):
                                continue
                            if name not in artifacts:
                                artifacts.register(name, region["image"])
                            previous.append(bbox)
                            preceding = [
                                item for item in native_paragraphs
                                if reading_position(item["bbox"]) <= reading_position(bbox)
                            ]
                            add("ocr_text", text, bbox, method="doctr", asset=name,
                                extra={"parent_element_id": page_id,
                                       "ocr_region_bbox": region["bbox"],
                                       "section_anchor": max(
                                           preceding, key=lambda item: reading_position(item["bbox"])
                                       )["section_anchor"] if preceding else page_anchor})
                    if not structural:
                        elements[paragraph_start:] = sorted(
                            elements[paragraph_start:], key=lambda item: reading_position(item["bbox"])
                        )

                for table in prepared["tables"]:
                    cells = table["cells"]

                    table_id = add(
                        'table',
                        '\n'.join(
                            ' | '.join(v or '' for v in row)
                            for row in cells
                        ),
                        table["bbox"],
                        extra={
                            'cells': cells,
                            **(
                                {
                                    'cell_bboxes': table['cell_bboxes'],
                                    'table_detection': table['table_detection'],
                                }
                                if table.get('table_detection') == 'borderless_geometry'
                                else {}
                            ),
                            **(
                                {'table_quality': assess_table(cells)}
                                if config.enhanced_layout else {}
                            )
                        }
                    )
                    if structural and table in accepted:
                        header = structure.table_header(table)
                        elements[-1].update(
                            chunk_kind="structured_table", table_header=header,
                            cell_bboxes=table["cell_bboxes"], table_series_id=table_id,
                            table_detection=table["table_detection"],
                        )
                        if "physical_table_bbox" in table:
                            elements[-1]["physical_table_bbox"] = table["physical_table_bbox"]
                        header_id = None
                        for index, (row, boxes) in enumerate(zip(cells, table["cell_bboxes"])):
                            is_header = bool(header) and index == 0
                            row_id = add(
                                "paragraph", " | ".join(v or "" for v in row),
                                structure._box([b for b in boxes if b]),
                                extra={"chunk_kind": "table_header" if is_header else "table_row",
                                       "table_parent_id": table_id, "table_row": index + 1,
                                       "cells": row, "cell_bboxes": boxes,
                                       "table_header": [] if is_header else header,
                                       "table_header_id": header_id},
                            )
                            if is_header:
                                header_id = row_id
                    elif structural:
                        # Weak table hypotheses remain inspectable. The original
                        # native blocks carry retrieval evidence for these regions.
                        elements[-1]["chunk_kind"] = "unverified_table"

                if prepared["table_error"]:
                    warnings.append(dict(
                        page=number,
                        code='TABLE_STRUCTURE_UNAVAILABLE'
                    ))

                for figure in prepared["figures"]:
                    xref = figure["xref"]
                    name = f'p{number}-image-{xref}.{figure["ext"]}'

                    if name not in artifacts:
                        artifacts.register(name, figure["image"])

                    add(
                        'figure','',figure["bbox"],
                        asset=name,
                        extra={'identification':'embedded_image_only'}
                    )
            else:
                result, meta = run_ocr(image)
                ocr_meta.append(dict(page=number, **meta))
                lines = list(ocr_lines(result, prepared["bbox"]))
                if not lines:
                    raise IngestionError('OCR_FAILED')
                for text, bbox in lines:
                    add("ocr_text", text, bbox, method="doctr", extra={"parent_element_id": page_id})
            if time.monotonic() - started > config.timeout_seconds:
                raise IngestionError("RESOURCE_LIMIT")
        for row in pending_rows:
            row["element_id"] = (
                f'p{row["page"]}-paragraph-{len(elements)+1}'
            )
            elements.append(row)

        if structural:
            structure.finalize(elements, pages, (doc.metadata.get("title") or "").strip()[:256])
            rotations = {page["page"]: doc[page["page"] - 1].rotation_matrix
                         for page in pages if page["rotation"]}
            for item in elements:
                matrix = rotations.get(item["page"])
                if matrix is not None and item["extraction_method"] == "native" and item["element_type"] != "page":
                    item["bbox"] = list(pymupdf.Rect(item["bbox"]) * matrix)
                    if "cell_bboxes" in item:
                        def rotate_cell(cell):
                            return list(pymupdf.Rect(cell) * matrix) if cell else None
                        if item["element_type"] == "table":
                            item["cell_bboxes"] = [[rotate_cell(cell) for cell in row]
                                                   for row in item["cell_bboxes"]]
                        else:
                            item["cell_bboxes"] = [rotate_cell(cell) for cell in item["cell_bboxes"]]
                    if "physical_table_bbox" in item:
                        item["physical_table_bbox"] = list(pymupdf.Rect(item["physical_table_bbox"]) * matrix)
                for field in ("cell_bboxes", "vector_candidates", "ocr_region_bbox", "table_quality",
                              "physical_table_bbox"):
                    if field in item:
                        item[field] = structure.stable_geometry(item[field])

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
                    extraction=dict(pymupdf=pymupdf.VersionBind,ocr=ocr_meta,
                                    artifact_seconds=artifacts.seconds,seconds=time.monotonic()-started,
                                    stage_seconds=timings))



def main():
    from .structure import SCHEMA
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

        if config.optimized_extraction or config.schema_revision == SCHEMA:
            protected = install_job_guard(
                config.job_memory_bytes
            )

            if protected:
                import pymupdf

                try:
                    pdf = pymupdf.open(payload["path"])
                    if getattr(pdf, 'is_repaired', False):
                        pdf.close()
                        raise IngestionError("INVALID_PDF")
                except IngestionError:
                    raise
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
