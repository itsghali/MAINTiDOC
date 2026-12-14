# P6-S4 — Generic low-latency multimodal RAG recovery

## Scope and preserved checkpoints

Owner requirement 2026-12-14: low-latency RAG must work with newly imported documents (text, tables, images) and support the future Phase 7 live-video interaction EXT-INT-010. No document-specific answer or fixture-specific production routing. Phase 7 implementation still requires separate scope approval under AGENTS.md.

- Quality-screened checkpoint c24509584d56ada439a23863d1be0a837735db42: 87 focused tests and 6/6 warm answer checks; median 10.330 s, strict latency 2/6 PASS. Not a delivered baseline.
- Experimental checkpoint fad11ac6902d875b87740775b1a0698e0d980aa1: includes constrained quotes and unvalidated text-first preview work. Backed up as backup/p6-s4-reactive-20261214; quality-screened checkpoint backed up as backup/p6-s4-quality-screened-20261214.
- Continue on feat/p6-s4-generic-low-latency; keep the old branch and main intact. No merge or sprint closure before technical evidence and explicit owner acceptance.

## Observed interactive defects

1. Owner reports excessive latency for "Cause exacte de la panne quand voyant orange allumé ?" Legacy documentary_settings triggers visual placement on the noun voyant; corpus.prepare then hands off CUDA, unloading Qwen and disabling the CPU candidate retrieval route. This is a code-confirmed potential mechanism, not a measured trace of that particular request.
2. Owner reports ENCODING_FAILED at question encoding for "niveau RAID est utilisé par le SAN-LAB 2000". No exact worker diagnostic provided. The failing asset, process, operation and exception are unknown. Do not infer that the document, CUDA, RAM or embedding model is the cause.
3. Previous narrow benchmark bypassed documentary_settings and used only two named equipment questions in repeated warm screening. It did not establish generalization, app route parity or video readiness.

## Recovery sequence

| Gate | Work | Evidence required |
|---|---|---|
| G0 | Preserve checkpoints; inspect local changes and stash; no broad git add | Exact refs, tracked working tree, untracked data untouched |
| G1 | Resolve encoding failure using the sanitized worker operation, exception and placement | Same user query completes or correctly clarifies/abstains; no worker failure; repeated questions and text/photo alternation |
| G2 | Modality correctness | Text/table/OCR questions do not incur CUDA solely due to component names; explicit visual queries and actual camera input retain visual processing. Test text-first misses; evidence-driven visual escalation is pending |
| G3 | Generic retrieval and ranking | No dependency on a known product name, fixture identifier, page or expected answer; independent channel agreement and evidence coverage; preserve deep fallback when necessary; no arbitrary truncation |
| G4 | New documents | Import unseen native/scanned PDFs, table-rich and image-rich manuals, including at least two additional equipment families; verify extraction, table row/column relationships, provenance and citations |
| G5 | Resource scheduling | Evaluate actual CPU/GPU residency, separate text/visual paths, avoid unnecessary reloads; compare safe CPU visual or GPU coexistence only if supported by measured memory/quality |
| G6 | Representative holdout and security | Freeze 40 source-checked questions disjoint from tuning, covering factual, tables, diagnostics, visual-only, ambiguous and unsupported questions. Include unseen manuals, multiple documents, paraphrases, photos, conflicts and revoked/corrupted sources. Verify answer completeness and citations, no unsupported action; report failures without excluding them |
| G7 | Latency and UX | Measure warm p50/p95/max by modality, cold initialization separately, and actual submit-to-verified-render timing; retain existing strict <10 s warm objective, no silent relaxation. Report slow deep/visual cases. Immediate UI acknowledgement and safe verified streaming still need verification |
| G8 | Review and integration | Full regression, CI, reviewed diff and explicit human approval prior to merge and Phase 6 delivery |

## First candidate and diagnostics

The existing unvalidated text-first intent heuristic and experimental preview are inherited from the checkpoint. They are not a complete semantic router; explicit visual requests can still trigger expensive CUDA handoff, and title-based fast ranking is not a general solution. New preview failure diagnostics expose only the existing sanitized worker detail, requested modality, placement and elapsed time. No question content, raw exception text, paths or document bytes are included in this new diagnostic. No runtime fix is claimed for ENCODING_FAILED.

Start from the clean new branch using scripts/phase6/Start-P6S4Reactive.ps1 -GenericPreview. Run the focused suite before launch, then reproduce the two owner-reported interactive queries. Inspect the diagnostic expander on failure and the actual execution/route/timing on success. Do not upload or reindex documents unless the evidence shows they are missing or inconsistent. Do not publish raw execution artifacts or personal document contents to GitHub.

## Phase 7 preparation (proposal only)

Use one shared verified RAG service for chat, voice and camera turns. Separate media ingestion/ASR/TTS from document retrieval and model execution; associate selected camera frames with the current utterance; avoid running full RAG per video frame. Measure time from end of speech to first verified spoken content, full answer and interruption. Provisional design goals: acknowledgement < 0.5 s, first verified spoken content as quickly as quality permits, complete verified warm RAG < 10 s. Audio/video processing, model coexistence, speech latency, interruption and actual WebRTC delivery are not implemented or qualified here. No promise of a universal latency bound on current hardware.
