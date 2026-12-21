from types import SimpleNamespace

import pytest

from maintidoc.assistant.documentary_profile import (
    PROFILE, require_documentary_profile, resolve_documentary_profile,
)
from maintidoc.assistant.request_router import scoped_documentary_settings
from maintidoc.observability import worker_environment


def test_web_and_direct_use_identical_pinned_profile():
    web = resolve_documentary_profile(default="interactive")
    direct = resolve_documentary_profile({PROFILE: "interactive"}, default="generic-comparison")
    assert web == direct
    assert web.fingerprint == direct.fingerprint
    assert web.fingerprint != resolve_documentary_profile(default="generic-comparison").fingerprint


def test_fingerprint_effective_not_profile_name_and_round_trips():
    env = {"MAINTIDOC_WEB_ORIGIN": "not-in-inference-profile",
           "MAINTIDOC_RERANK_BATCH_SIZE": "8"}
    profile = resolve_documentary_profile(env, default="interactive")
    profile.apply(env)
    assert resolve_documentary_profile(env) == profile
    assert env["MAINTIDOC_WEB_ORIGIN"] == "not-in-inference-profile"
    assert "MAINTIDOC_WEB_ORIGIN" not in profile.audit()["effective"]
    assert worker_environment(env)["MAINTIDOC_RERANK_BATCH_SIZE"] == "8"
    assert "MAINTIDOC_WEB_ORIGIN" not in worker_environment(env)


@pytest.mark.parametrize("env", [
    {PROFILE: "unknown"},
    {"MAINTIDOC_TEXT_FIRST": "true"},
    {"MAINTIDOC_RERANK_BATCH_SIZE": "16"},
    {"MAINTIDOC_CPU_IDLE_SECONDS": "1801"},
    {"MAINTIDOC_OLLAMA_KEEP_ALIVE": "4h"},
    {"MAINTIDOC_GENERIC_PREVIEW": "1", "MAINTIDOC_CANDIDATE_RETRIEVAL": "0"},
    {"MAINTIDOC_GENERIC_PREVIEW": "1", "MAINTIDOC_REQUEST_ADAPTER_REUSE": "0"},
    {"MAINTIDOC_DECISION_RECOVERY": "true"},
    {"MAINTIDOC_R2_EVIDENCE_CONTRACT": "1"},
])
def test_invalid_settings_fail_before_app_start(env):
    with pytest.raises(ValueError):
        resolve_documentary_profile(env, default="interactive")


def test_imported_adapter_profile_cannot_silently_change():
    p = resolve_documentary_profile(default="interactive")
    adapter = SimpleNamespace(DOCUMENTARY_PROFILE_FINGERPRINT=p.fingerprint)
    require_documentary_profile(adapter, p)
    with pytest.raises(RuntimeError, match="fresh process"):
        require_documentary_profile(adapter, resolve_documentary_profile(default="generic-comparison"))


@pytest.mark.parametrize("name,pages", [("interactive",3),("generic-comparison",5)])
def test_shared_router_respects_selected_evidence_budget(name, pages, monkeypatch):
    profile = resolve_documentary_profile({PROFILE: name})
    for key, value in profile.values:
        monkeypatch.setenv(key, value)
    adapter = SimpleNamespace(CANDIDATE_GENERIC_RANKING=name == "generic-comparison")
    answer = scoped_documentary_settings(adapter, "Quel niveau est prescrit ?")
    assert answer == {"context": 4096, "pages": pages, "images": 0, "visual": ""}


def test_switching_to_generic_changes_only_the_rank_and_answer_bundle():
    interactive = dict(resolve_documentary_profile(default="interactive").values)
    generic = dict(resolve_documentary_profile(default="generic-comparison").values)
    # R10: the interactive candidate route widens with R2 depth 40; the generic
    # route widens its own deep prefix instead.
    assert {name for name in interactive.keys() | generic.keys()
            if interactive.get(name) != generic.get(name)} == {
        "MAINTIDOC_GENERIC_PREVIEW", "MAINTIDOC_R2_RERANK_DEPTH", "MAINTIDOC_GENERIC_RERANK_DEPTH",
    }


def test_explicit_recovery_override_is_fingerprinted_and_rolls_back():
    defaults = resolve_documentary_profile(default="interactive")
    trial = resolve_documentary_profile({"MAINTIDOC_DECISION_RECOVERY": "1",
                                         "MAINTIDOC_R2_PAGE_DEDUPE": "1"}, default="interactive")
    assert trial.fingerprint != defaults.fingerprint
    applied = {"MAINTIDOC_IDP_RECHECK_SECONDS": "0"}
    trial.apply(applied)
    defaults.apply(applied)
    assert resolve_documentary_profile(applied) == defaults
    assert applied["MAINTIDOC_IDP_RECHECK_SECONDS"] == "0"


@pytest.mark.parametrize("profile_name,pages", [("interactive", 3), ("generic-comparison", 5)])
def test_web_and_direct_dispatch_identically_after_admission(profile_name, pages, monkeypatch, tmp_path):
    from maintidoc.security import documents
    from maintidoc.security.governance import Governance
    from cryptography.fernet import Fernet

    profile = resolve_documentary_profile(default=profile_name)
    for key, value in profile.values:
        monkeypatch.setenv(key, value)
    calls = []
    result = dict(orchestration={"session_id": "fixture"}, answer={"decision": "clarify"},
                  evidence=[], execution={"budget": {"model": 0}}, internal="private")

    def graph(document, question, *, app, **settings):
        assert app.EXECUTION_ROOT.is_dir()
        calls.append((document, question, settings))
        return result

    monkeypatch.setattr(documents, "ask_workflow", graph)
    governance = Governance(tmp_path, Fernet.generate_key().decode())
    documentary = documents.Documentary(None, tmp_path, None, governance)
    app = SimpleNamespace(SUBJECT="reader", check=lambda: None,
                          CANDIDATE_GENERIC_RANKING=profile_name == "generic-comparison")
    question = "Quel niveau est prescrit ?"
    public = documentary.ask(app, question, conversation_context="Contexte technique")
    direct, settings = documentary.execute(app, question, conversation_context="Contexte technique")

    assert calls[0] == calls[1]
    assert calls[0][2] == dict(visual_query="", photo_sha=None, pages=pages, images=0, context=4096,
                               documentary_only=True, corpus_mode=True, conversation_context="Contexte technique")
    assert settings["pages"] == pages
    assert public == documents.public_result(direct)
    assert "internal" not in public
