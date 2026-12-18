"""Bounded OCR proposals for raster text within otherwise native pages."""

import time

from .model import IngestionError


def has_text_rows(pixmap):
    """Screen for aligned glyphs in a light-background raster region."""
    import cv2
    import numpy as np

    image = np.frombuffer(pixmap.samples_mv, dtype=np.uint8).reshape(
        pixmap.height, pixmap.width
    )
    ratio = min(1.0, 720 / pixmap.width, 720 / pixmap.height)
    if ratio < 1:
        image = cv2.resize(image, None, fx=ratio, fy=ratio, interpolation=cv2.INTER_AREA)
    _, ink = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    coverage = cv2.countNonZero(ink) / ink.size
    if not 0.005 <= coverage <= 0.30 or image.mean() < 150:
        return False
    _, _, components, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    if len(components) > 4096:
        return False
    glyphs = sorted(
        (int(y + height), int(x), int(height))
        for x, y, width, height, area in components[1:]
        if 5 <= height <= min(80, ink.shape[0] * 0.35)
        and 1 <= width <= 2 * height and area >= 5
    )
    for index, (baseline, x, height) in enumerate(glyphs):
        row = {x}
        for other_index in range(index + 1, len(glyphs)):
            next_baseline, next_x, next_height = glyphs[other_index]
            if next_baseline - baseline > max(2, height * 0.22):
                break
            if 0.60 * height <= next_height <= 1.5 * height:
                row.add(next_x)
                if len(row) >= 5 and max(row) - min(row) >= 2 * height:
                    return True
    return False


def prepare_regions(page, image_info, words, config, deadline):
    import pymupdf

    scale = config.render_dpi / 72
    page_area = page.rect.get_area()
    native_words = [pymupdf.Rect(word[:4]) for word in words]
    candidates = {}
    for info in image_info:
        rect = page.rect & pymupdf.Rect(info["bbox"])
        if (
            rect.width < 75 or rect.height < 24
            or rect.get_area() < 0.035 * page_area
            or info["width"] < 120 or info["height"] < 36
        ):
            continue
        # Avoid raster backgrounds with substantial selectable text.
        covered = sum((rect & word).get_area() for word in native_words)
        if covered >= 0.12 * rect.get_area():
            continue
        candidates[tuple(rect)] = rect

    regions = []
    ordered = sorted(candidates.values(), key=lambda rect: -rect.get_area())
    for rect in ordered[:8]:
        if time.monotonic() > deadline:
            raise IngestionError("RESOURCE_LIMIT")
        if any((rect & other).get_area() >= 0.90 * rect.get_area()
               for other, _ in regions):
            continue
        screened = page.get_pixmap(
            dpi=min(config.render_dpi, 100), clip=rect, colorspace=pymupdf.csGRAY
        )
        if has_text_rows(screened):
            crop = page.get_pixmap(dpi=config.render_dpi, clip=rect, alpha=False)
            if crop.width * crop.height > config.max_pixels:
                raise IngestionError("RESOURCE_LIMIT")
            bounds = pymupdf.Rect(*(value / scale for value in crop.irect))
            regions.append((rect, {"bbox": list(bounds), "image": crop.tobytes("png")}))
            if len(regions) == 4:
                break
    return sorted((region for _, region in regions), key=lambda item: (
        item["bbox"][1], item["bbox"][0]
    ))


def novel_line(bbox, native_words, previous):
    """Discard lines on a PDF text layer or a previously accepted OCR crop."""
    import pymupdf

    rect = pymupdf.Rect(bbox)
    if rect.is_empty:
        return False
    area = rect.get_area()
    return (
        sum((rect & pymupdf.Rect(word[:4])).get_area() for word in native_words)
        < 0.35 * area
        and all((rect & pymupdf.Rect(other)).get_area() < 0.65 * area for other in previous)
    )
