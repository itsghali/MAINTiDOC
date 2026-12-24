"""Opt-in structural evidence for offline indexing."""

from collections import defaultdict
import re
from statistics import median

from .heading_geometry import assess_heading


SCHEMA = "r5-structure-v1"
STEP = re.compile(r"^\s*(\d{1,2})[.)]\s+(?=\S)")
INLINE_STEP = re.compile(r"(?<!\S)(\d{1,2})[.)]\s+(?=[^\W\d_])")
SECTION = re.compile(r"^\s*(\d+(?:\.\d+)+)\.?\s+\S")
CAPTION = re.compile(r"^(?:fig(?:ure)?\.?|schéma|diagram)\s+\d", re.I)
HEADER_LABEL = re.compile(
    r"\b(?:component|composant|description|ref(?:erence)?|réf(?:érence)?|model|modèle|"
    r"item|article|part|pièce|qty|quantity|quantité|value|valeur|"
    r"unit|unité|cause|action|symptom|symptôme|code)\b", re.I
)


def _box(items):
    return [min(b[0] for b in items), min(b[1] for b in items),
            max(b[2] for b in items), max(b[3] for b in items)]


def stable_geometry(value):
    """Use exactly representable coordinates at sub-pixel precision across JSON stores."""
    if isinstance(value, float):
        return round(value * 1024) / 1024
    if isinstance(value, list):
        return [stable_geometry(item) for item in value]
    if isinstance(value, dict):
        return {key: stable_geometry(item) for key, item in value.items()}
    return value


def _inside(inner, outer, tolerance=1):
    return all(outer[i] - tolerance <= inner[i] for i in (0, 1)) and all(
        inner[i] <= outer[i] + tolerance for i in (2, 3)
    )


def _column_runs(lines):
    """MuPDF can merge independently positioned lines sharing a baseline."""
    runs = []
    for line in lines:
        x0, y0, x1, _ = line["bbox"]
        parallel = any(
            abs(y0 - neighbor["bbox"][1]) < 3
            and (x0 - neighbor["bbox"][2] > 24 or neighbor["bbox"][0] - x1 > 24)
            for neighbor in lines
        )
        if parallel:
            runs.append([line])
        elif runs and (abs(x0 - runs[-1][-1]["bbox"][0]) <= 24
                       and y0 >= runs[-1][-1]["bbox"][1] + 3):
            runs[-1].append(line)
        else:
            runs.append([line])
    return runs


def native_units(blocks, accepted_tables, page_bbox, page_number, limit):
    spans = [span for b in blocks if b["type"] == 0 for line in b["lines"]
             for span in line["spans"] if span["text"].strip()]
    size = median(span["size"] for span in spans) if spans else 12
    for block_id, block in enumerate(blocks):
        if block["type"] != 0:
            continue
        is_heading = assess_heading(block, size, page_bbox, page_number)[0]
        for run in _column_runs(block["lines"]):
            lines = []
            for line in run:
                raw = "".join(span["text"] for span in line["spans"]).strip()
                if not raw:
                    continue
                # Only replace evidence already represented by accepted table cells.
                if any(_inside(line["bbox"], table["bbox"]) and any(
                    _inside(line["bbox"], cell) and " ".join(raw.split()) in " ".join(value.split())
                    for cells, boxes in zip(table["cells"], table["cell_bboxes"])
                    for value, cell in zip(cells, boxes) if cell and value
                ) for table in accepted_tables):
                    if lines:
                        yield from _paragraph(lines, block_id, is_heading, limit)
                        lines = []
                    continue
                if lines and (STEP.match(raw) or CAPTION.match(raw)):
                    yield from _paragraph(lines, block_id, False, limit)
                    lines = []
                lines.append((raw, line["bbox"]))
            if lines:
                yield from _paragraph(lines, block_id, is_heading, limit)


def _paragraph(lines, block_id, is_heading, limit):
    raw = "\n".join(line for line, _ in lines)
    box = _box([bbox for _, bbox in lines])
    markers = list(INLINE_STEP.finditer(raw)) if STEP.match(raw) else []
    if len(markers) > 1 and all(int(b[1]) == int(a[1]) + 1 for a, b in zip(markers, markers[1:])):
        for index, marker in enumerate(markers):
            end = markers[index + 1].start() if index + 1 < len(markers) else len(raw)
            yield from _segments(raw[marker.start():end], box, block_id, False, limit, marker.start())
        return
    yield from _segments(raw, box, block_id, is_heading, limit, 0)


def _segments(raw, box, block_id, is_heading, limit, offset):
    step = STEP.match(raw)
    section = SECTION.match(raw)
    kind = "paragraph"
    if CAPTION.match(raw):
        kind = "caption"
    elif is_heading:
        kind = "heading"
    elif step:
        kind = "procedure_step"
    start = 0
    while start < len(raw):
        end = len(raw)
        if end - start > limit:
            window = raw[start:start + limit]
            cut = list(re.finditer(r"[.!?](?=\s)|\n", window))
            spaces = list(re.finditer(r"\s+", window))
            boundary = next((m for m in reversed(cut) if m.end() >= limit // 2), None)
            boundary = boundary or (spaces[-1] if spaces else None)
            if boundary:
                end = start + boundary.end()
            else:
                following = re.search(r"\s", raw[start + limit:])
                if following:
                    end = start + limit + following.end()
        yield raw[start:end], box, {
            "chunk_kind": kind if start == 0 else "paragraph_continuation",
            "source_block": block_id,
            "source_char_start": offset + start,
            "step_number": int(step[1]) if kind == "procedure_step" and not start else None,
            "heading_level": len(section[1].split(".")) if section else 1,
        }
        start = end


def structured_table(table):
    """Accept complete geometry and corroborated labels; keep unknown headers unknown."""
    rows = table["cells"]
    boxes = table.get("cell_bboxes")
    if not boxes or len(boxes) != len(rows) or len(rows) < 2:
        return False
    width = len(rows[0])
    return width >= 2 and all(
        len(row) == len(coords) == width
        and sum(bool(value) for value in row) >= 2
        and all(not value or box for value, box in zip(row, coords))
        for row, coords in zip(rows, boxes)
    )


def table_header(table):
    names = table.get("header_names")
    first = table["cells"][0]
    if (names and names == first and all(names) and len(set(names)) == len(names)
            and any(HEADER_LABEL.search(value) for value in names)):
        # Require lexical label evidence: numeric first rows are common in catalogues.
        if all(re.search(r"[^\W\d_]", value) for value in names) and all(
            not re.search(r"\d", value) for value in names
        ):
            return names
    return []


def split_repeated_tables(tables):
    """Keep parallel repeated labelled records in independent table panels."""
    results = []
    signatures = []
    for table in sorted(tables, key=lambda item: (item["bbox"][1], item["bbox"][0])):
        if not structured_table(table):
            results.append(table)
            continue
        width = len(table["cells"][0])
        starts = [median(row[i][0] for row in table["cell_bboxes"] if row[i])
                  if any(row[i] for row in table["cell_bboxes"]) else None for i in range(width)]
        names = table["cells"][0]
        period = next((i for i in range(2, width)
                       if width % i == 0 and list(names[:i]) * (width // i) == names
                       and all(names[:i]) and len(set(names[:i])) == i
                       and any(HEADER_LABEL.search(name) for name in names[:i])), None)
        if period and all(start is not None for start in starts):
            signatures.append((table, starts, period))
        elif all(start is not None for start in starts):
            matches = [size for other, earlier, size in signatures
                       if len(earlier) == width and 0 <= table["bbox"][1] - other["bbox"][3] <= 120
                       and all(abs(a - b) <= 3 for a, b in zip(starts, earlier))]
            if len(set(matches)) == 1:
                period = matches[0]
        if period is None:
            results.append(table)
            continue
        panels = []
        for start in range(0, width, period):
            cells = [row[start:start + period] for row in table["cells"]]
            boxes = [row[start:start + period] for row in table["cell_bboxes"]]
            panel = dict(table, cells=cells, cell_bboxes=boxes,
                         bbox=_box([b for row in boxes for b in row if b]),
                         physical_table_bbox=table["bbox"],
                         header_names=table.get("header_names", [])[start:start + period])
            if structured_table(panel):
                panels.append(panel)
        results.extend(panels if len(panels) == width // period else [table])
    return results


def reading_order(elements, bbox):
    """Split only a supported open gutter; spanning blocks delimit columns."""
    ordered = sorted(elements, key=lambda e: (e["bbox"][1], e["bbox"][0]))
    width = bbox[2] - bbox[0]
    text = [e for e in ordered if e.get("chunk_kind") != "banner"]
    choices = []
    for percent in range(30, 71, 5):
        midpoint = bbox[0] + width * percent / 100
        left = [e for e in text if e["bbox"][2] < midpoint - 5]
        right = [e for e in text if e["bbox"][0] > midpoint + 5]
        if min(len(left), len(right)) < 2:
            continue
        if max(left[0]["bbox"][1], right[0]["bbox"][1]) >= min(
            max(e["bbox"][3] for e in left), max(e["bbox"][3] for e in right)
        ):
            continue
        crossing = len(text) - len(left) - len(right)
        if crossing <= max(2, len(text) // 5):
            choices.append((crossing, abs(percent - 50), midpoint))
    if not choices:
        return ordered
    midpoint = min(choices)[2]
    result, left, right = [], [], []
    for element in ordered:
        x0, _, x1, _ = element["bbox"]
        if x1 < midpoint - 5:
            left.append(element)
        elif x0 > midpoint + 5:
            right.append(element)
        else:
            result.extend(left + right + [element])
            left, right = [], []
    return result + left + right


def finalize(elements, pages, title):
    by_page = defaultdict(list)
    banners = defaultdict(set)
    for item in elements:
        by_page[item["page"]].append(item)
        if item.get("banner_candidate"):
            banners[item["text"]].add(item["page"])

    hierarchy = []
    previous = None
    order = 0
    head_tables = []
    prior_steps = []
    for page in pages:
        items = by_page[page["page"]]
        tables = [e for e in items if e["element_type"] == "table"]
        figures = [e for e in items if e["element_type"] == "figure"]
        for item in items:
            if item.pop("banner_candidate", False) and len(banners[item["text"]]) >= 2:
                item["chunk_kind"] = "banner"
        body = [e for e in items if e["text"] and not e.get("table_parent_id")
                and e.get("chunk_kind") != "catalogue_record"]
        bbox = [0, 0, page["width"], page["height"]]
        if page["rotation"] in (90, 270) and any(e["extraction_method"] == "native" for e in body):
            bbox[2], bbox[3] = bbox[3], bbox[2]
        page_steps = []
        for item in reading_order(body, bbox):
            kind = item.get("chunk_kind")
            if kind == "heading":
                level = item["heading_level"]
                hierarchy = [e for e in hierarchy if e["heading_level"] < level]
                hierarchy.append(item)
            anchors = [{"page": e["page"], "text": e["text"], "element_id": e["element_id"]}
                       for e in hierarchy]
            item.update(reading_order=order, section_path=anchors,
                        section_anchor=anchors[-1] if anchors else None, document_title=title)
            order += 1
            if kind == "banner":
                continue
            if kind == "caption":
                nearby = [fig for fig in figures if
                          0 <= item["bbox"][1] - fig["bbox"][3] <= 32
                          and min(item["bbox"][2], fig["bbox"][2]) > max(item["bbox"][0], fig["bbox"][0])]
                if len(nearby) == 1:
                    item["figure_id"] = nearby[0]["element_id"]
            if previous:
                x0, _, x1, _ = item["bbox"]
                a, _, b, _ = previous["bbox"]
                if item["page"] == previous["page"] and min(x1, b) >= max(x0, a) and (
                    item["section_anchor"] == previous["section_anchor"]
                ):
                    item["previous_element_id"] = previous["element_id"]
                    previous["next_element_id"] = item["element_id"]
            if kind == "procedure_step":
                candidates = [p for p in prior_steps
                              if item["bbox"][1] <= bbox[3] * .22
                              and p["section_anchor"] == item["section_anchor"]
                              and p["step_number"] == item["step_number"] - 1
                              and abs(p["bbox"][0] - item["bbox"][0]) <= 8]
                preceding = None
                if previous and item.get("previous_element_id") == previous["element_id"]:
                    if previous.get("step_number") == item["step_number"] - 1:
                        preceding = previous
                elif len(candidates) == 1:
                    preceding = candidates[0]
                    item["previous_element_id"] = preceding["element_id"]
                    preceding["next_element_id"] = item["element_id"]
                item["procedure_id"] = preceding["procedure_id"] if preceding else item["element_id"]
                page_steps.append(item)
            previous = item
        for table in tables:
            header = table.get("table_header")
            if not header:
                continue
            # Exact header and column positions, same section, touching page bands.
            matches = [other for other, height in head_tables
                       if other["table_header"] == header
                       and other["section_anchor"] == table["section_anchor"]
                       and other["bbox"][3] >= height * .8 and table["bbox"][1] <= bbox[3] * .2
                       and all(abs(other["bbox"][i] - table["bbox"][i]) <= 3 for i in (0, 2))]
            if len(matches) == 1:
                table["table_series_id"] = matches[0]["table_series_id"]
                table["previous_table_id"] = matches[0]["element_id"]
        head_tables = [(table, bbox[3]) for table in tables if table.get("table_header")]
        prior_steps = [step for step in page_steps if step["bbox"][3] >= bbox[3] * .75]
        table_by_id = {table["element_id"]: table for table in tables}
        by_id = {item["element_id"]: item for item in items}
        for item in items:
            if parent := table_by_id.get(item.get("table_parent_id")):
                for field in ("section_anchor", "section_path", "document_title",
                              "reading_order", "table_series_id"):
                    item[field] = parent[field]
            elif item.get("chunk_kind") == "catalogue_record":
                source_id = item.get("source_element_id")
                if not source_id and item.get("source_spans"):
                    source_id = item["source_spans"][0]["source_element_id"]
                if parent := by_id.get(source_id):
                    for field in ("section_anchor", "section_path", "document_title", "reading_order"):
                        item[field] = parent[field]


def expand_context(seed, elements, *, max_items=8, max_chars=4200):
    """Expand already-authorized evidence without crossing binding or ACL."""
    keys = ("document_id", "version", "generation_id", "source_sha256", "authorized_groups")
    if any(key not in seed for key in keys) or max_items < 1 or max_chars < len(seed["text"]):
        return []
    available = {e["element_id"]: e for e in elements
                 if all(key in e and e[key] == seed[key] for key in keys)}
    selected = {seed["element_id"]: seed}
    remaining = max_chars - len(seed["text"])
    frontier = [seed]
    while frontier and len(selected) < max_items:
        item = frontier.pop(0)
        refs = [item.get("previous_element_id"), item.get("next_element_id"),
                item.get("table_header_id")]
        for ref in refs:
            neighbor = available.get(ref)
            if (neighbor is None or ref in selected or len(selected) >= max_items
                    or len(neighbor["text"]) > remaining):
                continue
            selected[ref] = neighbor
            remaining -= len(neighbor["text"])
            frontier.append(neighbor)
    return sorted(selected.values(), key=lambda e: (e["page"], e.get("reading_order", 0),
                                                     e.get("table_row", -1)))
