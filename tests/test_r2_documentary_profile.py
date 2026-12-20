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
