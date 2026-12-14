"""Conservative screening of native PDF heading candidates."""

def assess_heading(block, body_size, page_bbox, page_number):

    spans = [
        sp for line in block["lines"]
        for sp in line["spans"]
        if sp["text"].strip()
    ]

    text = "\n".join(
        "".join(sp["text"] for sp in line["spans"])
        for line in block["lines"]
    ).strip()

    if not spans or not text:
        return False, "EMPTY"

    if not any(
        sp["size"] >= body_size * 1.3
        for line in block["lines"]
        for sp in line["spans"]
    ):
        return False, "NOT_LEGACY_CANDIDATE"

    if len(text.split()) > 20:
        return False, "LONG_BLOCK"

    if len(block["lines"]) > 3:
        return False, "MULTILINE_BLOCK"

    px0, py0, px1, py1 = page_bbox
    x0, y0, x1, y1 = block["bbox"]

    height = py1 - py0
    width = px1 - px0

    if (
        text.isascii()
        and text.isdigit()
        and len(text) <= 6
        and int(text) == page_number
        and y1 >= py0 + 0.92 * height
    ):
        return False, "PAGE_NUMBER"

    if (
        text in {"EN", "FR", "ES", "PT"}
        and x0 >= px0 + 0.8 * width
        and y0 <= py0 + 0.1 * height
    ):
        return False, "LANGUAGE_MARKER"

    total_chars = sum(len(sp["text"]) for sp in spans)

    large_chars = sum(
        len(sp["text"])
        for sp in spans
        if sp["size"] >= body_size * 1.3
    )

    if large_chars / total_chars < 0.7:
        return False, "MIXED_FONT_BLOCK"

    return True, "UNVERIFIED_HEADING"
