"""Bounded vector-region proposals without semantic certification."""

from math import isfinite


def detect_vector_region(drawings, page_bbox):

    px0, py0, px1, py1 = page_bbox

    if px1 <= px0 or py1 <= py0:
        raise ValueError("Invalid page bounds")

    bounds = None
    accepted = 0
    operations = 0

    for drawing in drawings:

        rect = drawing["bbox"]

        if not all(isfinite(v) for v in rect):
            continue

        if drawing["operations"] <= 0:
            continue

        x0, y0, x1, y1 = rect

        if x1 < x0 or y1 < y0:
            continue

        # Preserve horizontal and vertical thin paths.
        box = [
            max(px0, x0 - 2),
            max(py0, y0 - 2),
            min(px1, x1 + 2),
            min(py1, y1 + 2)
        ]

        if box[2] <= box[0] or box[3] <= box[1]:
            continue

        accepted += 1
        operations += drawing["operations"]

        if bounds is None:
            bounds = box
        else:
            bounds = [
                min(bounds[0], box[0]),
                min(bounds[1], box[1]),
                max(bounds[2], box[2]),
                max(bounds[3], box[3])
            ]

    if bounds is None:
        return None

    area = (
        (bounds[2] - bounds[0])
        * (bounds[3] - bounds[1])
    )

    page_area = (px1 - px0) * (py1 - py0)
    coverage = area / page_area

    mode = (
        "PAGE_FALLBACK"
        if coverage >= 0.85
        else "REGION_CROP"
    )

    return {
        "bbox": (
            list(page_bbox)
            if mode == "PAGE_FALLBACK"
            else bounds
        ),
        "vector_bbox": bounds,
        "paths": accepted,
        "operations": operations,
        "coverage": coverage,
        "mode": mode,
        "identification": "vector_region_unverified",
        "verified": False,
        "auto_publish": False
    }
