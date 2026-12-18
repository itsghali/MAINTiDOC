from copy import deepcopy
from dataclasses import dataclass, replace

import pytest

import maintidoc.assistant.runtime_manifest as module

from maintidoc.ingestion.model import IngestionError


@dataclass(frozen=True)
class Config:
    revision: int = 1

    def manifest(self):
        return {"models": {"bge": {"sha": "verified"}}}


@pytest.fixture
def environment(monkeypatch, tmp_path):

    first = tmp_path / "weights.bin"
    first.write_bytes(b"weights")

    paths = [first]
    opened = []
    closed = []

    def acquire(path):
        opened.append(path)
        return path

    monkeypatch.setattr(
        module, "_asset_paths",
        lambda config, manifest: sorted(paths)
    )
    monkeypatch.setattr(module, "_lock_file", acquire)
    monkeypatch.setattr(module, "_close_file", closed.append)

    return module.RuntimeManifestCache(), paths, opened, closed


def test_cold_and_warm(environment):
    cache, paths, opened, closed = environment
    config = Config()
    expected = config.manifest()["models"]

    models, hit = cache.get(config, expected)

    assert models == expected
    assert hit is False
    assert len(opened) == 1

    models, hit = cache.get(config, expected)

    assert hit is True
    assert models == expected
    assert len(opened) == 1
    assert not closed


def test_cache_copy_isolation(environment):
    cache, *_ = environment
    config = Config()
    expected = config.manifest()["models"]

    models, _ = cache.get(config, expected)
    models.clear()

    assert cache.get(config, expected)[0] == expected


def test_mismatched_index_manifest(environment):
    cache, *_ = environment
    config = Config()
    expected = config.manifest()["models"]

    cache.get(config, expected)

    with pytest.raises(IngestionError) as error:
        cache.get(config, {"different": "manifest"})

    assert error.value.code == "MODEL_UNAVAILABLE"


def test_configuration_change(environment):
    cache, *_ = environment
    config = Config()
    expected = config.manifest()["models"]

    cache.get(config, expected)

    with pytest.raises(IngestionError):
        cache.get(replace(config, revision=2), expected)


def test_changed_asset_invalidates(environment):
    cache, paths, *_ = environment
    config = Config()
    expected = config.manifest()["models"]

    cache.get(config, expected)

    paths[0].write_bytes(b"modified weights")

    with pytest.raises(IngestionError) as error:
        cache.get(config, expected)

    assert error.value.code == "CONSISTENCY_FAILED"

    with pytest.raises(IngestionError):
        cache.get(config, expected)


def test_added_dependency_invalidates(environment, tmp_path):
    cache, paths, *_ = environment
    config = Config()
    expected = config.manifest()["models"]

    cache.get(config, expected)

    extra = tmp_path / "extra.py"
    extra.write_text("new_dependency = True")
    paths.append(extra)

    with pytest.raises(IngestionError):
        cache.get(config, expected)


def test_missing_asset_invalidates(environment):
    cache, paths, *_ = environment
    config = Config()
    expected = config.manifest()["models"]

    cache.get(config, expected)
    paths[0].unlink()

    with pytest.raises(IngestionError):
        cache.get(config, expected)


def test_initial_mismatch_refused(environment):
    cache, _, opened, closed = environment

    with pytest.raises(IngestionError):
        cache.get(Config(), {"incorrect": "hashes"})

    assert closed == opened
    assert cache._manifest is None


def test_cold_fingerprints_assets_once_under_lock(environment, monkeypatch):
    cache, paths, opened, _ = environment
    config = Config()
    expected = config.manifest()["models"]
    calls = []

    def manifest(_):
        calls.append(tuple(opened))
        return {"models": expected}

    monkeypatch.setattr(Config, "manifest", manifest)
    assert cache.get(config, expected) == (expected, False)
    assert cache.get(config, expected) == (expected, True)
    assert calls == [tuple(paths)]


def test_tampered_lock_inventory_cannot_escape_model_root(tmp_path, monkeypatch):
    bge = tmp_path / "bge"
    clip = tmp_path / "clip"
    bge.mkdir()
    clip.mkdir()
    monkeypatch.setenv("MAINTIDOC_MODEL_ROOT", str(tmp_path))
    from maintidoc.indexing.model import IndexConfig

    config = IndexConfig(bge_path=str(bge), clip_path=str(clip))
    models = {"bge": {"path": str(bge), "files": {"../outside": "a" * 64}},
              "clip": {"path": str(clip), "files": {"weights.bin": "b" * 64}}}
    with pytest.raises(IngestionError, match="CONSISTENCY_FAILED"):
        module._asset_paths(config, {"models": models})


def test_lock_failure_cleans_up(environment, monkeypatch, tmp_path):
    cache, paths, opened, closed = environment

    second = tmp_path / "z-second.bin"
    second.write_bytes(b"second")
    paths.append(second)

    def acquire(path):
        if path == second:
            raise OSError("sharing violation")
        opened.append(path)
        return path

    monkeypatch.setattr(module, "_lock_file", acquire)

    with pytest.raises(IngestionError):
        cache.get(Config(), Config().manifest()["models"])

    assert closed == opened
    assert cache._manifest is None
