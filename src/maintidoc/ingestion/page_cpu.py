from collections import deque
from concurrent.futures import ProcessPoolExecutor
import time

from .model import IngestionError
from .table_geometry import detect_borderless_tables
from .table_quality import assess_table
from .vector_geometry import detect_vector_region
from .structure import SCHEMA


def prepare_page(doc, page, config, deadline):
    import pymupdf

    if time.monotonic() > deadline:
        raise IngestionError("RESOURCE_LIMIT")

    number = page.number + 1
    structural = config.schema_revision == SCHEMA
    scale = config.render_dpi / 72

    if (
        int(page.rect.width * scale + 1)
        * int(page.rect.height * scale + 1)
        > config.max_pixels
    ):
        raise IngestionError("RESOURCE_LIMIT")

    started = time.monotonic()
    image = page.get_pixmap(
        dpi=config.render_dpi, alpha=False
    ).tobytes("png")
    rendering = time.monotonic() - started

    started = time.monotonic()
    text_page = page.get_textpage(
        flags=pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES
    )
    raw = page.get_text(textpage=text_page).strip()

    native = sum(
        c.isalnum() for c in raw
    ) >= config.native_min_chars
    if structural and raw and not page.get_image_info():
        native = any(c.isalnum() for c in raw)

    item = {
        "number": number,
        "width": page.rect.width,
        "height": page.rect.height,
        "rotation": page.rotation,
        "bbox": list(page.rect),
        "image": image,
        "native": native,
        "blocks": [],
        "words": [],
        "tables": [],
        "figures": [],
        "table_error": False,
        "timings": {"render_seconds": rendering, "table_seconds": 0.0},
    }

    if not native:
        item["timings"]["native_text_seconds"] = time.monotonic() - started
        return item

    item["blocks"] = page.get_text("dict", textpage=text_page)["blocks"]
    if structural:
        item["native_bbox"] = list(page.rect * page.derotation_matrix)

    if config.structural_catalogue_rows or config.enhanced_layout or config.optimized_extraction:
        item["words"] = page.get_text("words", textpage=text_page)
    item["timings"]["native_text_seconds"] = time.monotonic() - started

    started = time.monotonic()
    drawings = None
    try:
        paths = None if page.rotation else page.get_drawings()
        if config.enhanced_layout and paths is not None and len(paths) <= 10000:
            # The table finder can mutate the path dictionaries it receives.
            drawings = [{"bbox": list(path["rect"]), "operations": len(path["items"])}
                        for path in paths]
        # A line-based table cannot exist on a page without vector paths.
        rotation = page.rotation
        if structural and rotation:
            page.set_rotation(0)
        try:
            tables = page.find_tables(use_layout=False, paths=paths).tables if paths != [] else []
        finally:
            if structural and rotation:
                page.set_rotation(rotation)
        for table in tables:

            cells = [
                [
                    page.get_textbox(
                        pymupdf.Rect(cell), textpage=text_page
                    ).strip() if cell else None
                    for cell in row.cells
                ]
                for row in table.rows
            ]

            item["tables"].append({
                "cells": cells,
                "bbox": list(table.bbox)
            })
            if structural:
                item["tables"][-1].update(
                    cell_bboxes=[[list(cell) if cell else None for cell in row.cells]
                                 for row in table.rows],
                    header_names=list(table.header.names) if not table.header.external else [],
                    table_detection="ruled_geometry",
                )

    except Exception:
        item["table_error"] = True

    # Complement native extraction with conservative geometry.
    # Preserve legacy behavior unless enhanced layout is enabled.
    if config.enhanced_layout and (not page.rotation or structural):
        if time.monotonic() > deadline:
            raise IngestionError("RESOURCE_LIMIT")

        candidates = detect_borderless_tables(item["words"])

        for candidate in candidates:
            if time.monotonic() > deadline:
                raise IngestionError("RESOURCE_LIMIT")

            quality = assess_table(candidate["cells"])

            if quality["flags"]:
                continue

            rect = pymupdf.Rect(candidate["bbox"])

            if rect.is_empty or rect.is_infinite:
                continue

            if not pymupdf.Rect(item.get("native_bbox", list(page.rect))).contains(rect):
                continue

            duplicate = False

            for existing in item["tables"]:
                other = pymupdf.Rect(existing["bbox"])
                overlap = (rect & other).get_area()
                smaller = min(rect.get_area(), other.get_area())

                if smaller > 0 and overlap / smaller >= 0.5:
                    duplicate = True
                    break

            if duplicate:
                continue

            item["tables"].append({
                "cells": candidate["cells"],
                "bbox": candidate["bbox"],
                "cell_bboxes": candidate["cell_bboxes"],
                "table_detection": "borderless_geometry",
                **({"header_names": candidate["cells"][0]} if structural else {}),
            })

    item["timings"]["table_seconds"] = time.monotonic() - started

    # Generate bounded visual candidates without semantic certification.
    if config.enhanced_layout and not page.rotation:
        if time.monotonic() > deadline:
            raise IngestionError("RESOURCE_LIMIT")

        item["vector_candidates"] = []

        if drawings is not None:
            candidate = detect_vector_region(
                drawings,
                list(page.rect),
            )

            if candidate is not None:
                rect = pymupdf.Rect(candidate["bbox"])

                if (
                    not rect.is_empty
                    and not rect.is_infinite
                    and page.rect.contains(rect)
                ):
                    if candidate["mode"] == "REGION_CROP":
                        if time.monotonic() > deadline:
                            raise IngestionError("RESOURCE_LIMIT")

                        scale = config.render_dpi / 72.0
                        bounds = (
                            rect * pymupdf.Matrix(scale, scale)
                        ).irect

                        if bounds.width * bounds.height > config.max_pixels:
                            raise IngestionError("RESOURCE_LIMIT")

                        pixmap = page.get_pixmap(
                            dpi=config.render_dpi,
                            clip=rect,
                            alpha=False,
                        )

                        if pixmap.width * pixmap.height > config.max_pixels:
                            raise IngestionError("RESOURCE_LIMIT")

                        candidate["image"] = pixmap.tobytes("png")
                        candidate["width"] = pixmap.width
                        candidate["height"] = pixmap.height
                        candidate["dpi"] = config.render_dpi

                        if time.monotonic() > deadline:
                            raise IngestionError("RESOURCE_LIMIT")

                    item["vector_candidates"].append(candidate)

    image_info = page.get_image_info(xrefs=True)
    extracted = {}
    for info in image_info:

        if info["width"] * info["height"] > config.max_pixels:
            raise IngestionError("RESOURCE_LIMIT")

        xref = info.get("xref", 0)

        if xref:
            if xref not in extracted:
                extracted[xref] = doc.extract_image(xref)
            original = extracted[xref]

            item["figures"].append({
                "xref": xref,
                "bbox": list(info["bbox"]),
                "ext": original["ext"],
                "image": original["image"]
            })

    if (config.optimized_extraction or structural) and not page.rotation:
        from .regional_ocr import prepare_regions

        item["ocr_regions"] = prepare_regions(page, image_info, item["words"], config, deadline)
    if time.monotonic() > deadline:
        raise IngestionError("RESOURCE_LIMIT")
    return item


def prepare_batch(task):
    import pymupdf

    path, start, end, config, deadline = task

    with pymupdf.open(path) as doc:
        return [
            prepare_page(doc, doc[index], config, deadline)
            for index in range(start, end)
        ]


def prepare_pages(doc, path, config, workers, deadline):
    if type(workers) is not int or not 1 <= workers <= 4:
        raise IngestionError("INVALID_CONFIG")

    if workers == 1:
        for page in doc:
            yield prepare_page(doc, page, config, deadline)
        return

    batch_size = 8

    tasks = iter(
        (str(path), start, min(start + batch_size, len(doc)),
         config, deadline)
        for start in range(0, len(doc), batch_size)
    )

    with ProcessPoolExecutor(max_workers=workers) as pool:

        pending = deque()

        def submit_next():
            task = next(tasks, None)
            if task is not None:
                pending.append(pool.submit(prepare_batch, task))

        for _ in range(workers):
            submit_next()

        try:
            while pending:
                remaining = deadline - time.monotonic()

                if remaining <= 0:
                    raise IngestionError("RESOURCE_LIMIT")

                try:
                    batch = pending.popleft().result(
                        timeout=remaining
                    )
                except TimeoutError:
                    raise IngestionError("RESOURCE_LIMIT") from None

                for item in batch:
                    yield item

                submit_next()

        finally:
            for future in pending:
                future.cancel()
