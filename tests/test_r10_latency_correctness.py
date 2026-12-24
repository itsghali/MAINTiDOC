"""R10: GPU reranker placement, rerank depth, token-rate guard, structural builds, step completion."""
from types import SimpleNamespace

import pytest

from maintidoc.assistant import documentary_profile as dp
from maintidoc.assistant import generic_ranking
from maintidoc.assistant.semantic_grounding import extractive_step_claims, numbered_steps
from maintidoc.config import get_rerank_device, subprocess_configuration
from maintidoc.ingestion.model import IngestionError


def env_with(tmp_path, **values):
    return {"MAINTIDOC_MODEL_ROOT": str(tmp_path), **values}


# ---------------------------------------------------------------- configuration

def test_rerank_device_defaults_to_cpu_and_is_validated(tmp_path):
    assert get_rerank_device({}) == "cpu_fp32"
    assert get_rerank_device({"MAINTIDOC_RERANK_DEVICE": "cuda_fp16"}) == "cuda_fp16"
    with pytest.raises(ValueError):
        get_rerank_device({"MAINTIDOC_RERANK_DEVICE": "cuda"})
    # Default worker configuration stamp is unchanged; the GPU placement is stamped.
    assert "MAINTIDOC_RERANK_DEVICE" not in subprocess_configuration(env_with(tmp_path))
    stamped = subprocess_configuration(env_with(tmp_path, MAINTIDOC_RERANK_DEVICE="cuda_fp16"))
    assert stamped["MAINTIDOC_RERANK_DEVICE"] == "cuda_fp16"


def test_profiles_select_gpu_reranker_and_depths(tmp_path):
    interactive = dict(dp.resolve_documentary_profile(env_with(tmp_path), default="interactive").values)
    assert interactive["MAINTIDOC_RERANK_DEVICE"] == "cuda_fp16"
    assert interactive["MAINTIDOC_R2_RERANK_DEPTH"] == "40"
    generic = dict(dp.resolve_documentary_profile(
        env_with(tmp_path, MAINTIDOC_DOCUMENTARY_PROFILE="generic-comparison")).values)
    assert generic["MAINTIDOC_RERANK_DEVICE"] == "cuda_fp16"
    assert generic["MAINTIDOC_GENERIC_RERANK_DEPTH"] == "40"
    assert "MAINTIDOC_R2_RERANK_DEPTH" not in generic
    legacy = dict(dp.resolve_documentary_profile(env_with(tmp_path)).values)
    assert "MAINTIDOC_RERANK_DEVICE" not in legacy


def test_profile_overrides_allow_revert_and_reject_invalid(tmp_path):
    reverted = dict(dp.resolve_documentary_profile(
        env_with(tmp_path, MAINTIDOC_RERANK_DEVICE="cpu_fp32", MAINTIDOC_R2_RERANK_DEPTH="20"),
        default="interactive").values)
    assert reverted["MAINTIDOC_RERANK_DEVICE"] == "cpu_fp32"
    assert reverted["MAINTIDOC_R2_RERANK_DEPTH"] == "20"
    with pytest.raises(ValueError):
        dp.resolve_documentary_profile(env_with(tmp_path, MAINTIDOC_RERANK_DEVICE="gpu"), default="interactive")
    with pytest.raises(ValueError):
        dp.resolve_documentary_profile(env_with(tmp_path, MAINTIDOC_DOCUMENTARY_PROFILE="generic-comparison",
                                                MAINTIDOC_GENERIC_RERANK_DEPTH="13"))


def test_generic_deep_depth_is_bounded():
    assert generic_ranking.deep_depth({}) == 12
    assert generic_ranking.deep_depth({"MAINTIDOC_GENERIC_RERANK_DEPTH": "40"}) == 40
    with pytest.raises(IngestionError):
        generic_ranking.deep_depth({"MAINTIDOC_GENERIC_RERANK_DEPTH": "100"})


# ---------------------------------------------------------------- worker placement checks

class _Param:
    def __init__(self, device, dtype):
        self.device = SimpleNamespace(type=device)
        self.dtype = dtype

    def is_floating_point(self):
        return True


class _Model:
    def __init__(self, *params):
        self._params = params

    def parameters(self):
        return iter(self._params)


_TORCH = SimpleNamespace(float32="f32", float16="f16")


def test_check_model_allows_cuda_fp16_reranker_only_when_configured(monkeypatch):
    from maintidoc.assistant import cpu_worker
    gpu = _Model(_Param("cuda", "f16"), _Param("cuda", "f16"))
    cpu = _Model(_Param("cpu", "f32"))
    monkeypatch.setenv("MAINTIDOC_RERANK_DEVICE", "cuda_fp16")
    cpu_worker.check_model(gpu, _TORCH, "reranker")
    cpu_worker.check_model(cpu, _TORCH, "reranker")  # validated CPU fallback copy
    with pytest.raises(ValueError):
        cpu_worker.check_model(gpu, _TORCH, "bge")  # encoders never leave CPU FP32
    with pytest.raises(ValueError):
        cpu_worker.check_model(_Model(_Param("cuda", "f16"), _Param("cpu", "f32")), _TORCH, "reranker")
    with pytest.raises(ValueError):
        cpu_worker.check_model(_Model(_Param("cuda", "f32")), _TORCH, "reranker")
    monkeypatch.setenv("MAINTIDOC_RERANK_DEVICE", "cpu_fp32")
    with pytest.raises(ValueError):
        cpu_worker.check_model(gpu, _TORCH, "reranker")


def test_reranker_device_falls_back_to_cpu_when_vram_short(monkeypatch):
    from maintidoc.assistant import worker
    import sys
    fake = SimpleNamespace(cuda=SimpleNamespace(is_available=lambda: True,
                                                mem_get_info=lambda: (512 * 2**20, 8 * 2**30)))
    monkeypatch.setitem(sys.modules, "torch", fake)
    monkeypatch.setenv("MAINTIDOC_RERANK_DEVICE", "cuda_fp16")
    monkeypatch.setattr(worker, "TEXT_WORKER", True)
    assert worker.reranker_cuda_device() == "cpu"
    fake.cuda.mem_get_info = lambda: (3 * 2**30, 8 * 2**30)
    assert worker.reranker_cuda_device() == "cuda"
    # The CUDA photo worker keeps its own per-call placement.
    monkeypatch.setattr(worker, "TEXT_WORKER", False)
    assert worker.reranker_cuda_device() == "cpu"
    assert worker.reranker_placement(_Model()) == "cpu_fp32"
    assert worker.reranker_placement(_Model(_Param("cuda", "f16"))) == "cuda_fp16"


# ---------------------------------------------------------------- token-rate guard

def test_eval_rate_and_degraded_flag(monkeypatch):
    import assistant_service as app
    assert app.eval_rate({"eval_count": 10, "eval_duration": 10**9}) is None  # too short to judge
    assert app.eval_rate({"eval_count": 218, "eval_duration": 4_132_015_999}) == pytest.approx(52.76, abs=0.05)
    events = []
    monkeypatch.setattr(app, "residency_event", lambda event, **fields: events.append((event, fields)))
    app.observe_gpu_rate(7.8, "ollama.generate")
    assert app.GPU_HEALTH["degraded"] is True and events[-1][0] == "gpu_degraded"
    app.observe_gpu_rate(53.0, "ollama.generate")
    assert app.GPU_HEALTH["degraded"] is False


# ---------------------------------------------------------------- structural builds

def test_structural_extraction_flag(monkeypatch):
    import manual_processing as mp
    assert mp.structural_extraction({}) is True
    assert mp.structural_extraction({"MAINTIDOC_STRUCTURAL_EXTRACTION": "0"}) is False
    with pytest.raises(IngestionError):
        mp.structural_extraction({"MAINTIDOC_STRUCTURAL_EXTRACTION": "yes"})
    marker = object()
    assert mp.structural_service(marker) is marker  # non-service doubles are left untouched


# ---------------------------------------------------------------- procedure completion

_PROCEDURE = ("Replacement procedure. 1. Remove the cover screws. 2. Disconnect the cable. "
              "3. Replace the sensor head. 4. Refit the cover. 5. Run the self test.")


def test_numbered_steps_require_one_contiguous_list():
    steps = numbered_steps(_PROCEDURE)
    assert sorted(steps) == [1, 2, 3, 4, 5] and steps[2] == "2. Disconnect the cable."
    assert numbered_steps("1. Alpha. 2. Beta. 1. Gamma. 2. Delta. 3. Eps.") is None
    assert numbered_steps("1. Alpha. 3. Gamma. 4. Delta.") is None


def test_extractive_steps_are_exact_substrings_of_the_cited_source():
    evidence = [dict(kind="text", evidence_id="S1", text=_PROCEDURE),
                dict(kind="text", evidence_id="S2", text="1. Other. 2. List. 3. Here. 4. Not cited.")]
    answer = dict(decision="answer", claims=[dict(statement="Retirer les vis du capot.", source_id="S1",
                                                  quote="1. Remove the cover screws.")])
    extra = extractive_step_claims("Quelles sont les étapes de remplacement ?", answer, evidence)
    assert [c["quote"] for c in extra] == ["2. Disconnect the cable.", "3. Replace the sensor head.",
                                         "4. Refit the cover.", "5. Run the self test."]
    assert all(c["source_id"] == "S1" and c["quote"] in _PROCEDURE for c in extra)
    assert extra[0]["statement"] == "Étape 2 : Disconnect the cable."
    # Respects the claim cap and never fires for complete answers or non-procedures.
    assert len(extractive_step_claims("Quelles sont les étapes ?", answer, evidence, max_claims=3)) == 2
    assert extractive_step_claims("Quelle tension ?", answer, evidence) == []
    abstain = dict(answer, decision="abstain")
    assert extractive_step_claims("Quelles sont les étapes ?", abstain, evidence) == []


def test_verbatim_duplicate_claims_are_dropped_once():
    from maintidoc.assistant.orchestration import dedupe_claims
    claim = dict(statement="Il faut vérifier la version.", source_id="S1", quote="firmware version check")
    answer = dict(decision="answer", claims=[claim, dict(claim, statement="Il faut  vérifier la version. "),
                                             dict(claim, source_id="S2")])
    assert [c["source_id"] for c in dedupe_claims(answer)["claims"]] == ["S1", "S2"]
    calc = dict(answer, calculation={"op": "sum"})
    assert dedupe_claims(calc) is calc


def test_retry_prewarm_keeps_admitting_a_degraded_runtime():
    from maintidoc.security.readiness import RuntimeReadiness
    now = [0.0]
    readiness = RuntimeReadiness(prewarm_enabled=True, clock=lambda: now[0], wait_seconds=5)
    assert readiness.begin_prewarm() is True
    readiness.end_prewarm('degraded', reason='MEMORY_HEADROOM_STAGED')
    now[0] += 3600
    assert readiness.begin_prewarm(retry=True) is True
    # The retry does not flip the runtime to 'warming': requests are admitted at once.
    assert readiness.status == 'degraded'
    admission, waited = readiness.wait_until_admissible()
    assert admission == 'degraded' and waited == 0
    readiness.release()
    readiness.end_prewarm('ready')
    assert readiness.status == 'ready'


def test_startup_prewarm_still_blocks_until_ready():
    from maintidoc.security.readiness import RuntimeReadiness
    readiness = RuntimeReadiness(prewarm_enabled=True, wait_seconds=5)
    assert readiness.begin_prewarm() is True
    assert readiness.status == 'warming'
