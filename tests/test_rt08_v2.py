"""Keep the diagnostic component matcher frozen while broadening evaluation."""

import importlib.util
from pathlib import Path

import pytest


PATH = Path(__file__).resolve().parents[1] / "scripts/phase6/rt08_v2.py"
SPEC = importlib.util.spec_from_file_location("rt08_v2", PATH)
v2 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(v2)


def row(reference, description, equipment="5400"):
    return dict(
        text=f"1\n{reference}\n{description}",
        chunk_kind="catalogue_record",
        section_anchor={"text": equipment},
    )


@pytest.fixture
def catalogue():
    parsed, excluded = v2.parse({
        "lens": row("54005", "Lens"),
        "screw": row("80843A", "Screw, lens clamp"),
        "cover": row("54008", "Exhalation housing cover"),
        "housing": row("54007", "Exhalation housing"),
        "other_scope": row("54002", "Exhalation housing cover", "7600"),
        "unsupported": row("S3KCC", "Carrier"),
    })
    assert excluded == {"unsupported_reference_format": 1}
    return parsed


@pytest.mark.parametrize(("question", "equipment", "expected"), [
    ("What is the part number of the exhalation housing cover?", "5400", "54008"),
    ("What is the part number of the exhalation housing?", "5400", "54007"),
    ("What is the part number of the lens clamp screw?", "5400", "80843A"),
    ("What is the part number of the screw lens clamp?", "5400", "80843A"),
    ("What component corresponds to part number 80843A?", "5400", "80843A"),
    ("Quel est le numéro de référence de lens ?", "5400", "54005"),
    ("Compare references 54007 and 54008", "5400", None),
    ("How do I replace the exhalation housing cover?", "5400", None),
    ("What is the part number of the lens and gasket?", "5400", None),
    ("What is the part number of the lens clamp?", "5400", None),
    ("What is the part number of the lens?", None, None),
    ("What component corresponds to part number 54007 and 54008?", "5400", None),
    ("What component corresponds to part number S3KCC?", "5400", None),
])
def test_diagnostic_replay(catalogue, question, equipment, expected):
    result = v2.resolve(question, catalogue, equipment, catalogue)
    assert result.get("reference") == expected
    assert (result["decision"] == "BYPASS_CANDIDATE") == (expected is not None)


def test_eligibility_precedes_matching(catalogue):
    result = v2.resolve(
        "What is the part number of the exhalation housing cover?",
        ["housing", "other_scope"], "5400", catalogue,
    )
    assert result["decision"] == "FALLBACK"


def test_conflicting_references_stay_ambiguous(catalogue):
    catalogue.update(v2.parse({"duplicate": row("54009", "Lens")})[0])
    assert v2.resolve(
        "What is the part number of the lens?", catalogue, "5400", catalogue,
    )["decision"] == "AMBIGUOUS"
