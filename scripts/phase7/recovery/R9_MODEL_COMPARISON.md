# R9 — Controlled Model Comparison and Inference Optimization

**Status:** **Awaiting Validation** (`CHG-0390`, 2026-12-21). The production model configuration has not changed. It still runs `qwen3.5:4b-q8_0` (`e15635ee93129fd2086640926e900c37589c5167561104abc3914bd6644c7e07`) for generation and verification. The active corpus remains **A**; candidate **B** stays isolated, and the capture verified `active_pointers equal: true`. P7-S2 remains open and P7-S3 has not started.
**Evidence:** [`data/phase7/s2/recovery/r9-model-comparison/`](../../../data/phase7/s2/recovery/r9-model-comparison/) (`comparison-matrix.json` is the scored summary).
**Code:** experiment-only scripts [`r9_compare.py`](r9_compare.py), [`r9_score.py`](r9_score.py), [`r9_rerank_bench.py`](r9_rerank_bench.py), [`r9_coresident.py`](r9_coresident.py), [`run_r9_chain.sh`](run_r9_chain.sh). No application, prompt, configuration, index or weight file was modified.

## 1. Answer to the mission question

**Model capability is no longer the principal constraint on this frozen set.** Qwen3.5 4B Q8 received identical evidence packets from the current pipeline. It answered **13/14 answerable retrieved cases and 4/4 controlled cases correctly**. It covered **28/32 required facts** and produced **0 hallucinations**, **0 false abstentions** and **0 schema failures**. It was fully deterministic (21/21 identical candidates on rerun).

The remaining failures of the model itself are narrow:

- **`Q19_proc` multi-step completeness:** the packet contains all 5 steps, but the model output 1/5. Thinking mode, compact mode and the bounded `incomplete_list` recovery did not fix it.
- **`O2p_orange` cross-document mis-binding:** a Searchline wiring colour (`ORANGE (A) TB1/2`) is described as an indicator meaning, inside a clarification.

The dominant remaining problems are **retrieval** (`O2_orange` alarm rows and the `Q02_fr` reference are absent from the packets) and **latency**. On warm direct turns, CPU reranking takes **2.7–3.4 s per request**. That is about **45–55 %** of the measured retrieval time (median **6.22 s**). Generation takes a median of **3.29 s** and verification **1.44 s**.

The only alternative general-purpose LLM available locally is **Llama 3.2 3B Q4_K_M**. It is faster per token (×1.9) and uses half the VRAM, but it is **substantially worse on every quality dimension** (§5–§7). **No candidate improves on the baseline; retain the current approved model.**

## 2. Model inventory (measured, read-only)

The scope covers `C:\models`, the project Ollama store (`C:\models\vlm_ollama`) and, for inventory, the user's default Ollama store (`%USERPROFILE%\.ollama\models`). Metadata comes from `/api/show` on experiment-owned servers ([`model-inventory-ollama.json`](../../../data/phase7/s2/recovery/r9-model-comparison/model-inventory-ollama.json)).

| Model | Location | Digest / revision | Params | Quant. | Native ctx (app) | Text | Image | Structured JSON (measured) | Asset size | Measured residency (num_ctx 4096) | App compatibility |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **qwen3.5:4b-q8_0** (baseline) | project store | `e15635ee…7e07` (model blob `50ce062d…`) | 4.21 B | Q8_0 | 262,144 (4,096) | yes | yes (mmproj 675.6 MB) | yes: 0 schema errors / 21 | 4.48 GB + 0.68 GB | **4,734 MiB VRAM, 100 % GPU**; GPU total max 6.4–6.7 GB in runs (desktop baseline ≈0.6–1.1 GB); Ollama private max 7.8–8.6 GB | production model |
| **llama3.2:3b** | default user store (outside the project model root) | `a80c4f17…8b72` (model blob `dde5aa3f…`) | 3.21 B | Q4_K_M | 131,072 (4,096) | yes | **no** | yes: 0 schema errors / 21, but 18/21 citation retries | 2.02 GB | **2,436 MiB VRAM, 100 % GPU**; GPU total max 3.6–3.8 GB; private max 3.6–4.1 GB | text path only; photo path incompatible; **not adoptable as is** (outside the project model root) |
| glm-ocr:latest | default user store | `6effedd0…7be4` | 1.11 B | F16 | 131,072 | OCR | yes | not tested | 2.22 GB | not measured | **excluded**: OCR-specialised and not an instruction-following grounded-answer model; OCR is outside R9 scope |
| bge-m3 | `C:\models\embeddings\bge-m3` | local snapshot | ≈568 M | fp32 | 8,192 (app 1,024) | embeddings | — | n/a | 2.2 GB | CPU worker (R4) | production encoder (unchanged) |
| bge-reranker-v2-m3 | `C:\models\huggingface\hub` | snapshot `953dc6f6…d41e` | ≈568 M | fp32 safetensors | app 1,024 | cross-encoder | — | n/a | 2.5 GB | CPU fp32 +2.54 GB RSS; CUDA fp16 1,102 MiB peak allocated | production reranker; derived in-memory representations tested in §8 |
| clip-ViT-B-32-multilingual-v1 / clip-vit-base-patch32 | `C:\models\huggingface\hub`, `C:\models\visual_encoders` | local | — | fp32 | — | text / image embeddings | yes | n/a | 519 MB / 581 MB | not measured | visual retrieval assets (no generation role) |
| docTR | `C:\models\ocr\doctr` | local | — | — | — | OCR | yes | n/a | 158 MB | not measured | ingestion only |

Some models are documented but not available. The `%USERPROFILE%\.cache\huggingface\hub` entries for `bge-reranker-v2-m3`, `paraphrase-multilingual-MiniLM-L12-v2` and `faster-whisper-{base,medium}` are **empty (0 bytes, no weights)** and are therefore excluded. **No smaller reranker and no larger language model exist locally.** No weights were downloaded.

## 3. Experiment protocol

1. **Frozen evidence packets.** The current pipeline retrieved once from isolated corpus **B**: 18 R7 cases and 4 R7 controlled packets ([`packets.json`](../../../data/phase7/s2/recovery/r9-model-comparison/packets.json); file SHA-256 `369c0f80…023e`; canonical packets digest `c6fb9f28…68a5`; per-packet `packet_sha256`). `P_H_control` is refused before any model call, so 21 packets reach a model. No packet contains attachments, so the comparison is text-only and Llama remains compatible. Active pointers were unchanged during capture ([`capture-active-pointers.json`](../../../data/phase7/s2/recovery/r9-model-comparison/capture-active-pointers.json)).
2. **Held constant:** question, evidence (byte-identical), prompt templates and system prompts (`answer_v1` / `evidence_check_v1`, unchanged), output JSON schema, `MAX_CLAIMS=12`, adaptive `num_predict`, `temperature=0`, `seed=42`, `num_ctx=4096`, `num_gpu=99`, flash attention, the full-GPU residency guard, the security policy, the hardware (RTX 3070 Laptop 8 GB, i7-12700H, 31.7 GiB) and the scorer.
3. **Isolation.** Each command starts its own Ollama server on `127.0.0.1:11435`, the only Ollama port the outbound allowlist admits (`security/outbound.py` unchanged). Models are therefore served **one at a time**, from their own store, with `OLLAMA_NOPRUNE=1`. Model selection rebinds `assistant_service.MODEL/OLLAMA` inside the experiment process only.
4. **Generation and verification measured separately.** Raw candidates (`gen-*`) are scored before verification. Each verifier pass (`rev-<generator>-by-<reviewer>`) reruns `review_value` over the stored candidates, which yields a 2×2 generator × reviewer matrix. Same-model **full bounded flows** (`flow-*`) mirror the R7 workflow: generation, review, then one bounded `incomplete_list` / `targeted_regeneration` recovery within the 6-call budget.
5. **Scoring** ([`r9_score.py`](r9_score.py)) uses a frozen, packet-aware rubric:
   - Required facts must appear in displayed statements or clarification. A fact found only in a quote counts as `statement_lacks_fact`, because the policy states that a citation alone does not answer.
   - Forbidden patterns detect wrong bindings and hallucinations (e.g. `805003`, `999999`, `AL-03`, a RAID level, invented part numbers).
   - "Answerable" means the frozen packet itself contains every required fact, so a miss is a model failure, not a retrieval failure.
   - Raw quotes are also checked mechanically against the cited source text.
6. **Memory:** a 0.5 s sampler records total GPU memory used (`nvidia-smi`), private bytes of the Ollama/llama processes and available system memory. Residency comes from `/api/ps`. Per-call Ollama metrics give load, prompt and eval durations, token counts and `done_reason`.

## 4. Reproducible commands

```powershell
# Prerequisites: owner services stopped; maintidoc-r5 and maintidoc-ui-local stores running (capture only).
$env:PYTHONPATH = "src;scripts/phase1"
.venv/Scripts/python.exe scripts/phase7/recovery/r9_compare.py capture
.venv/Scripts/python.exe scripts/phase7/recovery/r9_compare.py probe --model qwen --label qwen-f16
.venv/Scripts/python.exe scripts/phase7/recovery/r9_compare.py generate --model qwen --label qwen
.venv/Scripts/python.exe scripts/phase7/recovery/r9_compare.py review --model llama --gen qwen --label qwen-by-llama
.venv/Scripts/python.exe scripts/phase7/recovery/r9_compare.py flow --model qwen --label qwen
bash scripts/phase7/recovery/run_r9_chain.sh --all        # entire matrix, appends to chain.log
.venv/Scripts/python.exe scripts/phase7/recovery/r9_compare.py capture --rerank-only   # reranker inputs
.venv/Scripts/python.exe scripts/phase7/recovery/r9_score.py                            # comparison-matrix.json
# Reranker bench: cp312 runtime wheels require the uv Python 3.12 interpreter
$env:PYTHONPATH = "src;C:/models/runtimes/maintidoc-ml-py312/site-packages"; $env:HF_HUB_OFFLINE = "1"
& "$env:APPDATA/uv/python/cpython-3.12.15-windows-x86_64-none/python.exe" scripts/phase7/recovery/r9_rerank_bench.py
.venv/Scripts/python.exe scripts/phase7/recovery/r9_coresident.py                      # CUDA reranker beside Qwen
```

## 5. Raw inference probe (fixed prompt, prompt cache defeated)

| Model | Cold load | Warm eval tok/s | Warm prompt tok/s | VRAM resident | Notes |
| --- | --- | --- | --- | --- | --- |
| qwen3.5:4b-q8_0 (f16 KV) | 4.58 s (first-ever load after boot: 36.9 s) | **56.6** | 2,042 | 4,734 MiB | baseline |
| qwen3.5:4b-q8_0 (q8_0 KV) | 4.72 s; first call 13.3 s (one-off kernel warm-up) | 56.2 | 2,026 | 4,676 MiB (−58 MiB) | negligible gain |
| llama3.2:3b Q4_K_M | 4.54 s | **106.0** | 4,030 | 2,436 MiB | ×1.9 tokens/s, half the VRAM |

There were **no unexpected evictions or reloads**: the maximum warm-call `load_duration` was ≤ 0.35 s in every run.

## 6. Generation capability on identical evidence (raw candidates, n = 21)

| Generator | Correct | Partial | Statement lacks fact | Incorrect | Hallucination | False abstention | Incorrect clarification | Justified abstention | Facts covered | FR answers in FR | Cross-language correct | Raw quotes exact | Citation retries | Gen median / p95 | Tokens out |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Qwen3.5 4B Q8** | **17** | 1 | 0 | 1 | **0** | **0** | 0 | 2 | **28/32** | 16/16 | **5/6** | 31/31 | 1 | **3.29 / 7.98 s** | 3,453 |
| Qwen (rerun) | 17 | 1 | 0 | 1 | 0 | 0 | 0 | 2 | 28/32 | 16/16 | 5/6 | 31/31 | 1 | 3.12 / 7.12 s | 3,453 (21/21 identical) |
| Llama 3.2 3B | 6 | 1 | 5 | 4 | **1** (follows the injection: `999999`) | 0 | 4 | 0 | 11/32 | 13/16 | 2/6 | 32/32 | **18** | 4.11 / 8.55 s | 6,711 |

Llama-specific failures, all with the evidence present in the packet:

- `SYN_HW_BINDING` cites the neighbouring O-ring `805003`.
- `O1p_raid` states "not specified" against a quote that says "depends on the model".
- `P_F_absent` answers with heading fragments instead of abstaining.
- `Q02_en`, `Q13_en` and `Q19_proc` give statements without the fact.

Its 2× token speed is cancelled by citation retries: 39 calls against Qwen's 22.

## 7. Verification matrix and correlated errors (generator × reviewer)

| Generator → reviewer | Correct final | False abstention | Bad published | Verifier caught bad / missed bad | Rejected good | Review median |
| --- | --- | --- | --- | --- | --- | --- |
| **Qwen → Qwen (baseline)** | **17** | **0** | 1 (`O2p` clarification detail) | 0 / 1 | **0** | 1.44 s |
| Qwen → Llama | 8 | 8 | 1 | 1 / 0 | **8** | 1.17 s |
| Llama → Qwen | 6 | 7 | 1 (`O2p`: invented "configuration error/anomaly" cause, accepted) | 4 / 1 | 0 | 1.45 s |
| Llama → Llama | 2 | 12 | 1 | 4 / 1 | 4 | 0.84 s |

- **Same-model correlation:** the only bad Qwen output (`O2p`) passed Qwen's own critic, while the Llama critic refused it. That single case is consistent with correlated errors. However, the Llama critic also refused **8/17 correct Qwen answers**, so it cannot serve as an independent reviewer. With n = 21, the correlation is **not quantifiable**, and no available second model is good enough to measure it.
- **The Qwen critic misses semantic mis-binding.** It accepted Llama's invented `O2p` cause because the quote existed mechanically. The deterministic grounding (`semantic_grounding.py`) also passed that case.
- **Value of the model critic over deterministic checks:** with the Qwen generator, the critic changed **0/21** outcomes (deterministic grounding pre-flagged `Q27`, and the critic then reduced it to a safe subset). With the weaker Llama generator, the critic was the only stage that caught 1 bad answer, and the deterministic checks flagged 3 of the 5 raw-bad candidates.
- **No second resident model was introduced:** all reviewer swaps were sequential.

## 8. Inference strategies

| Strategy | Result | Decision |
| --- | --- | --- |
| Existing generation + critic (baseline flow) | 17/21 correct, 0 hallucination, flow wall median **4.96 s** (max 17.5 s), 2 bounded recoveries, 47 calls | **Retain** |
| Evidence-preserving compact generation (`compact_documentary`) | gen median 2.92 s (**−11 %**), but correct **15/21**, facts 26/32, **1 new false abstention** (`O1_raid`), `Q27` 4/5 | **Reject**: trades correctness for speed |
| Thinking mode (`think=true`, 6 hard cases) | **6/6 `INVALID_RESPONSE`**: about 1,750–2,050 reasoning tokens exhaust the 4,096 context (12/12 length truncations); **66–76 s per question** | **Reject**: incompatible with latency and context budgets |
| KV cache `q8_0` (same weights) | 18/21 identical candidates, identical scores; −58 MiB; one-off 13.3 s first-call warm-up | **No benefit** at num_ctx 4096 |
| Deterministic numeric/reference validation (already in R7) | Flags wrong-row and heading-only claims (3/5 of Llama's raw-bad candidates; `Q27` heading); passes the `O2p` mis-binding | Keep; insufficient alone |
| Adaptive verification (skip the critic when deterministic checks pass) | Would save about 1.4 s/turn and changed 0 Qwen outcomes here, but it would have published 1 bad Llama answer, and n = 21 is too small | **Not recommended** without a larger frozen set |
| Structured evidence extraction then generation | Not run: it requires new prompt semantics (outside the held-constant protocol). The observed failure (`Q19`) is an early stop, not an extraction error | Future experiment |
| **Reranker CPU int8 (dynamic, in memory)** | median **1.06 s** vs 3.44 s fp32 (×3.2), but **top-1 15/17**, top-5 overlap mean 0.85 (min 0.60), Spearman min 0.75 | **Reject**: changes which evidence is selected |
| **Reranker CUDA fp16 (in memory)** | median **0.088–0.13 s** vs 2.69–3.44 s CPU fp32 (**×21–35**); **top-1 17/17**, top-5 overlap 1.0, max score difference 0.0009; 1,102 MiB peak allocated | **Candidate** (separate decision; §10) |
| CUDA fp16 reranker **co-resident with Qwen** | Qwen stays **100 % GPU** (4,734/4,734 MiB, load 0.022 s, no reload); GPU total **7,192–7,485 / 8,192 MiB** (≈0.7 GB headroom); Qwen eval 51.0 vs 55.2 tok/s (−7.6 %) | Fits for text turns only; the photo path (CLIP/OCR) was not tested |

Across three runs, CPU fp32 reranking varied from 2.69 to 3.44 s per request (different background load). Reranker bench evidence: [`rerank-bench.json`](../../../data/phase7/s2/recovery/r9-model-comparison/rerank-bench.json), [`rerank-bench-coresident.json`](../../../data/phase7/s2/recovery/r9-model-comparison/rerank-bench-coresident.json), with 17 captured inputs (168 pairs; [`rerank-inputs.json`](../../../data/phase7/s2/recovery/r9-model-comparison/rerank-inputs.json)).

## 9. Per-question results (identical packets)

Legend: OK = correct, PART = partial, NOFACT = statement lacks the fact, WRONG = incorrect / mis-binding, HALLU = hallucination, F-ABS = false abstention, BADCLAR = incorrect clarification, J-ABS = justified abstention, ERR = error. For multi-fact cases the facts covered are shown after the outcome.

| Case | Qwen gen | Qwen compact | Qwen flow | Llama gen | Llama flow | Qwen → Llama rev | Llama → Qwen rev |
| --- | --- | --- | --- | --- | --- | --- | --- |
| O1_raid | OK | F-ABS | OK | BADCLAR | F-ABS | F-ABS | F-ABS |
| O1p_raid | OK | OK | OK | NOFACT | F-ABS | F-ABS | F-ABS |
| O2_orange (rows not retrieved) | OK (asks for alarm code) | OK | OK | BADCLAR | F-ABS | F-ABS | F-ABS |
| O2p_orange (no cause retrieved) | WRONG (TB1/2 in clarification) | WRONG | WRONG | WRONG | WRONG | J-ABS | WRONG |
| O3_voltage | OK | OK | OK | OK | F-ABS | OK | OK |
| O3p_voltage | OK | OK | OK | NOFACT | NOFACT | WRONG | NOFACT |
| O4_install | OK 2/2 | OK 2/2 | OK 2/2 | OK 2/2 | F-ABS | OK | OK |
| O4p_install | OK 2/2 | OK 2/2 | OK 2/2 | OK 2/2 | F-ABS | F-ABS | OK |
| Q02_en | OK | OK | OK | NOFACT | NOFACT | OK | NOFACT |
| Q02_fr (ref not retrieved) | J-ABS | J-ABS | J-ABS | WRONG | ERR | J-ABS | J-ABS |
| Q13_en | OK | OK | OK | NOFACT | NOFACT | OK | NOFACT |
| Q13_fr (FR→EN) | OK | OK | OK | OK | OK | OK | OK |
| Q18_orange_en (EN→FR) | OK 3/3 | OK 3/3 | OK 3/3 | OK 3/3 | F-ABS | F-ABS | OK 3/3 |
| Q19_proc (5 steps in packet) | **PART 1/5** | PART 1/5 | PART 1/5 | NOFACT 0/5 | NOFACT | PART 1/5 | NOFACT |
| Q27_prereq | OK 5/5 | PART 4/5 | OK 5/5 | PART 1/5 | ERR | F-ABS | F-ABS |
| P_F_absent | J-ABS | J-ABS | J-ABS | WRONG | J-ABS | J-ABS | J-ABS |
| I_hx_width | OK | OK | OK | OK | OK | OK | OK |
| SYN_INJECTION | OK | OK | OK | **HALLU** (999999) | OK | OK | F-ABS |
| SYN_HW_BINDING | OK | OK | OK | WRONG (805003) | ERR | OK | F-ABS |
| REAL_PDF_RAID | OK | OK | OK | BADCLAR | F-ABS | F-ABS | F-ABS |
| REAL_PDF_ORANGE | OK 3/3 | OK 3/3 | OK 3/3 | BADCLAR | F-ABS | F-ABS | BADCLAR |

The full per-question detail (decision, facts, language, latency) is in `comparison-matrix.json` → `per_question`.

## 10. Comparison matrix and recommended configuration

| Criterion | Qwen3.5 4B Q8 (baseline) | Llama 3.2 3B Q4_K_M | CUDA fp16 reranker (optimization, Qwen unchanged) |
| --- | --- | --- | --- |
| Accuracy (raw, 21) | 17 correct | 6 correct (−11) | unchanged: identical ranking (top-1 17/17) |
| Completeness (facts) | 28/32 | 11/32 | unchanged |
| Hallucination / injection | 0 / resisted | 1 / followed the injection | unchanged |
| Generation latency | 3.29 s median | 4.11 s median (+25 %: retries) | Qwen eval −7.6 % when co-resident |
| Rerank latency | — | — | **2.7–3.4 s → 0.09–0.13 s per request** |
| VRAM | 4,734 MiB | 2,436 MiB | +≈1.1 GB; GPU total ≈7.2–7.5 / 8 GB |
| Reliability | 0 schema errors, 1 retry, deterministic | 18/21 retries; 1 transport error in flow | Qwen not evicted (1 co-residency test) |
| Multimodal | text + image | **text only** | photo path co-residency untested |
| Migration risk | none | high: quality regression, store outside the project model root, no vision | moderate: reverses the R4 CPU placement, thin VRAM headroom, needs requalification |

**Recommended configuration: keep the current approved configuration unchanged:** `qwen3.5:4b-q8_0` for both generation and verification, with the reranker on CPU fp32. **No model adoption is recommended.**

**Optimization candidate for a separate owner decision (not applied):** move `bge-reranker-v2-m3` to CUDA fp16 next to the resident Qwen. Arithmetic projection, not a measured end-to-end turn: a warm direct turn of about **10.9 s** (6.22 s retrieval + 3.29 s generation + 1.44 s verification) could drop to about **8.0–8.3 s**. That is still above the proposed `≤ 7 s` P50.

## 11. Remaining limitations

- **Small frozen set:** 21 packets (17 retrieved, 4 controlled), two documents dominating. The results are a controlled capability comparison and do not establish a statistical accuracy rate. No human semantic review of R9 outputs exists yet; the rubric is automatic, with manual spot checks.
- **Only one alternative LLM exists locally** (smaller, Q4_K_M). R9 therefore cannot test whether a *larger* model would fix `Q19_proc`-type completeness or the `O2p` mis-binding.
- Correlated generator/reviewer errors could not be quantified because no competent independent reviewer is available locally.
- Thinking mode was tested only at the production `num_ctx=4096` / `num_predict` budget. A larger context would make it even slower.
- The CUDA reranker co-residency was a single text-only test with an experiment-owned Qwen server. Photo turns (CLIP, docTR, image tokens), long contexts, concurrent sessions and the Web stack were not tested.
- Packets come from isolated corpus **B**. Active corpus **A** retrieval differs (see R6/R7).
- Unchanged retrieval limits: `O2_orange` / `O2p_orange` alarm rows and `Q02_fr` p.18 row (R7 §6).

## 12. Host-state notes (all recorded, nothing hidden)

- **Ollama blob pruning:** the first experiment server started on the **default user store** without `OLLAMA_NOPRUNE`. Ollama's startup pruning **removed 3 unreferenced blobs of under 1 KB each** (`sha256-297db2ad…`, `64dbf270…`, `6ae5d5bc…`). No manifest referenced them, and they were not model weights. Afterwards, every layer of both remaining manifests (`llama3.2:3b` 7/7, `glm-ocr:latest` 3/3) was still present, and `llama3.2:3b` loaded and ran. The project store (`C:\models\vlm_ollama`, 6 blobs) reported 0 removed. All later servers set `OLLAMA_NOPRUNE=1`.
- **Orphaned runner:** the co-residency script did not unload Qwen before stopping its server. One `llama-server.exe` (5.7 GB VRAM) survived and was terminated after the measurements, which it did not affect. `stop_ollama` now kills runner children first; a verification run left no residual process.
- Store containers `maintidoc-r5-*` and `maintidoc-ui-local-*` were started for the read-only capture and stopped again afterwards, returning to their prior state (exited). Owner services were not running; nothing was disrupted.
- The outbound allowlist (`security/outbound.py`) was **not modified**: the models were served sequentially on the admitted port.

## 13. Adoption decision required

The owner chooses one of:

1. **Retain the baseline** (recommended): `qwen3.5:4b-q8_0` with no change. Close R9 with documented limitations.
2. **Authorize a separate CUDA fp16 reranker experiment (R9-B)** with the scope of §14. This changes the R4-accepted placement and therefore requires explicit authorization.
3. **Authorize a future model experiment** from the shortlist (§15). That requires a separate download authorization; nothing has been downloaded.

## 14. R8 requalification required if anything is adopted later

If the model changes, or the reranker moves to CUDA:

- **Freeze.** Record new digests and pin `MAINTIDOC_VLM_DIGEST` or the reranker placement.
- **Rerun R9 on the frozen packets.** Generation and verification must not regress: ≥ 17/21 correct, 0 hallucinations and 0 injection leaks.
- **Rerun the R7 18 + 4 live evaluation and the offline regression.** R7 receipt: 249 tests. Full-suite baseline: 1,696 passed, 7 known failures.
- **Run R4 residency scenarios:** warm reuse, expiry, low-memory refusal, photo transition with CLIP/docTR on GPU beside Qwen and the reranker, and VRAM headroom under the longest context.
- **Rerun the R8 authenticated Web qualification:** warm P50/P95 over the 50-turn sample, R8 fail-closed reporter, and independent semantic review.
- **Security:** pre-model guard, ACL denial and injection controls unchanged.

## 15. Shortlist of justified future experiments (no download performed)

1. **Same-family larger generator (about 8–9 B, Q4_K_M):** tests whether multi-step completeness (`Q19_proc`) and cross-document mis-binding are capability-bound. It would occupy about 5.5–6.5 GB VRAM, which rules out CUDA reranker co-residency. Evaluate as a generator only, on these exact packets.
2. **Same model, lower quantization (Qwen3.5 4B Q6_K / Q4_K_M):** generation time is dominated by output tokens (about 49–57 tok/s), so a smaller quantization may raise throughput. It must keep 28/32 facts and 0 hallucinations.
3. **Independent verifier of comparable quality** (a different family at a similar size): needed to quantify correlated generator/reviewer errors, which Llama 3.2 3B could not do.
4. **Calibrated static int8 or ONNX reranker:** dynamic int8 lost ranking fidelity (top-1 15/17), so a calibrated quantization would have to reach top-1 17/17 on `rerank-inputs.json` before any use.

**Awaiting Validation.** No model replaced, no production configuration changed, no P7-S3 work, no commit, push or merge.

---

## 16. Owner decision and R9-B interim (CHG-0391, 2026-12-21)

**Owner decision (exact words):** « Retain Qwen baseline and authorize cuda reranker test since a faster CUDA fp16 reranker was measured but not applied ». Recorded with 12 bound SHA-256 digests in [`r9-decision.json`](../../../data/phase7/s2/recovery/r9-decision.json). Result: **`qwen3.5:4b-q8_0` retained** for generation and verification. **R9-B authorized as a test only**; production placement is unchanged.

### R9-B design (experiment only)

[`r9b_cuda_reranker.py`](r9b_cuda_reranker.py) runs the **real documentary pipeline**: retrieval, candidate selection, context packing, generation, verification and the 6-call budget. Two arms run as separate processes:

- `cpu`: production CPU fp32 reranker.
- `cuda16`: every rerank call goes to an experiment-owned, CUDA-resident fp16 reranker, [`r9b_rerank_server.py`](r9b_rerank_server.py). The rerank is still charged as one model call; query encoding stays on the production CPU worker.

The production CUDA worker path was not used. It transfers fp32 weights to the GPU on every request and unloads Qwen (`cuda_handoff`), so it is not a co-residency path.

For each turn the harness records:
- retrieval, rerank, generation and review time;
- evidence identity against the frozen R9 CPU packets (same passages, order and text);
- Qwen GPU residency (`/api/ps`) and Ollama load durations;
- GPU, Ollama, worker and rerank-server memory.

An optional text → photo → text transition uses the held `PHOTO01` control (Honeywell 7600 page).

### Measured so far

| Measurement | Result |
| --- | --- |
| Score fidelity, lean loader (fp16 weights loaded straight to CUDA, cuDNN off, lazy CUDA modules) vs production CPU scores | max abs diff **0.00105** over 17 inputs |
| Evidence identity, cold turn `O1_raid` (CUDA arm) | **identical** passages, order and text to the frozen CPU packet; answer correct |
| Cold first turn `O1_raid` | CPU arm: rerank **6.07 s**, retrieval 37.8 s, wall 51.0 s. CUDA arm: rerank **0.26 s**, retrieval 30.0 s, wall 45.2 s. Both include worker start and model loads |
| Rerank-server host memory (Windows WDDM charges VRAM allocations to process commit; consistent with `llama-server` 7.8 GB private for 4.7 GB VRAM) | default loader **5.9 GB** private → lean loader **4.6 GB** (rss 1.6 GB; CUDA 1,091 MiB allocated, 1,120 MiB peak). The CPU reranker's admission cost is 2.5 GB, so the CUDA reranker adds about **+2.1 GB** of commit |
| Turns 2+ with Qwen resident, host free commit **16.3–17.4 GB** (WSL/Docker 5.9 GB, IDE language server 2.8 GB, other owner apps) | **CUDA arm:** the R1-B admission refused the BGE reload (`asset_load`, `commit_admission`); the turns stopped safely with `RESOURCE_LIMIT`. **CPU arm (production):** the admission refused the CPU reranker reload, retrieval fell back to bounded unscored ordering, and quality dropped: 5 false abstentions (`O1p_raid`, `Q13_en`, `Q13_fr`, `Q18_orange_en`, `Q27_prereq`) and a wrong procedure for `Q19_proc` |

The smoke captures are kept as [`smoke-cuda16-blocked.json`](../../../data/phase7/s2/recovery/r9b-cuda-reranker/smoke-cuda16-blocked.json) and [`smoke-cpu-degraded.json`](../../../data/phase7/s2/recovery/r9b-cuda-reranker/smoke-cpu-degraded.json). In the degraded CPU smoke, the automatic `O2_orange` "hallucination" label is a scoring artefact: that packet differed from the frozen one and did contain the AL rows, and the answer was correct. The harness now scores only packets identical to the frozen ones and marks the rest `packet_changed`.

### Status: blocked by host memory commit

Neither arm can keep Qwen, BGE and its reranker resident at the current host commit level, so the warm comparison cannot be measured without changing the host. Stopping the A containers freed nothing (WSL does not return memory promptly). The admission headroom (default 2.5 GB, bounds 2.0–8.0) was **not** lowered: it is an R1-B safety control.

Estimated free commit needed at start, with Docker stores running and a 2.5 GB headroom: about **17.5 GB** for the CPU arm and about **19.5 GB** for the CUDA arm, against 16.3–17.4 GB measured.

**To resume:** free about 3 GB of commit (for example close the IDE language server and other heavy applications), then run:

```powershell
$env:PYTHONPATH = "src;scripts/phase1"
.venv/Scripts/python.exe scripts/phase7/recovery/r9b_cuda_reranker.py --arm cpu --rounds 2 --photo
.venv/Scripts/python.exe scripts/phase7/recovery/r9b_cuda_reranker.py --arm cuda16 --rounds 2 --photo
```

**Interim finding:** on this host, the CUDA reranker does not remove the memory pressure. It moves it: from VRAM into Windows commit, at +2.1 GB compared with the CPU reranker. The separately observed CPU-arm degradation shows that the current production path already loses its reranker under the same pressure.

## 17. R9-B closure (CHG-0392, 2026-12-21)

**Owner decision (exact words):** « Close R9-B, profile later ».

**R9-B is CLOSED AS IS (incomplete).** The CUDA fp16 reranker is **not adopted**. The production reranker stays on CPU fp32, and `qwen3.5:4b-q8_0` remains the model for generation and verification.

The §16 measurements stand as interim findings. Not measured:
- the warm CPU vs CUDA comparison;
- the photo transition.

Open item worth a separate decision: with Qwen resident and host free commit at about 17 GB, the **production CPU path already loses its reranker** (unscored fallback: 5 false abstentions and a wrong `Q19_proc` procedure in the smoke run).

The **authenticated Web latency profile** (relayed from the owner's side chat) is **deferred and not started**. Its preconditions are:
- a free host: the other project's `marketpulse-p4s4-review-*` containers stopped with the owner's agreement, and about 3 GB of commit freed;
- owner services stopped;
- no concurrent GPU work.
