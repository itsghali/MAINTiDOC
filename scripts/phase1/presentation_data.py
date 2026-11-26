"""Read-only, owner-authorized presentation export. No store or model imports."""
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf"
SOURCE_SHA = "eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391"
BUNDLE = "data/presentation/honeywell.json"
COLLECTIONS = {"text": ("maintidoc_text_chunks", 1024), "visual": ("maintidoc_visual_assets", 512)}
EVIDENCE = (
    "data/phase1/s4/final02/initial-index.json",
    "data/phase1/s4/final02/final-summary-complete.json",
    "data/phase1/s4/final02/demonstration.json",
    "data/phase1/s4/final02/human-approval.json",
)


class PresentationError(Exception):
    """Only a safe error code reaches the UI."""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def counts(elements):
    kinds = Counter(e["element_type"] for e in elements)
    return {"pages": kinds["page"], "paragraphs": kinds["paragraph"],
            "tables": kinds["table"], "figures": kinds["figure"],
            "elements": len(elements),
            "text": sum(e["kind"] == "text" for e in elements),
            "visual": sum(e["kind"] == "visual" for e in elements)}


def load_bundle(root=ROOT):
    """Every rerun revalidates the authorized publication, never cached authority."""
    try:
        path = root / BUNDLE
        raw = path.read_bytes()
        if digest(raw) != path.with_suffix(".sha256").read_text().strip():
            raise PresentationError("ALTERED_EXPORT")
        bundle = json.loads(raw)
        source = (root / SOURCE).read_bytes()
        if bundle["source_sha256"] != SOURCE_SHA or digest(source) != SOURCE_SHA:
            raise PresentationError("ALTERED_SOURCE")
        if set(bundle["evidence_sha256"]) != set(EVIDENCE):
            raise PresentationError("ALTERED_EXPORT")
        for relative in EVIDENCE:
            if digest((root / relative).read_bytes()) != bundle["evidence_sha256"][relative]:
                raise PresentationError("ALTERED_EVIDENCE")
        if counts(bundle["elements"]) != bundle["counts"]:
            raise PresentationError("ALTERED_EXPORT")
        index = json.loads((root / EVIDENCE[0]).read_bytes())
        for e in bundle["elements"]:
            if (e["generation_id"] != index["extraction_generation"]
                or e["document_id"] != index["document_id"]
                or not 1 <= e["page"] <= 76
                or index["vectors"][e["kind"]].get(e["point_id"]) != e["vector_sha256"]):
                raise PresentationError("ALTERED_EXPORT")
        return bundle, source
    except PresentationError:
        raise
    except FileNotFoundError:
        raise PresentationError("MISSING_EXPORT") from None
    except Exception:
        raise PresentationError("INVALID_EXPORT") from None


def render_page(source, page_number, bbox=None):
    import pymupdf
    with pymupdf.open(stream=source, filetype="pdf") as document:
        page = document[page_number - 1]
        clip = pymupdf.Rect(bbox) & page.rect if bbox else page.rect
        if clip.is_empty or clip.is_infinite:
            raise PresentationError("INVALID_EXPORT")
        return page.get_pixmap(matrix=pymupdf.Matrix(1.4, 1.4), clip=clip, alpha=False).tobytes("png")


def extracted_figure(source, page_number, expected_sha):
    """Find the actual embedded bytes, not a substituted crop of the page."""
    import pymupdf
    with pymupdf.open(stream=source, filetype="pdf") as document:
        for item in document[page_number - 1].get_images(full=True):
            raw = document.extract_image(item[0])["image"]
            if digest(raw) == expected_sha:
                return raw
    raise PresentationError("INVALID_EXPORT")
