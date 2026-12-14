from collections import deque
from concurrent.futures import ProcessPoolExecutor
import time

from .model import IngestionError


def prepare_page(doc, page, config, deadline):
    import pymupdf

    if time.monotonic() > deadline:
        raise IngestionError("RESOURCE_LIMIT")

    number = page.number + 1
    scale = config.render_dpi / 72

    if (
        int(page.rect.width * scale + 1)
        * int(page.rect.height * scale + 1)
        > config.max_pixels
    ):
        raise IngestionError("RESOURCE_LIMIT")

    image = page.get_pixmap(
        dpi=config.render_dpi, alpha=False
    ).tobytes("png")

    raw = page.get_text().strip()

    native = sum(
        c.isalnum() for c in raw
    ) >= config.native_min_chars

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
        "table_error": False
    }

    if not native:
        return item

    item["blocks"] = page.get_text(
        "dict",
        flags=pymupdf.TEXTFLAGS_DICT
        & ~pymupdf.TEXT_PRESERVE_IMAGES
    )["blocks"]

    if config.structural_catalogue_rows:
        item["words"] = page.get_text("words")

    try:
        for table in page.find_tables(
            use_layout=False
        ).tables:

            cells = [
                [
                    page.get_textbox(
                        pymupdf.Rect(cell)
                    ).strip() if cell else None
                    for cell in row.cells
                ]
                for row in table.rows
            ]

            item["tables"].append({
                "cells": cells,
                "bbox": list(table.bbox)
            })

    except Exception:
        item["table_error"] = True

    for info in page.get_image_info(xrefs=True):

        if info["width"] * info["height"] > config.max_pixels:
            raise IngestionError("RESOURCE_LIMIT")

        xref = info.get("xref", 0)

        if xref:
            original = doc.extract_image(xref)

            item["figures"].append({
                "xref": xref,
                "bbox": list(info["bbox"]),
                "ext": original["ext"],
                "image": original["image"]
            })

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
