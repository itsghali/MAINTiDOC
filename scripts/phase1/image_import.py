"""Register authorized local JPEG/PNG sources without claiming visual analysis."""
from datetime import datetime
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import tempfile
import uuid
import warnings
from zoneinfo import ZoneInfo

from PIL import Image
from manual_import import ROOT, MAINTENANCE, ManualImportError, catalogue_lock

PHOTOS = MAINTENANCE / "photos"
MAX_IMAGE_BYTES = 20_000_000
MAX_IMAGE_PIXELS = 25_000_000
FORMATS = {"JPEG": ("jpg", "image/jpeg"), "PNG": ("png", "image/png")}


def inspect_image(raw, filename):
    if not isinstance(filename, str) or not isinstance(raw, bytes) or not raw:
        raise ManualImportError("INVALID_IMAGE")
    name = filename.replace("\\", "/").rsplit("/", 1)[-1]
    name = "".join(c for c in name if c.isprintable())[:240]
    extension = Path(name).suffix.lower()
    if extension not in {".jpg", ".jpeg", ".png"}:
        raise ManualImportError("INVALID_IMAGE")
    if len(raw) > MAX_IMAGE_BYTES:
        raise ManualImportError("IMAGE_TOO_LARGE")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(raw)) as image:
                fmt, (width, height) = image.format, image.size
                if width * height > MAX_IMAGE_PIXELS:
                    raise ManualImportError("IMAGE_TOO_MANY_PIXELS")
                if fmt not in FORMATS or getattr(image, "n_frames", 1) != 1:
                    raise ManualImportError("INVALID_IMAGE")
                if (fmt == "PNG") != (extension == ".png"):
                    raise ManualImportError("INVALID_IMAGE")
                image.verify()
            # Verification of structure alone does not guarantee complete pixel data.
            with Image.open(BytesIO(raw)) as image:
                image.load()
        ext, mime = FORMATS[fmt]
        return dict(original_filename=name, width=width, height=height, format=fmt,
                    extension=ext, mime=mime, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    except ManualImportError:
        raise
    except (Image.DecompressionBombWarning, Image.DecompressionBombError):
        raise ManualImportError("IMAGE_TOO_MANY_PIXELS") from None
    except Exception:
        raise ManualImportError("INVALID_IMAGE") from None


def registered_images(root=ROOT):
    path = root / PHOTOS / "catalogue.json"
    if not path.exists():
        return []
    try:
        images = json.loads(path.read_text(encoding="utf-8"))["images"]
        if not isinstance(images, list) or any(
            not isinstance(entry, dict)
            or not isinstance(entry.get("original_filename"), str)
            or not isinstance(entry.get("path"), str)
            or not isinstance(entry.get("sha256"), str)
            or len(entry["sha256"]) != 64
            or any(c not in "0123456789abcdef" for c in entry["sha256"])
            for entry in images
        ):
            raise ValueError()
        return images
    except Exception:
        raise ManualImportError("INVALID_CATALOGUE") from None


def read_registered_image(entry, root=ROOT):
    try:
        path = (root / entry["path"]).resolve()
        if not path.is_relative_to((root / PHOTOS).resolve()):
            raise ManualImportError("SOURCE_MISMATCH")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise ManualImportError("SOURCE_MISMATCH")
        inspect_image(raw, entry["original_filename"])
        return raw
    except ManualImportError:
        raise
    except Exception:
        raise ManualImportError("STORAGE_UNAVAILABLE") from None


def register_image(raw, filename, authorized, root=ROOT):
    if authorized is not True:
        raise ManualImportError("AUTHORIZATION_REQUIRED")
    inspection = inspect_image(raw, filename)
    directory = (root / PHOTOS).resolve()
    try:
        with catalogue_lock(directory):
            catalogue_path = directory / "catalogue.json"
            previous = catalogue_path.read_bytes() if catalogue_path.exists() else None
            images = registered_images(root)
            for entry in images:
                if entry.get("sha256") == inspection["sha256"]:
                    read_registered_image(entry, root)
                    return {"created": False, "image": entry}
            target = directory / (inspection["sha256"] + "." + inspection["extension"])
            if not target.resolve().is_relative_to(directory):
                raise ManualImportError("SOURCE_MISMATCH")
            if target.exists():
                if hashlib.sha256(target.read_bytes()).hexdigest() != inspection["sha256"]:
                    raise ManualImportError("SOURCE_MISMATCH")
            else:
                with target.open("xb") as output:
                    output.write(raw)
                    output.flush()
                    os.fsync(output.fileno())
            now = datetime.now(ZoneInfo("Africa/Casablanca")).isoformat()
            entry = dict(inspection, path=target.relative_to(root.resolve()).as_posix(),
                         registered_at=now, status="SOURCE_REGISTERED_NOT_ANALYZED_NOT_INDEXED",
                         usage_authorization="Owner confirms authorized local project use; no public redistribution rights asserted.",
                         authorized_groups=None, authorization_status="No service ACL assigned by source registration.")
            images.append(entry)
            catalogue = dict(schema_revision="photo-source-v1", images=images, updated_at=now, change="CHG-0088")
            if previous:
                history = directory / "catalogue_history"
                history.mkdir(exist_ok=True)
                if not history.resolve().is_relative_to(directory):
                    raise ManualImportError("SOURCE_MISMATCH")
                with (history / (uuid.uuid4().hex + ".json")).open("xb") as output:
                    output.write(previous)
            with tempfile.NamedTemporaryFile(dir=directory, suffix=".tmp", delete=False) as output:
                output.write((json.dumps(catalogue, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
                output.flush()
                os.fsync(output.fileno())
                temporary = output.name
            os.replace(temporary, catalogue_path)
            return {"created": True, "image": entry}
    except ManualImportError:
        raise
    except Exception:
        raise ManualImportError("STORAGE_UNAVAILABLE") from None
