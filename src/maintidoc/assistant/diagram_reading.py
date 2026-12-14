"""Read printed series labels from exact crops of authorized manual pages."""

from io import BytesIO
import re

from maintidoc.assistant.candidate_ranking import lexical_tokens
from maintidoc.assistant.grounding import normalized
from maintidoc.ingestion.model import IngestionError, digest


_QUESTION = re.compile(
    r"quelle serie est (?:ecrite|indiquee|imprimee) au[ -]dessus de (?:cette|la) vue eclatee"
    r"(?: lis l image uniquement)?"
)
_MARKING = re.compile(r"[A-Z]?[0-9]{3,8}[A-Z]{0,3}", re.IGNORECASE)


def requested(question):
    return bool(_QUESTION.fullmatch(" ".join(lexical_tokens(question))))


def matching_page(app, retrievals, photo):
    """Check only retrieved pages for the original pixels or the canonical upload."""
    from PIL import Image, ImageOps
    import pymupdf
    from maintidoc.security.documents import encode_photo

    with Image.open(BytesIO(photo)) as upload:
        image = ImageOps.exif_transpose(upload).convert('RGB')
        image_format = upload.format
    width, height = image.size
    pixels = image.tobytes()
    matches = []
    for source, found in retrievals:
        ids = {str(hit['id']) for hit in found['trace']['visual_branches'].get(
            'visual_photo', {}).get('ranked', [])}
        records = [record for record in found['visual_records'].values()
                   if str(record.id) in ids and record.payload['element_type'] == 'page']
        if not records:
            continue
        index = source['index']
        job = source['job']
        index._active(app.SUBJECT, job['index_id'])
        raw = index.ingestion.source(app.SUBJECT, job['generation_id'])
        if digest(raw) != source['document']['sha256']:
            raise IngestionError('CONSISTENCY_FAILED')
        with pymupdf.open(stream=raw, filetype='pdf') as pdf:
            for record in records:
                page = pdf[record.payload['page'] - 1]
                scale = round(width / page.rect.width)
                if (not 1 <= scale <= 3 or abs(width - page.rect.width * scale) > 1
                        or not page.rect.height / 4 <= height / scale <= page.rect.height + 1):
                    continue
                crop = page.rect
                crop.y1 = min(crop.y1, crop.y0 + height / scale)
                rendered = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=crop,
                                           colorspace=pymupdf.csRGB, alpha=False)
                if (rendered.width, rendered.height) != (width, height):
                    continue
                if image_format == 'JPEG':
                    actual = encode_photo(Image.frombytes('RGB', (width, height), rendered.samples))
                    identical = actual == photo
                else:
                    identical = rendered.samples == pixels
                if identical:
                    matches.append((source, record, crop.height))
        index._active(app.SUBJECT, job['index_id'])
    return matches[0] if len(matches) == 1 else None


def verified_marking(app, match):
    """Bind an isolated native heading and its corroborating quote to the index."""
    source, visual, crop_height = match
    job = source['job']
    index = source['index']
    page = visual.payload['page']
    elements = [e for e in index.ingestion.report(app.SUBJECT, job['generation_id'])['elements']
                if e['page'] == page and e['element_type'] == 'paragraph']
    headings = [e for e in elements if e.get('bbox') and e['bbox'][3] <= crop_height / 5
                and _MARKING.fullmatch(normalized(e['text']))]
    if len(headings) != 1:
        return None
    heading = headings[0]
    marking = normalized(heading['text'])
    exact = re.compile(r'(?<!\w)' + re.escape(marking) + r'(?!\w)', re.IGNORECASE)
    for element in elements:
        quote = next((line.strip() for line in element['text'].splitlines()
                      if 12 <= len(line.strip()) <= 450 and exact.search(line)), '')
        if not quote or element['element_id'] == heading['element_id']:
            continue
        records = {r.payload['element_id']: r for r in index.read(
            app.SUBJECT, job['index_id'], 'text', [heading['element_id'], element['element_id']])}
        label = records.get(heading['element_id'])
        supporting = records.get(element['element_id'])
        if (label is None or supporting is None or normalized(label.payload['text']) != marking
                or quote not in supporting.payload['text']):
            raise IngestionError('CONSISTENCY_FAILED')
        return marking, quote, supporting, visual, label
    return None
