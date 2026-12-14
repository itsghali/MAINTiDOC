from copy import deepcopy
from types import SimpleNamespace

import pytest

from maintidoc.assistant.context_packing import (
    pack_texts, section_metadata, prompt_source,
    contextual_manifest, section_fields
)
from maintidoc.assistant.grounding import (
    validate_packet, authorize_packet
)
from maintidoc.ingestion.model import IngestionError, digest


def record(text, eid="e1"):
    return SimpleNamespace(id=eid, payload={"text":text})


def test_legacy_allocation():
    chosen = [(record("a"*1200), .8), (record("b","e2"), .9)]
    ordered, texts = pack_texts(chosen,1000)
    assert ordered == chosen
    assert list(map(len,texts)) == [500,1]


def test_adaptive_allocation_and_order():
    chosen = [(record("a"*1200), .8), (record("b","e2"), .9)]
    ordered, texts = pack_texts(chosen,1000,True)
    assert ordered == chosen[::-1]
    assert list(map(len,texts)) == [1,999]
    assert sum(map(len,texts)) == 1000


def test_individual_cap():
    chosen = [(record("a"*2000), .8)]
    _, texts = pack_texts(chosen,3000,True)
    assert len(texts[0]) == 1200


def test_neighbor_order_preserved():
    chosen = [
        (record("anchor"),.8),
        (record("neighbor","e2"),None),
        (record("other","e3"),.9)
    ]
    assert pack_texts(chosen,1000,True)[0] == chosen


@pytest.mark.parametrize("anchor", [
    None, {"page":2,"text":"5400"},
    {"page":1,"text":""}, {"page":1,"text":5400},
    {"page":True,"text":"5400"},
    {"page":1,"text":"x"*513}
])
def test_invalid_anchor(anchor):
    assert section_metadata({
        "page":1,"section_anchor":anchor
    }) is None


def test_context_policy():
    assert not contextual_manifest({"config":{}})
    assert contextual_manifest({"config":{
        "schema_revision":"s2-context-v1",
        "representation_policy":"catalogue-context-v1"
    }})


@pytest.fixture
def packet():
    source = b"original"
    text = "7\n54005\nLentille"

    evidence = dict(
        evidence_id="S1",kind="text",element_id="e1",
        point_id="p1",vector_sha256="a"*64,page=55,
        document_id="doc",version="v1",text=text,
        reranker_score=.9,source_sha256=digest(source),
        generation_id="g1",index_id="i1",
        text_sha256=digest(text.encode()),
        section_anchor={"page":55,"text":"5400"}
    )

    payload = deepcopy(evidence)
    rec = SimpleNamespace(id="p1",payload=payload)

    index = SimpleNamespace(
        _active=lambda *a:(
            {"policy_revision":1,"manifest":{}},None
        ),
        read=lambda *a:[rec],
        ingestion=SimpleNamespace(source=lambda *a:source)
    )

    return evidence,index,source


def test_authorized_section_and_prompt(packet):
    e,index,source = packet
    before = deepcopy(e)

    validate_packet([e])

    assert authorize_packet(
        index,"owner","i1",1,"g1",digest(source),[e]
    ) == source

    prompt = prompt_source(e)
    assert prompt["section_anchor"]["text"] == "5400"
    assert prompt["text"] == e["text"]
    assert e == before


def test_forged_section_refused(packet):
    e,index,source = packet
    e["section_anchor"]["text"] = "7600"

    with pytest.raises(IngestionError,match="CONSISTENCY_FAILED"):
        authorize_packet(
            index,"owner","i1",1,"g1",digest(source),[e]
        )


def test_cross_page_section_refused(packet):
    e,index,source = packet
    e["section_anchor"]["page"] = 56

    with pytest.raises(IngestionError,match="CONSISTENCY_FAILED"):
        validate_packet([e])


def test_legacy_packet_unchanged(packet):
    e,index,source = packet
    e.pop("section_anchor")
    validate_packet([e])

    assert list(prompt_source(e)) == [
        "evidence_id","page","element_id","text"
    ]
    assert section_fields(e,False) == {}
