from copy import deepcopy
from dataclasses import asdict
from types import SimpleNamespace
from contextlib import nullcontext

import pytest

import maintidoc.context_index as ctx
from maintidoc.indexing.model import IndexConfig
from maintidoc.ingestion.model import IngestionError
from maintidoc.recovery.service import Recovery


@pytest.fixture
def fake_manifest(monkeypatch):
    def manifest(self):
        config = asdict(self)
        config["runtime_versions"] = dict(self.runtime_versions)
        return {
            "config": config,
            "models": {"bge": {"test": True}},
            "implementation_sha256": "a" * 64,
        }

    monkeypatch.setattr(IndexConfig, "manifest", manifest)


def test_legacy_configuration_preserved(fake_manifest):
    old = IndexConfig().manifest()

    recovered = ctx.config_from_record(old["config"])

    assert type(recovered) is IndexConfig
    assert recovered.manifest() == old


def test_context_identity_is_distinct(fake_manifest):
    old = IndexConfig().manifest()
    new = ctx.ContextIndexConfig().manifest()

    assert new["models"] == old["models"]
    assert new["implementation_sha256"] != (
        old["implementation_sha256"]
    )

    assert new["config"]["representation_policy"] == (
        ctx.CANDIDATE_POLICY
    )

    restored = ctx.config_from_record(new["config"])
    assert restored.manifest() == new


def test_invalid_policy_refused(fake_manifest):
    config = ctx.ContextIndexConfig().manifest()["config"]
    config["representation_policy"] = "unknown"

    with pytest.raises(IngestionError, match="INVALID_CONFIG"):
        ctx.config_from_record(config)


def test_missing_context_policy_refused():
    with pytest.raises(IngestionError, match="INVALID_CONFIG"):
        ctx.config_from_record({
            "schema_revision": ctx.CONTEXT_SCHEMA
        })


def test_recovery_accepts_both_versions(fake_manifest):
    legacy = IndexConfig().manifest()
    candidate = ctx.ContextIndexConfig().manifest()

    data = {
        "s2_index_runs": [
            {"manifest": {"models": legacy}},
            {"manifest": {"models": candidate}},
        ]
    }

    Recovery._models(data)


def test_recovery_rejects_changed_implementation(fake_manifest):
    candidate = ctx.ContextIndexConfig().manifest()
    candidate["implementation_sha256"] = "0" * 64

    with pytest.raises(IngestionError, match="MODEL_UNAVAILABLE"):
        Recovery._models({
            "s2_index_runs": [
                {"manifest": {"models": candidate}}
            ]
        })


def test_contextual_build_preserves_original_payload(
    fake_manifest, monkeypatch
):
    element = {
        "element_id": "p55-catalogue-1",
        "element_type": "paragraph",
        "chunk_kind": "catalogue_record",
        "page": 55,
        "text": "7\n54005\nLentille",
        "normalized_text": "7\n54005\nLentille",
        "section_anchor": {"page": 55, "text": "5400"},
        "authorized_groups": ["fixture_a"],
    }

    before = deepcopy(element)
    row = {
        "document_id": "fixture",
        "version": "v1",
        "source_sha256": "b" * 64,
        "authorized_groups": ["fixture_a"],
    }

    encoded = []
    written = []
    activated = []

    service = object.__new__(ctx.ContextIndexService)
    service.config = ctx.ContextIndexConfig()

    service.ingestion = SimpleNamespace(
        source=lambda *a: b"test",
        database=SimpleNamespace(
            lock=lambda *a: nullcontext()
        )
    )

    service.database = SimpleNamespace(
        reserve=lambda *a: {"status": "BUILDING"},
        activate=lambda *a: activated.append(a),
        fail=lambda *a: None
    )

    service.vectors = SimpleNamespace(
        write=lambda kind, iid, elements, vectors:
            written.append((kind, deepcopy(elements)))
    )

    service._source = lambda *a, **kw: (
        row, {"elements": [element]}
    )

    service._verify = lambda *a, **kw: None
    service._active = lambda *a: (row, None)

    def encode(config, ingestion, texts, images):
        encoded.extend(texts)
        return {
            "text": [[1.0] + [0.0] * 1023],
            "visual": [],
            "execution": {},
        }

    monkeypatch.setattr(ctx, "encode", encode)

    result = service._build("writer", "generation-test")

    assert encoded == [
        "Section : 5400\n7\n54005\nLentille"
    ]

    assert element == before
    assert dict(written)["text"] == [before]
    assert len(activated) == 1
    assert result["models"]["config"][
        "representation_policy"
    ] == ctx.CANDIDATE_POLICY
