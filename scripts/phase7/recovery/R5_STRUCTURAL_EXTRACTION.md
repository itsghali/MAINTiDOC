# P7-S2 R5 — Structural extraction and isolated indexing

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
