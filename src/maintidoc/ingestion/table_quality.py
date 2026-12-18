"""Conservative structural screening of table candidates."""


def assess_table(rows):

    columns = max((len(r) for r in rows), default=0)

    filled = [
        sum(bool(c and c.strip()) for c in row)
        for row in rows
    ]

    capacity = len(rows) * columns
    occupancy = sum(filled) / capacity if capacity else 0.0

    flags = []

    if len(rows) < 2 or columns < 2:
        flags.append("DEGENERATE")

    if capacity and occupancy < 0.5:
        flags.append("SPARSE")

    if filled and max(filled) < 2:
        flags.append("SINGLE_COLUMN_CONTENT")

    return {
        "rows": len(rows),
        "columns": columns,
        "occupancy": occupancy,
        "flags": flags,
        "status": (
            "REVIEW_REQUIRED"
            if flags else "UNVERIFIED_CANDIDATE"
        ),
        "preserve_source": True,
        "verified": False
    }
