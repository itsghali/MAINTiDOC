"""Image registration checks with real embedded assets; writes use temporary roots."""
from pathlib import Path
import json
import sys
from types import SimpleNamespace

import pymupdf
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/phase1"))
import image_import as images
from manual_import import ManualImportError, catalogue_lock

pytestmark = pytest.mark.requires_local_assets(kind="manuals")


@pytest.fixture(scope="module")
def assets():
    result = {"png": [], "jpeg": []}
    source = next((ROOT / images.MAINTENANCE).glob("11065*.pdf"))
    seen = set()
    with pymupdf.open(source) as pdf:
        for page in pdf:
            for item in page.get_images():
                if item[0] in seen:
                    continue
                seen.add(item[0])
                asset = pdf.extract_image(item[0])
                if asset["ext"] in result:
                    result[asset["ext"]].append(asset["image"])
            if len(result["png"]) >= 2 and result["jpeg"]:
                break
    assert len(result["png"]) >= 2 and result["jpeg"]
    return result


@pytest.mark.parametrize("extension", ["png", "jpeg"])
def test_real_image_import_preserves_bytes_and_duplicate_is_noop(tmp_path, assets, extension):
    raw = assets[extension][0]
    first = images.register_image(raw, "../../photo." + extension, True, tmp_path)
    assert first["created"]
    entry = first["image"]
    assert entry["original_filename"] == "photo." + extension
    assert entry["width"] > 0 and entry["height"] > 0
    assert entry["status"] == "SOURCE_REGISTERED_NOT_ANALYZED_NOT_INDEXED"
    assert entry["authorized_groups"] is None
    assert images.read_registered_image(entry, tmp_path) == raw
    path = tmp_path / images.PHOTOS / "catalogue.json"
    previous = path.read_bytes()
    assert not images.register_image(raw, "renamed." + extension, True, tmp_path)["created"]
    assert path.read_bytes() == previous
    assert not (tmp_path / images.MAINTENANCE / "catalogue.json").exists()


def test_missing_authorization_does_not_write(tmp_path, assets):
    with pytest.raises(ManualImportError, match="AUTHORIZATION_REQUIRED"):
        images.register_image(assets["png"][0], "photo.png", False, tmp_path)
    assert not (tmp_path / images.PHOTOS).exists()


@pytest.mark.parametrize("kind", ["wrong_extension", "wrong_format", "non_image", "truncated"])
def test_invalid_image_is_rejected_before_writing(tmp_path, assets, kind):
    raw, name = assets["png"][0], "photo.png"
    if kind == "wrong_extension":
        name = "photo.svg"
    elif kind == "wrong_format":
        name = "photo.jpg"
    elif kind == "non_image":
        raw = b"%PDF-1.7\nnot an image"
    elif kind == "truncated":
        raw = raw[:60]
    with pytest.raises(ManualImportError, match="INVALID_IMAGE"):
        images.register_image(raw, name, True, tmp_path)
    assert not (tmp_path / images.PHOTOS).exists()


@pytest.mark.parametrize("setting,value,error", [("MAX_IMAGE_BYTES", 10, "IMAGE_TOO_LARGE"),
                                                 ("MAX_IMAGE_PIXELS", 1, "IMAGE_TOO_MANY_PIXELS")])
def test_image_bounds(tmp_path, assets, monkeypatch, setting, value, error):
    monkeypatch.setattr(images, setting, value)
    with pytest.raises(ManualImportError, match=error):
        images.register_image(assets["png"][0], "photo.png", True, tmp_path)
    assert not (tmp_path / images.PHOTOS).exists()


def test_two_images_with_same_name_keep_sources_and_history(tmp_path, assets):
    first = images.register_image(assets["png"][0], "photo.png", True, tmp_path)
    path = tmp_path / images.PHOTOS / "catalogue.json"
    previous = path.read_bytes()
    second = images.register_image(assets["png"][1], "photo.png", True, tmp_path)
    assert first["image"]["path"] != second["image"]["path"]
    assert images.read_registered_image(first["image"], tmp_path) == assets["png"][0]
    assert images.read_registered_image(second["image"], tmp_path) == assets["png"][1]
    assert len(images.registered_images(tmp_path)) == 2
    assert next((path.parent / "catalogue_history").glob("*.json")).read_bytes() == previous


def test_tampered_source_is_refused_without_overwriting(tmp_path, assets):
    entry = images.register_image(assets["png"][0], "photo.png", True, tmp_path)["image"]
    path = tmp_path / entry["path"]
    altered = path.read_bytes() + b"changed"
    path.write_bytes(altered)
    with pytest.raises(ManualImportError, match="SOURCE_MISMATCH"):
        images.register_image(assets["png"][0], "photo.png", True, tmp_path)
    assert path.read_bytes() == altered


def test_path_outside_photo_registry_is_refused(tmp_path):
    with pytest.raises(ManualImportError, match="SOURCE_MISMATCH"):
        images.read_registered_image({"path": "../outside.png", "sha256": "0" * 64}, tmp_path)


def test_invalid_photo_catalogue_is_refused(tmp_path):
    directory = tmp_path / images.PHOTOS
    directory.mkdir(parents=True)
    (directory / "catalogue.json").write_text('{"images":[{}]}', encoding="utf-8")
    with pytest.raises(ManualImportError, match="INVALID_CATALOGUE"):
        images.registered_images(tmp_path)


def test_busy_import_does_not_publish_a_catalogue(tmp_path, assets):
    with catalogue_lock(tmp_path / images.PHOTOS):
        with pytest.raises(ManualImportError, match="BUSY"):
            images.register_image(assets["png"][0], "photo.png", True, tmp_path)
    assert not (tmp_path / images.PHOTOS / "catalogue.json").exists()


def test_image_form_registers_previews_and_detects_duplicate(tmp_path, assets, monkeypatch):
    import streamlit as st
    original_register, original_read, original_list = images.register_image, images.read_registered_image, images.registered_images
    upload = SimpleNamespace(name="photo.png", getvalue=lambda: assets["png"][0])
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: upload if kwargs.get("key") == "new_file" else None)
    monkeypatch.setattr(images, "register_image", lambda raw, name, authorized: original_register(raw, name, authorized, tmp_path))
    monkeypatch.setattr(images, "read_registered_image", lambda entry, root=tmp_path: original_read(entry, root))
    monkeypatch.setattr(images, "registered_images", lambda root=tmp_path: original_list(root))
    import assistant_ui
    monkeypatch.setattr(assistant_ui, "registered_images", lambda: original_list(tmp_path))
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    at.checkbox(key="file_usage_authorized").check().run()
    assert not at.exception
    assert any("Image enregistrée localement" in item.value for item in at.success), [item.value for item in at.error]
    assert at.session_state["assistant_photo"] == at.session_state["selected_photo"]
    assert at.selectbox(key="assistant_photo").value == original_list(tmp_path)[0]["sha256"]
    assert any("Aperçu de l’image importée" == image.proto.imgs[0].alt for image in at.get("image"))
    previous = (tmp_path / images.PHOTOS / "catalogue.json").read_bytes()
    del at.session_state["last_file_attempt"]
    at.run()
    assert not at.exception
    assert any("déjà enregistrée" in item.value for item in at.success)
    assert (tmp_path / images.PHOTOS / "catalogue.json").read_bytes() == previous
