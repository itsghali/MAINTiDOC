"""Request placement and service wiring tests."""

import ast
from pathlib import Path

import pytest

from maintidoc.assistant.request_router import (
    Placement,
    query_placement,
)
from maintidoc.ingestion.model import IngestionError


@pytest.mark.parametrize("question", [
    "What is the maximum capacity?",
    "How to replace the motor?",
    "5400 parts?",
])
def test_text_query_cpu(question):
    assert query_placement(question) == Placement.CPU


def test_visual_query_cuda():
    assert query_placement(
        "Identify the component",
        visual_query="motor diagram",
    ) == Placement.CUDA


def test_photo_query_cuda():
    assert query_placement(
        "Identify this component",
        photo="photo.img",
    ) == Placement.CUDA


def test_base64_query_cuda():
    assert query_placement(
        "Identify this component",
        photo_base64="YWJj",
    ) == Placement.CUDA


def test_whitespace_visual_query_cpu():
    assert query_placement(
        "Maximum capacity?",
        visual_query="   ",
    ) == Placement.CPU


@pytest.mark.parametrize("question", [
    "",
    "   ",
    None,
    123,
    "x" * 2001,
])
def test_invalid_question(question):
    with pytest.raises(IngestionError) as error:
        query_placement(question)

    assert error.value.code == "INVALID_REQUEST"


@pytest.mark.parametrize("visual_query", [
    None,
    123,
    [],
    "x" * 501,
])
def test_invalid_visual_query(visual_query):
    with pytest.raises(IngestionError) as error:
        query_placement(
            "Valid question",
            visual_query=visual_query,
        )

    assert error.value.code == "INVALID_REQUEST"


@pytest.mark.parametrize("photo", [
    "",
    "   ",
    123,
    [],
])
def test_invalid_photo(photo):
    with pytest.raises(IngestionError) as error:
        query_placement("Valid question", photo=photo)

    assert error.value.code == "INVALID_REQUEST"


def test_conflicting_photo_inputs():
    with pytest.raises(IngestionError) as error:
        query_placement(
            "Valid question",
            photo="photo.img",
            photo_base64="YWJj",
        )

    assert error.value.code == "INVALID_REQUEST"


def test_service_query_placement_wiring():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts/phase1/assistant_service.py"
    )

    tree = ast.parse(path.read_text(encoding="utf-8"))

    ask = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "ask"
    )

    router_calls = [
        node for node in ast.walk(ask)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "query_placement"
    ]

    assert len(router_calls) == 1

    worker_calls = [
        node for node in ast.walk(ask)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "worker"
        and len(node.args) >= 3
        and isinstance(node.args[2], ast.Constant)
        and node.args[2].value == "query"
    ]

    assert len(worker_calls) == 1

    placement = next(
        kw.value
        for kw in worker_calls[0].keywords
        if kw.arg == "worker_placement"
    )

    assert isinstance(placement, ast.Name)
    assert placement.id == "placement"

    assert router_calls[0].lineno < worker_calls[0].lineno


@pytest.mark.parametrize(
    "kwargs,expected",
    [
        ({}, "cpu_fp32"),
        ({"visual_query": "motor"}, "cuda"),
        ({"photo": "photo.img"}, "cuda"),
    ],
)
def test_worker_manager_selection(kwargs, expected):
    from maintidoc.assistant.worker_manager import WorkerManager

    class Process:
        def poll(self):
            return None

    class Client:
        def __init__(self, profile):
            self.profile = profile
            self.process = Process()

        def close(self):
            pass

    managers = {
        "cpu_fp32": WorkerManager(Client),
        "cuda": WorkerManager(Client),
    }

    try:
        placement = query_placement(
            "Identify the component",
            **kwargs,
        ).value

        assert placement == expected

        with managers[placement].session(placement) as client:
            assert client.profile == expected

    finally:
        for manager in managers.values():
            manager.release()


@pytest.mark.parametrize("question", [
    "Cause exacte de la panne quand voyant orange allumé ?",
    "Que signifie un voyant rouge clignotant ?",
    "What does an amber warning light mean?",
    "Quelle est la tension nominale inscrite sur la plaque moteur ?",
    "What is the recommended replacement interval in the maintenance table?",
    "Quelle est la valeur maximale du tableau de spécifications ?",
    "Quelle procédure suivre si la pompe s'arrête ?",
    "Que signifie le symbole de surcharge ?",
    "Quel est le code erreur associé à une température élevée ?",
])
def test_text_first_documentary_queries_do_not_activate_visual_worker(question):
    from maintidoc.assistant.request_router import documentary_settings
    settings = documentary_settings(question, text_first=True)
    assert settings["visual"] == "" and settings["images"] == 0
    assert query_placement(question, settings["visual"]) == Placement.CPU


@pytest.mark.parametrize("question", [
    "Montre-moi le schéma de câblage.",
    "Où se trouve le fusible sur le schéma ?",
    "Describe the diagram.",
    "Show me the illustration of the assembly.",
    "Analyse l'image.",
    "Décris l’illustration.",
    "Quel connecteur est indiqué dans la figure 2 ?",
    "What part is visible in the drawing?",
    "Which connector is visible in the wiring cabinet diagram?",
    "What is shown in the calibration board schematic?",
])
def test_text_first_explicit_visual_queries_preserve_visual_path(question):
    from maintidoc.assistant.request_router import documentary_settings
    settings = documentary_settings(question, text_first=True)
    assert settings["visual"] and settings["images"] == 1
    assert query_placement(question, settings["visual"]) == Placement.CUDA


def test_text_first_camera_input_and_legacy_behavior(monkeypatch):
    from maintidoc.assistant.request_router import documentary_settings
    q = "Cause exacte de la panne quand voyant orange allumé ?"
    monkeypatch.delenv("MAINTIDOC_TEXT_FIRST", raising=False)
    assert documentary_settings(q)["visual"]
    monkeypatch.setenv("MAINTIDOC_TEXT_FIRST", "1")
    assert documentary_settings(q)["images"] == 0
    settings = documentary_settings(q, photo="registered-frame")
    assert settings["images"] == 1
    assert query_placement(q, settings["visual"], photo="registered-frame") == Placement.CUDA
    assert documentary_settings("Liste tous les défauts visibles sur le schéma.", text_first=True)["visual"] == ""


def test_document_visual_text_can_reuse_cpu_but_photo_stays_cuda():
    question = "Which connector is visible in the wiring cabinet diagram?"
    assert query_placement(question, question, cpu_visual_text=True) == Placement.CPU
    assert query_placement(question, question, photo="frame", cpu_visual_text=True) == Placement.CUDA
