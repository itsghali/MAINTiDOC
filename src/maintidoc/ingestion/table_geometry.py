from statistics import median
from bisect import bisect_right
from math import isfinite

# Maximum vertical step between consecutive rows, in header-row heights.
# Spaced industrial tables commonly leave a blank line between rows (about 2x);
# column alignment, row-pitch consistency and two complete rows still apply.
MAX_ROW_STEP = 2.5


def bbox(words):
    return [
        min(w[0] for w in words),
        min(w[1] for w in words),
        max(w[2] for w in words),
        max(w[3] for w in words)
    ]


def word_groups(row):

    ordered = sorted(row, key=lambda w: w[0])

    char_width = median(
        (w[2]-w[0])/len(w[4])
        for w in ordered
    )

    groups = []

    for word in ordered:

        if (
            not groups
            or word[0] - max(
                w[2] for w in groups[-1]
            ) >= 2 * char_width
        ):
            groups.append([word])
        else:
            groups[-1].append(word)

    return groups, char_width


def detect_borderless_tables(words):

    words = [
        tuple(w[:5])
        for w in words
        if w[4].strip()
        and all(isfinite(v) for v in w[:4])
        and w[2] > w[0]
        and w[3] > w[1]
    ]

    if not words:
        return []

    height = median(w[3]-w[1] for w in words)

    rows = []

    for word in sorted(
        words,
        key=lambda w: ((w[1]+w[3])/2, w[0])
    ):

        center = (word[1]+word[3])/2

        if (
            not rows
            or abs(
                center -
                (rows[-1][0][1]+rows[-1][0][3])/2
            ) > 0.25 * height
        ):
            rows.append([word])
        else:
            rows[-1].append(word)

    parsed = [
        (word_groups(row), bbox(row))
        for row in rows
    ]

    results = []
    i = 0

    while i < len(rows):

        (header, char_width), hb = parsed[i]

        columns = len(header)

        if not 3 <= columns <= 8:
            i += 1
            continue

        boxes = [bbox(g) for g in header]

        cuts = [
            (a[2]+b[0])/2
            for a, b in zip(boxes, boxes[1:])
        ]

        matrix = [header]
        complete = 0
        j = i + 1
        last = hb
        pitch = None

        while j < len(rows):

            (parts, _), rb = parsed[j]

            delta = rb[1]-last[1]
            row_height = hb[3]-hb[1]

            if not 0.5*row_height <= delta <= MAX_ROW_STEP*row_height:
                break

            if (
                pitch is not None
                and not 0.65*pitch <= delta <= 1.5*pitch
            ):
                break

            slots = [[] for _ in range(columns)]
            valid = True

            for group in parts:

                gb = bbox(group)

                col = bisect_right(cuts, gb[0])

                alignment = min(
                    abs(gb[0]-boxes[col][0]),
                    abs(gb[2]-boxes[col][2])
                )

                if slots[col] or alignment > 3.2*char_width:
                    valid = False
                    break

                slots[col] = group

            occupied = sum(bool(g) for g in slots)

            if (
                not valid
                or not slots[0]
                or occupied < max(2, columns-1)
            ):
                break

            if occupied == columns:
                complete += 1

            matrix.append(slots)

            if pitch is None:
                pitch = delta

            last = rb
            j += 1

        # Require at least two complete data rows.
        if complete >= 2:

            results.append({
                "bbox": bbox([
                    w for row in matrix
                    for group in row for w in group
                ]),

                "cells": [
                    [
                        " ".join(w[4] for w in group)
                        for group in row
                    ]
                    for row in matrix
                ],

                "cell_bboxes": [
                    [
                        bbox(group) if group else None
                        for group in row
                    ]
                    for row in matrix
                ]
            })

            i = j

        else:
            i += 1

    return results
