
"""Scale-adaptive geometry for catalogue reconstruction."""

from statistics import median
from math import isfinite

from .chunking import bind_catalogue_rows


REFERENCE_HEIGHT = 7.18


def geometry_scale(words):

    heights = [
        w[3] - w[1]
        for w in words
        if all(isfinite(v) for v in w[:4])
        and w[3] > w[1]
        and any(c.isalnum() for c in w[4])
    ]

    if not heights:
        return 1.0

    return REFERENCE_HEIGHT / median(heights)


def bind_adaptive_catalogue_rows(words, parents):

    factor = geometry_scale(words)

    scaled_words = [
        tuple(v * factor for v in w[:4])
        + tuple(w[4:])
        for w in words
    ]

    scaled_parents = [
        dict(
            p,
            bbox=[v * factor for v in p["bbox"]]
        )
        for p in parents
    ]

    records = bind_catalogue_rows(
        scaled_words,
        scaled_parents
    )

    # Restore exact original PDF coordinates.
    coordinate_maps = [
        {
            scaled[i]: original[i]
            for original, scaled in zip(
                words, scaled_words
            )
        }
        for i in range(4)
    ]

    for record in records:

        record["bbox"] = [
            coordinate_maps[i][value]
            for i, value in enumerate(record["bbox"])
        ]

    return records
