"""P02b (CHG-0469): photo-pair case file on the owner's phone photographs.

Owner decision (CHG-0460): phone photos of PRINTED / SCREEN manual figures (not real
devices; SAN-LAB 2000 is fictitious) in ``data/phase7/s2/p02b/photos-real/``,
registered TEST_ONLY as "photo of printed figure" with provenance. Same two
questions and references as the P02 photo pair (CHG-0416), so results compare.

The tool writes a metadata-stripped copy of each photograph (pixels re-encoded,
EXIF/GPS dropped) used for the upload, a provenance record (both SHA-256, size,
whether the original carried EXIF/GPS, never the values) and the Web case file
``data/phase7/s2/p02b/web-cases/p02b-photo-real.json``. Originals are untouched.

    python scripts/phase7/recovery/p02b_photo_real_cases.py --san <photo> --searchline <photo>
"""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'data/phase7/s2/p02b/photos-real'
NATURE = 'photo of printed figure (owner phone photograph of a printed/screen manual figure), TEST_ONLY; not a real device'
CASES = {
    'san': dict(id='photo-real-san-fig04', category='photo_real_san',
                question='Sur cette photo du panneau du SAN-LAB 2000, le voyant orange est allumé : que faut-il en conclure ?',
                expected_decision='clarify',
                reference=dict(expected_answer=("La photo seule ne suffit pas a identifier la cause : demander le code "
                                                "d'alarme (AL-01, AL-02 ou AL-04 sont orange), le modele et le contexte."),
                               evidence=[dict(document='san', page=5, kind='text',
                                              quote='ne suffit PAS a identifier la cause')])),
    'searchline': dict(id='photo-real-searchline', category='photo_real_searchline',
                       question="Quel est l'équipement sur cette photo et quelle est sa plage d'alimentation électrique ?",
                       expected_decision='answer',
                       reference=dict(expected_answer='Searchline Excel ; alimentation 18 a 32 V cc.',
                                      evidence=[dict(document='searchline', page=1, kind='text',
                                                     quote='Searchline Excel')])),
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stripped_copy(source, target):
    with Image.open(source) as image:
        exif = image.getexif()
        had_exif, had_gps = bool(exif), bool(exif.get_ifd(0x8825)) if exif else False
        from PIL import ImageOps
        clean = ImageOps.exif_transpose(image).convert('RGB')
        size = clean.size
        clean.save(target, format='JPEG', quality=92)
    return had_exif, had_gps, size


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--san', type=Path, required=True)
    parser.add_argument('--searchline', type=Path, required=True)
    args = parser.parse_args()
    provenance, cases = [], []
    for key, source in (('san', args.san), ('searchline', args.searchline)):
        target = OUT / f'upload-{key}.jpg'
        had_exif, had_gps, size = stripped_copy(source, target)
        provenance.append(dict(original=source.as_posix(), original_sha256=sha(source),
                               upload=target.relative_to(ROOT).as_posix(), upload_sha256=sha(target),
                               pixels=list(size), original_had_exif=had_exif, original_had_gps=had_gps,
                               nature=NATURE))
        case = dict(CASES[key], perf_phase='warm', conversation_group=CASES[key]['id'], required_facts=[],
                    required_sources=[], min_claims=0, photo_path=target.relative_to(ROOT).as_posix(),
                    photo_sha256=sha(target))
        cases.append(case)
    (OUT / 'provenance.json').write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding='utf-8')
    web = ROOT / 'data/phase7/s2/p02b/web-cases/p02b-photo-real.json'
    web.write_text(json.dumps(dict(cohort='p02b-photo-real', tune_allowed=False, cases=cases), ensure_ascii=False,
                              indent=1) + '\n', encoding='utf-8')
    print(json.dumps(dict(web_cases=web.relative_to(ROOT).as_posix(), sha256=sha(web),
                          provenance=[{k: p[k] for k in ('upload', 'upload_sha256', 'original_had_gps')}
                                      for p in provenance]), indent=2))


if __name__ == '__main__':
    main()
