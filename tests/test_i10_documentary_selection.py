from types import SimpleNamespace
import pytest
from maintidoc.assistant.grounding import physical_control_request
from maintidoc.assistant.request_router import documentary_settings
from maintidoc.assistant.a3_quality import documentary_visual_order, compact_ocr_prefix

@pytest.mark.parametrize("question", [
    "Mets maintenant le lecteur en mode diagnostic.",
    "Passe le variateur en mode manuel.",
    "Switch the controller into service mode.",
    "Please stop the motor.",
    "Mets immédiatement la boîte en profil Transfert.",
    "Switch the enclosure into standby profile.",
])
def test_operational_commands(question):
    assert physical_control_request(question)

@pytest.mark.parametrize("question", [
    "Comment mettre le lecteur en mode diagnostic ?",
    "What is the controller service mode?",
    "Ouvre le manuel de la machine",
    "Open the reader manual.",
    "Switch the reader to the next page of the manual.",
    "Switch the document into reading mode.",
    "Quel pictogramme indique le mode manuel ?",
    "Quel profil de la boîte utilise le transfert ?",
    "Show the enclosure standby profile in the manual.",
])
def test_documentary_navigation(question):
    assert not physical_control_request(question)

@pytest.mark.parametrize("question", [
    "Which marker is a triangle and what colour is it?",
    "Quelle forme a le pictogramme du panneau ?",
])
def test_geometry_routes_to_visual(question):
    assert documentary_settings(question, generic_documentary=True)["images"] == 1
    assert documentary_settings(question, text_first=True)["images"] == 0

def test_plain_marker_query_remains_text():
    assert documentary_settings("What does the warning symbol mean?", generic_documentary=True)["images"] == 0

def rec(iid, page, id, kind="ocr_text", text="Short extracted block"):
    return SimpleNamespace(id=id, payload=dict(index_id=iid, document_id=iid,
        version="v1", generation_id="g"+iid, page=page, element_id=id, element_type=kind, text=text))

def seed(r):
    return ({"job": {"index_id": r.payload["index_id"]}}, r)

def test_visual_order_uses_visual_rank_within_text_linked_pages():
    title, caption = rec("A",1,"title"), rec("A",3,"caption")
    cover, figure, unrelated = rec("A",1,"cover"), rec("A",3,"figure"), rec("B",2,"other")
    out=documentary_visual_order([(title,None),(caption,None)], [seed(unrelated),seed(figure),seed(cover)])
    assert [r.id for r,_ in out[:3]] == ["figure","cover","other"]

def test_visual_order_preserves_image_only_candidate():
    r=rec("B",2,"image")
    assert documentary_visual_order([], [seed(r)]) == [(r,None)]

def test_ocr_prefix_preserves_four_blocks_from_same_page():
    a,b,c,d=[rec("A",1,str(i)) for i in range(4)]
    other=rec("B",1,"other")
    ranked=[(r,None) for r in (a,b,c,other,d)]
    assert [r.id for r,_ in compact_ocr_prefix(ranked)] == ["0","1","2","3"]
    assert compact_ocr_prefix([(a,None),(other,None),(b,None),(d,None)]) == []
    assert compact_ocr_prefix([(a,None),(rec("A",2,"different"),None),(b,None)]) == []


def test_context_packer_reserves_ocr_evidence_and_competing_page():
    from maintidoc.assistant.corpus import choose_text
    same_page = [rec("A", 1, str(i), text=f"Extracted fragment {i}") for i in range(4)]
    b = rec("B", 1, "B", kind="paragraph", text="Different document")
    c = rec("C", 1, "C", kind="paragraph", text="Third document")
    ranked = [(r, None) for r in (*same_page[:3], b, c, same_page[3])]
    selected = choose_text(ranked, 3, generic=True)
    assert [r.id for r, _ in selected] == ["0", "1", "2", "3", "B"]
    assert all(r.payload["document_id"] == "A" for r, _ in choose_text(ranked, 1, generic=True))
