# P7-S2 R5 — Structural extraction and isolated indexing

**Accepted with documented limitations on 2026-12-21 (CHG-0383).** Keep A active and retain B for isolated evaluation. The readiness recommendation below records the result presented for owner review. [Acceptance record](../../../data/phase7/s2/recovery/r5-acceptance.json).

Scope authorized by the owner’s R5 prompt. The original specification under docs was verified at SHA-256 961370e018fa7b9a1e8193e843522128e564de602e3fbec3c006d0fc6071c496. Source-backed evidence with document, version, page, element and access group comes from §4.1–4.2 (FROM PDF / MANDATORY). Comparative quality, citation support and resource measurement come from §10 (FROM PDF / TARGET and INDICATIVE). The R5 profiles, geometry thresholds, fixtures and activation design are PROPOSED / OPTIONAL CANDIDATE.

## Pipeline and observed failures

| Stage | Source and evidence |
|---|---|
| PDF and identity | Phase 1 manual_import.py validates authorized PDFs, content-addresses imports and verifies the registered bytes on read. manual_processing.py publishes the processing state used by the app. The ingestion service verifies source, limits, identity and groups, then derives the extraction generation from source bytes, document, version, config and implementation. |
| Native, page rendering and OCR | ingestion/page_cpu.py uses native alphanumeric count for routing and renders each page for evidence. A native page can contain raster text. Candidate uses the existing region screen on native pages and docTR on full scans. worker.py preserves physical page and artifact hashes. |
| Layout and reading order | Legacy uses PyMuPDF object order and fixed character intervals. Two same-baseline column lines can be returned as one block. The MX fixture reproduced a prerequisite fused with the other model and a step fused with a neighboring connector. R5 separates distant same-baseline lines, uses a supported gutter, preserves spanning blocks and records order. Repeated exact margin banners remain evidence and stop driving headings. |
| Tables and catalogues | Legacy ruled extraction saves an aggregate table and overlapping native paragraphs. The active manifests had both layout flags disabled. In the first B build, a wide borderless table still coupled two independent part-number records. R5 splits corroborated repeated label patterns and aligned fragments into separate panels before accepting cell geometry. Row quotes preserve source values with explicit separators, cell boxes, parent/header IDs, and section and table bindings. Weak detections keep native text and a non-indexed table hypothesis. |
| Procedures and source coverage | Legacy lacks durable links for prerequisites and step continuation. R5 splits sequenced inline or standalone step markers, preserves whitespace boundaries, records hierarchy and neighbors, and links aligned consecutive page-edge steps. Expansion uses existing ACLs and re-reads points before app evidence packing. Some historical facts were already indexed. The Series introduction illustrates a downstream selection failure. |
| OCR and figures | docTR runs offline. OCR text remains unverified evidence. The candidate pairs numbered captions to a unique nearby embedded image when geometry supports it. Raster table cell semantics, regional OCR on rotated native pages and ambiguous diagram ownership remain unqualified. Original visual evidence remains available by artifact and page. |
| Index | ContextIndexService uses title, registered equipment type, hierarchy, confirmed headers and original passage for embedding. Qdrant payload text remains separate. The candidate BGE worker rejects overlong embeddings to avoid silent truncation. Index and query use the pinned BGE-M3 artifact set at 1024 tokens, normalized 1024d vectors, and cosine. CLIP remains a separate 512d visual collection. |
| Persistence and activation | PostgreSQL stores extraction metadata and generation/ACL bindings. MinIO holds originals and rendered artifacts. The index verifies object hashes, vector and point hashes, payloads and current ACL before committing a pointer. B pointers and data exist only in the dedicated R5 stores. |

The first build is retained separately. Honeywell extraction succeeded and wrote all 2,008 text and 184 visual points, but activation failed. Stored metadata showed 31 cell-boundary mismatches plus 19 vector-proposal mismatches across JSON round trips. B now quantizes nested geometry to 1/1024 PDF point before persistence. The Series extraction also completed. Its weak aggregate table on page 35 had 9,703 characters and the token guard refused the build. B now retains weak aggregates in extraction only. The first-run files and failed generations remain available.

The recovery stopped briefly when Windows lost D:. After the owner reconnected it, the real CUDA comparison restarted. Both the failed first attempt and the rerun use named R5 Docker volumes. Docker Desktop was restarted and the same existing UI-local containers were started for read-only comparison.

## Source-level examples

- Page 18 of the facepiece parts catalogue initially produced a wide record with both “Lens” and “Cartridge connector”. B extraction now yields “16 | 770016 | Cartridge connector” as one independent row. “11 | 770018 | Exhalation valve” also stays distinct from “13 | 54008 | Exhalation housing cover”. The original PDF remains the citation authority.
- On the synthetic MX manual, a PyMuPDF block combined the left-column isolation prerequisite with the unrelated MX-42 paragraph. B preserves both, records the left-column sequence, and links inspection step 2 on page 1 to step 3 on page 2.
- PROC-SAN-01 exposes a remaining hard case. The PDF text layer splits “Consulter les” / “evenements…” and “Preparer un” / “brouillon…”. These are present in neighboring source blocks. They fail exact single-passage coverage when separated. A shorter answer cannot be assumed to cover the procedure.
- The Series 3000 introductory paragraph already includes the exact two-wire, 4–20 mA loop and sink evidence in A. A missed answer can occur after extraction. The benchmark scores exact support and context in addition to page retrieval.
- Residual regression on connector two-pack, page 20. A retains RP805002 and the English part description together. B keeps both but separates them into p20-paragraph-678 and p20-paragraph-679. The aligned row binder does not reconstruct the relationship in the final build. This removes one exact supporting passage.

## Verification results

Seven matched documents and 11 questions. The cohort comprises five historical questions, two MX development questions and four HX/scan questions on a separate synthetic equipment family. The synthetic scan repeats the exact OCR sample within the mixed manual. Treat that pair as one sample design for OCR accuracy. The HX group exercises reading and retrieval separately from MX, but the fixtures are also used in regression tests and were visible during implementation.

The dense benchmark runs exact Qdrant cosine search, merges comparable scores across admitted documents, and applies a shared character budget to the context. A uses its top three seeds. B may also expand authorized related evidence. It measures the extraction/retrieval change directly, without the application reranker. “Recall” is the number of questions with at least one required exact passage in the prefix. The fact counts require each marked set of terms to co-occur in one source passage on its judged page.

| Measure | A | B |
|---|---:|---:|
| Extracted exact supporting facts | 18/20 | 17/20 |
| Questions with relevant page at 10 | 9/11 | 11/11 |
| Exact passage Recall@1 / @3 / @5 / @10 | 5 / 7 / 7 / 8 of 11 | 6 / 8 / 9 / 9 of 11 |
| Exact passage facts at 1 / 3 / 5 / 10 | 5 / 7 / 7 / 8 of 20 | 6 / 8 / 10 / 10 of 20 |
| Exact fact coverage in context | 7/20 | 10/20 |
| Questions with all facts in context | 6/11 | 7/11 |
| Separate synthetic group at rank 1 | 2/4 | 4/4 |
| Separate synthetic group with complete context | 4/4 | 4/4 |
| Synthetic cells grouped as expected | 2/7 | 7/7 |
| Synthetic rows independently indexable | 0/7 | 7/7 |
| Dense vector storage, logical float32 text + visual | 20.39 MB | 37.18 MB |
| Text payload size, measured JSON | 5.73 MB | 13.10 MB |
| Peak allocated CUDA memory, indexing | 3.26 GB | 3.03 GB |

On the MX procedure, linked steps and prerequisite survive extraction. Dense recall reaches 2/4 facts by rank 10, against 1/4 on A. The top-seed budget supplies just 1/4 facts to each context, even though B's read-only lexical diagnostic supplied all four. SAN context improves from 0/7 to 2/7 and remains incomplete. The Series introduction progresses from present in A's index but absent from packed context to present in B's context.

The OCR sample preserved all 80 normalized characters on both arms, with three lines in source order and exact HX-917, 2,5 mm and 7 bar anchors. Raster table recognition remains unmeasured. B made 28 OCR calls across four real manuals, reusing its model for 25 calls. Real B extraction ranged 12.67–99.19 s. Measured B ingestion including stores ranged 28.5–115.3 s and index build 30.9–265.6 s on the four manuals. Real A durations are historical and excluded from a matched speedup claim. Synthetic wall times include cold runtime startup. CUDA OCR peak was 0.59 GB. SSD footprint per arm and matched host peak RAM were not measured.

All seven B and seven A readbacks passed. Every comparison binding passed the denied-group check. The source/vector/ACL binding receipts and encoder configuration are in [indexes.json](../../../data/phase7/s2/recovery/r5-verification/indexes.json), [embedding.json](../../../data/phase7/s2/recovery/r5-verification/embedding.json) and [stored-audit.json](../../../data/phase7/s2/recovery/r5-verification/stored-audit.json). Before/after and independent readback of the active catalogue and PostgreSQL pointers are byte-identical. Regression passed 175 focused tests, including six R5 cases. An earlier expanded command included the separate live hostile-OCR harness without its S4 fixture environment, recorded that error, and was rerun as the 175-test software suite.

### Generated answers and recommendation

22/22 local Qwen calls completed on the exact retrieved packets. Both arms used qwen3.5:4b-q8_0 at the accepted local digest, 4,096-token context and the same instructions in alternating arm order. This isolated generation benchmark leaves authenticated application parity and the live verification pipeline unqualified.

| Source-reviewed measure | A | B |
|---|---:|---:|
| Complete, correct answers | 5/11 | 6/11 |
| Complete answers on the separate synthetic group | 3/4 | 3/4 |
| Literal quotes among claimed citations | 8/11 | 14/17 |
| Citations supporting a relevant claim | 7/11 | 11/17 |

Both arms answer the valve correctly. B repairs the Series introduction and MX connector answers. A answers the two-pack correctly through the French source on page 57. B loses that answer. A and B abstain on PROC-SAN-01. B's MX procedure answer cites text about a different detector and installation context for steps that the MX source does not support. B preserves the isolation prerequisite. Both omit mm from the HX flange answer. Exact quotes alone did not establish citation support.

**Awaiting Validation. Keep A active.** B improves rows and recall, with a modest answer gain. The two-pack regression, incomplete procedures, cross-document mixing, roughly 65% supporting citations and 82% larger logical vector footprint block the adoption recommendation. Eligibility for a future corpus decision requires resolving and rerunning these checks with the authenticated verification path. [Generation results](../../../data/phase7/s2/recovery/r5-verification/answers.json) · [Source review](../../../data/phase7/s2/recovery/r5-verification/answer-review.json) · [Evidence hashes](../../../data/phase7/s2/recovery/r5-verification/review-hashes.json).

## Isolation, compatibility and rollback

Baseline A uses the four existing active indexes under current local-owner authority. Synthetic A uses the legacy profile in the R5 stores. Each isolated arm uses separate document and generation IDs. The comparison joins originals by byte digest and checks BGE file hashes, including pooling. Receipts include source/vector readback and denied-group checks.

Before future adoption, freeze the passing implementation, model hashes, comparison and source-to-generation/index mapping. Rebuild from authorized originals in a separate namespace. Verify source, vectors, ACLs and authenticated app parity. With separate owner authorization, change the serving configuration as a single corpus selection. Retain the previous catalogue, generation IDs and stores. Roll back by restoring the previous selection and rechecking source access, index pointers and session evidence. Keep the index generations distinct. This run requires no live rollback.

## Reproduction

Use the local registered corpus, project Python environment and pinned model runtime. The runner checks Docker labels, loopback ports and mounted volumes before any write. Initialize ownership of a fresh R5 MinIO volume if the image cannot create local state.

~~~powershell
$env:MAINTIDOC_S4_PG_PORT='15525'
$env:MAINTIDOC_S4_QDRANT_PORT='16525'
$env:MAINTIDOC_S4_MINIO_PORT='19525'
$env:MAINTIDOC_S4_CONSOLE_PORT='19526'
docker compose --env-file .env.s1 -p maintidoc-r5 -f docker/s4.yaml up -d --pull never
# Only if fresh R5 MinIO volume ownership needs initialization
$project = docker volume inspect --format '{{index .Labels "com.docker.compose.project"}}' maintidoc-r5_objects
if ($project -ne 'maintidoc-r5') { throw 'Unexpected R5 volume' }
$image = docker inspect --format '{{.Config.Image}}' maintidoc-r5-postgres-1
docker run --rm --pull never --network none --mount type=volume,src=maintidoc-r5_objects,dst=/r5 --entrypoint chown $image 1000:1000 /r5
docker start maintidoc-r5-minio-1

$env:PYTHONUTF8='1'
$env:PYTHONPATH='src;scripts/phase1'
.venv/Scripts/python.exe -m pytest -q tests/test_r5_structure.py tests/test_layout_geometry_extraction.py tests/test_ingestion_configuration.py tests/test_indexing_configuration.py tests/test_manual_import.py tests/test_manual_processing_ui.py tests/test_r2_evidence_contract.py tests/test_r2_documentary_profile.py
.venv/Scripts/python.exe -u scripts/phase7/recovery/r5_compare.py --run review-one
.venv/Scripts/python.exe -u scripts/phase7/recovery/r5_compare.py --run review-one --audit-stored
.venv/Scripts/python.exe -u scripts/phase7/recovery/r5_compare.py --run review-one --answer-input
.venv/Scripts/python.exe -u scripts/phase7/recovery/r5_answers.py data/phase7/s2/recovery/r5-review-one
~~~

[First run](../../../data/phase7/s2/recovery/r5-initial) preserves failed generations and the partial read-only audit. [Verification run](../../../data/phase7/s2/recovery/r5-verification) contains rebuilt bindings and metrics.
