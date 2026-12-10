
"""Structural chunking for native PDF catalogues."""

import re


def is_item(text):
    return bool(re.fullmatch(r"\d{1,3}", text))


def is_reference(text):
    return bool(re.fullmatch(
        r"(?=[A-Za-z0-9-]{5,24}$)(?=.*\d)[A-Za-z0-9-]+",
        text
    ))


def has_letters(text):
    return bool(re.search(r"[^\W\d_]", text))


def _extract_legacy_rows(words):
    rows = []

    # 1. Group words by vertical alignment.
    for word in sorted(words, key=lambda w: (w[1], w[0])):
        if not rows or abs(word[1] - rows[-1][0][1]) > 1.5:
            rows.append([word])
        else:
            rows[-1].append(word)

    candidates = []

    # 2. Identify logical records.
    for row_number, row in enumerate(rows):
        row = sorted(row, key=lambda w: w[0])

        starts = [
            j for j in range(len(row) - 2)
            if is_item(row[j][4])
            and is_reference(row[j + 1][4])
            and has_letters(row[j + 2][4])
        ]

        if starts and starts[0] == 0:
            for i, start in enumerate(starts):
                end = (
                    starts[i + 1]
                    if i + 1 < len(starts)
                    else len(row)
                )

                candidates.append((
                    row_number,
                    "numbered",
                    tuple(w[0] for w in row[start:start + 3]),
                    row[start:end]
                ))

        elif (
            len(row) >= 2
            and is_reference(row[0][4])
            and has_letters(row[1][4])
        ):
            candidates.append((
                row_number,
                "accessory",
                tuple(w[0] for w in row[:2]),
                row
            ))

    # 3. Require repeated column alignments.
    chunks = []

    for row_number, kind, positions, record in candidates:
        neighbors = {
            r for r, k, x, _ in candidates
            if k == kind
            and len(x) == len(positions)
            and all(
                abs(a - b) <= 2
                for a, b in zip(positions, x)
            )
            and abs(r - row_number) <= 2
        }

        if len(neighbors) < 3:
            continue

        # 4. Preserve text and spatial provenance.
        chunks.append({
            "text": " ".join(w[4] for w in record),
            "bbox": [
                min(w[0] for w in record),
                min(w[1] for w in record),
                max(w[2] for w in record),
                max(w[3] for w in record)
            ]
        })

    return chunks


def _bind_single_parent_rows(words, parents):
    """Bind reconstructed records to verified source passages."""
    result = []

    for row in extract_catalogue_rows(words):
        tokens = row["text"].split()
        pattern = (
            r"(?<!\S)"
            + r"\s+".join(re.escape(t) for t in tokens)
            + r"(?!\S)"
        )

        matches = []
        x0, y0, x1, y1 = row["bbox"]

        for parent in parents:
            a, b, c, d = parent["bbox"]

            if not (
                a - 2 <= x0 and b - 2 <= y0
                and x1 <= c + 2 and y1 <= d + 2
            ):
                continue

            for match in re.finditer(pattern, parent["text"]):
                matches.append((parent, match))

        # Reject ambiguous or unsupported reconstructions.
        if len(matches) != 1:
            continue

        parent, match = matches[0]

        child = dict(parent)
        child.update(
            text=match.group(),
            bbox=row["bbox"],
            chunk_kind="catalogue_record",
            source_element_id=parent["element_id"],
            parent_char_start=match.start(),
            parent_char_end=match.end(),
            source_char_start=(
                parent.get("source_char_start", 0)
                + match.start()
            )
        )

        result.append(child)

    return result


# Structural chunking V2.

from statistics import median

ITEM_PATTERN = re.compile(
    r"\d{1,3}[A-Za-z]?(?:\s*[&/]\s*\d{1,3}[A-Za-z]?)*"
)

REFERENCE_PATTERN = re.compile(
    r"(?=[A-Za-z0-9-]{5,24}$)(?=.*\d)[A-Za-z0-9-]+"
)


def extract_numbered_rows(words):

    # Group words by vertical position.
    rows = []

    for w in sorted(words, key=lambda w: (w[1], w[0])):
        if not rows or abs(w[1] - rows[-1][0][1]) > 1.5:
            rows.append([w])
        else:
            rows[-1].append(w)

    anchors = []

    # Find item number and reference pairs.
    for row in rows:
        row.sort(key=lambda w: w[0])

        for i, w in enumerate(row):
            if not ITEM_PATTERN.fullmatch(w[4]):
                continue

            for j in (i + 1, i + 3):
                if j >= len(row):
                    continue

                item = " ".join(t[4] for t in row[i:j])
                ref = row[j]

                if (
                    ITEM_PATTERN.fullmatch(item)
                    and REFERENCE_PATTERN.fullmatch(ref[4])
                    and 15 <= ref[0] - w[0] <= 100
                ):
                    anchors.append((w, ref, row[i:j+1]))
                    break

    # Identify repeating column alignments.
    groups = []

    for a in anchors:
        for g in groups:
            if (
                abs(g[0][0][0] - a[0][0]) <= 2
                and abs(g[0][1][0] - a[1][0]) <= 2
            ):
                g.append(a)
                break
        else:
            groups.append([a])

    groups = [g for g in groups if len(g) >= 3]

    result = []

    for g in groups:
        g.sort(key=lambda a: a[0][1])
        x = g[0][0][0]

        # Separate distant table regions.
        runs = []

        for a in g:
            if (
                not runs
                or a[0][1] - runs[-1][-1][0][1] > 35
            ):
                runs.append([a])
            else:
                runs[-1].append(a)

        for run in runs:

            if len(run) < 3:
                continue

            # Find the next independent column.
            upper = min(
                (
                    h[0][0][0] - 2
                    for h in groups
                    if h[0][0][0] > x + 10
                    and abs(
                        h[0][0][1] - run[0][0][1]
                    ) < 40
                ),
                default=float("inf")
            )

            # Infer the description column.
            starts = []

            for a in run:
                same = [
                    w for w in words
                    if abs(w[1] - a[0][1]) <= 1.5
                    and w[0] >= a[1][2] + 1
                    and w[0] < upper
                ]

                if same:
                    starts.append(min(w[0] for w in same))

            if not starts:
                continue

            dx = median(starts)

            if sum(abs(s - dx) <= 3 for s in starts) < 3:
                continue

            # Reconstruct complete logical rows.
            for i, a in enumerate(run):

                y = a[0][1]
                h = a[0][3] - y

                low = (
                    (run[i-1][0][1] + y) / 2
                    if i else y - h * 0.9
                )

                high = (
                    (run[i+1][0][1] + y) / 2
                    if i+1 < len(run) else y + h * 0.9
                )

                low = max(low, y - 1.6 * h)
                high = min(high, y + 1.6 * h)

                desc = []

                for line in rows:

                    if not low <= line[0][1] < high:
                        continue

                    subset = [
                        w for w in line
                        if dx - 2 <= w[0] < upper
                        and w[0] >= a[1][2] + 1
                    ]

                    if (
                        subset
                        and abs(subset[0][0] - dx) <= 3
                    ):
                        desc.extend(subset)

                if not desc or not any(
                    has_letters(w[4]) for w in desc
                ):
                    continue

                record = a[2] + desc

                result.append({
                    "text": " ".join(
                        w[4] for w in record
                    ),
                    "bbox": [
                        min(w[0] for w in record),
                        min(w[1] for w in record),
                        max(w[2] for w in record),
                        max(w[3] for w in record)
                    ]
                })

    return result


def extract_catalogue_rows(words):
    """Combine numbered records with legacy accessory rows."""

    numbered = extract_numbered_rows(words)

    accessories = [
        row for row in _extract_legacy_rows(words)
        if is_reference(row["text"].split()[0])
    ]

    return numbered + accessories


# Structural chunking V3: multiple source spans.

from collections import Counter


def multi_parent_record(row, parents, words):
    tokens = row["text"].split()

    if len(tokens) < 4:
        return None

    if not re.fullmatch(
        r"\d{1,3}[A-Za-z]?", tokens[0]
    ):
        return None

    box = row["bbox"]

    def inside(word, rect, tolerance=1):
        x = (word[0] + word[2]) / 2
        y = (word[1] + word[3]) / 2

        return (
            rect[0] - tolerance <= x <= rect[2] + tolerance
            and
            rect[1] - tolerance <= y <= rect[3] + tolerance
        )

    def evidence(parent, part):
        available = Counter(
            w[4] for w in words
            if inside(w, box)
            and inside(w, parent["bbox"])
        )

        return not (Counter(part) - available)

    def pattern(part):
        return (
            r"(?<!\S)"
            + r"\s+".join(re.escape(t) for t in part)
            + r"(?!\S)"
        )

    matches = []

    # Only adjacent source paragraphs.
    for a, b in zip(parents, parents[1:]):

        metadata = (
            "page",
            "section_anchor",
            "object_key",
            "asset_sha256",
            "coordinate_space",
            "extraction_method",
            "document_id",
            "generation_id",
            "source_sha256",
            "authorized_groups",
            "version",
            "equipment_type"
        )

        if any(
            a.get(k) != b.get(k)
            for k in metadata
        ):
            continue

        union = [
            min(a["bbox"][0], b["bbox"][0]),
            min(a["bbox"][1], b["bbox"][1]),
            max(a["bbox"][2], b["bbox"][2]),
            max(a["bbox"][3], b["bbox"][3])
        ]

        if not (
            union[0] - 2 <= box[0]
            and union[1] - 2 <= box[1]
            and union[2] + 2 >= box[2]
            and union[3] + 2 >= box[3]
        ):
            continue

        # Find the exact split between the two parents.
        for i in range(2, len(tokens)):

            left = tokens[:i]
            right = tokens[i:]

            m = re.search(
                pattern(left) + r"\s*\Z",
                a["text"]
            )

            n = re.match(
                r"\s*(" + pattern(right) + r")",
                b["text"]
            )

            if not m or not n:
                continue

            if not evidence(a, left):
                continue

            if not evidence(b, right):
                continue

            matches.append(
                (a, b, m.span(), n.span(1))
            )

    # Reject ambiguous associations.
    if len(matches) != 1:
        return None

    a, b, sa, sb = matches[0]

    child = dict(a)

    # Multi-parent records must not claim a single parent.
    for key in (
        "source_element_id",
        "source_char_start",
        "parent_char_start",
        "parent_char_end"
    ):
        child.pop(key, None)

    child.update(
        text=" ".join([
            a["text"][slice(*sa)],
            b["text"][slice(*sb)]
        ]),
        bbox=box,
        chunk_kind="catalogue_record",
        source_spans=[
            {
                "source_element_id": p["element_id"],
                "parent_char_start": s[0],
                "parent_char_end": s[1]
            }
            for p, s in ((a, sa), (b, sb))
        ]
    )

    return child


def bind_catalogue_rows(words, parents):
    """Preserve single-parent records and recover split records."""

    result = _bind_single_parent_rows(words, parents)

    def key(row):
        return (
            " ".join(row["text"].split()),
            tuple(row["bbox"])
        )

    existing = {key(row) for row in result}

    for row in extract_numbered_rows(words):

        if key(row) in existing:
            continue

        recovered = multi_parent_record(
            row, parents, words
        )

        if recovered is not None:
            result.append(recovered)
            existing.add(key(recovered))

    return result
