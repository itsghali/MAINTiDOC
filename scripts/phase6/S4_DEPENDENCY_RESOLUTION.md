# P6-S4 final dependency resolution

13 December 2026 · `feat/i03-s1-independent-worker-managers` · working tree based on `59bdaad`

P6-S4 remains **blocked before live validation**. The workstation found the Toshiba USB volume at `Warning / Full Repair Needed`, with its exFAT dirty bit set. This session has no read access at `D:\`. The verified Series 3000 MkII PDF is on the repository drive and has no entry or job state in the current local application catalogue. DEC02 is approved and recorded for the exact source and the existing local demo ACL. Live ingestion still depends on the storage gate. [Previous recovery review](S4_FINAL_RECOVERY.md) · [Workstation storage report](../../data/phase6/s4/rt08-asset-recovery-20261213T143547590719Z.json)

## 1. Storage preservation

### Backup priorities

| Priority | What to preserve | Recovery evidence |
|---|---|---|
| First, any unique content on D: | Personal and work files, source PDFs available only on D:, annotations, manual corrections, experiment results, logs, altered model files and adapters, environment setup notes, and any database or object-store exports present on D:. Treat unclassified folders as unique until reviewed. | The workstation report identifies the volume, not its file inventory. This session cannot establish which of these files are actually on D:. |
| Second, pinned assets with a verified copy or known upstream | BGE-M3, the original BGE reranker, OpenAI CLIP, multilingual CLIP text, docTR weights and the Qwen store. Preserve verified local snapshots, configuration and tokenizer files when practical, especially for an offline rebuild. | A matching full digest and required support files are stronger evidence than a model name or mutable tag. Verify the exact asset before considering it recoverable. |
| Later, recreatable caches | Rebuildable snapshots, intermediates or indexes whose sources, metadata, provenance, ACLs, tooling and exact required models are recoverable. Unique benchmark evidence remains in the first category. | No restore or regeneration should be assumed merely because a directory is named `cache`. |

Runtime stays offline. The table identifies origin and evidence for any separately authorized restoration. It provides no instruction to fetch models during the recovery launcher.

| Asset | Origin and identity check |
|---|---|
| BGE-M3 | BAAI upstream. The archived index manifest and frozen baseline agree on `bf0653812b740fc2d5880cd77beb1be1d2ca080cb95de2e1d1452cfe2a17a5ca`. Verify the full archived set before use. A byte-identical upstream revision still needs confirmation. [BAAI model](https://huggingface.co/BAAI/bge-m3) |
| Original BGE reranker | BAAI `bge-reranker-v2-m3`, revision `953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e`. The upstream LFS SHA-256 and approved local identity are `d9e3e081faff1eefb84019509b2f5558fd74c1a05a2c7db22f74174fcedb5286`. Verify that revision and the tokenizer/configuration files. [Upstream model file](https://huggingface.co/BAAI/bge-reranker-v2-m3/blob/main/model.safetensors) |
| OpenAI CLIP | `openai/clip-vit-base-patch32`. The upstream LFS page matches archived weights SHA-256 `a63082132ba4f97a80bea76823f544493bffa8082296d62d71581a4feff1576f`. Verify the archived preprocessor and tokenizer hashes too. [Upstream model file](https://huggingface.co/openai/clip-vit-base-patch32/blob/main/pytorch_model.bin) |
| Multilingual CLIP text | Sentence Transformers revision `58edf8cada9e398793dca955574a48cbb7f18be2`. Preserve the full snapshot. The launcher uses local full blob digests where present and marks other file hashes as observations. [Pinned upstream snapshot](https://huggingface.co/sentence-transformers/clip-ViT-B-32-multilingual-v1/tree/58edf8cada9e398793dca955574a48cbb7f18be2) |
| docTR detector and recognizer | Mindee docTR, installed runtime `1.1.0`. The local worker checks `db_resnet50-79bd7d70.pt` and `crnn_vgg16_bn-0417f351.pt` by SHA-256 prefix. Keep a previously verified copy and record its full hashes if available. [Mindee upstream](https://github.com/mindee/doctr) |
| Qwen | Ollama `qwen3.5:4b-q8_0`. Registry prefix `e15635ee9312` matches the pinned manifest `e15635ee93129fd2086640926e900c37589c5167561104abc3914bd6644c7e07`. Restore only when the manifest and all declared blob hashes and sizes match. [Ollama model digest](https://ollama.com/library/qwen3.5:4b-q8_0) |

### Non-destructive diagnostics and backup checks

Run this now from the MAINTiDOC root in Windows PowerShell. It records one JSON with storage metadata, initial service availability and the source decision. Preparation stops before model hashing or loading, service startup and catalogue writes.

```powershell
.\scripts\phase6\Run-P6-S4-AssetRecovery.ps1 -PrepareDependencies
```

For direct inspection in an elevated Windows PowerShell when needed, the following commands query the drive, disk reliability, dirty state and System log. Use the preflight report if it already contains the necessary results. Event timing and device identifiers must agree before attributing an error to this drive. USB bridges can limit the available reliability counters.

```powershell
Get-Volume -DriveLetter D | Format-List DriveLetter, UniqueId, FileSystem, HealthStatus, OperationalStatus, SizeRemaining
Get-Partition -DriveLetter D | Get-Disk | Format-List Number, FriendlyName, BusType, HealthStatus, OperationalStatus
Get-Partition -DriveLetter D | Get-Disk | Get-StorageReliabilityCounter
Get-CimInstance Win32_Volume -Filter "DriveLetter='D:'" | Select-Object DriveLetter, FileSystem, DirtyBitSet
fsutil dirty query D:
Get-WinEvent -FilterHashtable @{
    LogName = 'System'
    StartTime = (Get-Date).AddDays(-3)
    Id = 7, 11, 15, 51, 55, 98, 129, 153, 157, 219, 225
} -MaxEvents 80 | Select-Object TimeCreated, ProviderName, Id, Message
```

When D: stays connected, `Get-ChildItem -LiteralPath 'D:\' -Force | Select-Object Name,Mode,LastWriteTime` is a top-level inventory only. Start with known unique files if there are repeated disconnects or read errors. Avoid a recursive diagnostic sweep or long scan before securing the data. [Microsoft disk error guidance](https://learn.microsoft.com/en-us/troubleshoot/windows-server/backup-and-storage/troubleshoot-data-corruption-and-disk-errors) · [Microsoft dirty-bit query](https://learn.microsoft.com/windows-server/administration/windows-commands/fsutil-dirty)

The backup destination must be a separate healthy physical disk with sufficient free space for the selected data and logs. Record source and destination, each protected folder, copy result and unreadable files. Prefer a pre-existing verified backup or copy the unique files to a new non-mirrored destination. Validate counts and sizes, then open representative files directly on the destination. Verify hashes for the irreplaceable files where both copies are readable. If the source starts disappearing or returns new I/O errors, pause verification reads and prioritize recovery of the remaining unique files. The commands below check the physical separation and a selected backup sample. Replace the example drive and file paths.

```powershell
$backupLetter = 'E'
Get-Partition -DriveLetter 'D', $backupLetter | Select-Object DriveLetter, DiskNumber
Get-Volume -DriveLetter $backupLetter | Select-Object HealthStatus, OperationalStatus, SizeRemaining
Get-FileHash -Algorithm SHA256 -LiteralPath 'D:\SelectedFolder\important-file', 'E:\VerifiedBackup\SelectedFolder\important-file'
```

After confirming backup readiness and stable access, an elevated plain `chkdsk D:` can provide a consistency report without repair switches. It can still read extensively from the drive. Review that result and the verified backup before asking for a repair decision. Any file-system repair, formatting or partition change needs explicit owner approval. A dirty bit, I/O warning or positive hash check alone leaves the cause of the original reranker error unresolved. The storage gate now also requires a clear dirty state and rechecks the volume identity after asset verification. [Microsoft chkdsk](https://learn.microsoft.com/windows-server/administration/windows-commands/chkdsk)

## 2. Series 3000 MkII source authorization

| Item | Verified or proposed value |
|---|---|
| Exact verified source | `data/benchmarks/maintenance/12642_Series 3000 MKII_MAN0878_V8_1115_EMEA.pdf` |
| SHA-256 | `c370dbd7c16a6471a3c5f9f561645d6882f19e467ddf25a32f86fc95b2cfac30` |
| Metadata from the PDF | Series 3000 MkII Gas Detector Technical Manual, MAN0878 Issue 8, August 2015, English, 43 pages, 4,678,811 bytes. Existing import validation passed. |
| Local registration | Zero catalogue matches for this hash and no local processing state. Searchline, Honeywell Rev A and SAN-LAB remain the three indexed local registrations. |
| Evaluation anchors | Page 35 supports the `S3KAL2` fixture. Page 23 supports the monitoring-icon fixture. The fictitious Series reference remains an abstention or clarification control. |
| Approved local access | DEC02 authorizes this exact PDF for local MAINTiDOC evaluation only. Reuse the existing `local_owner_demo` group and `local_owner` ingestion principal with `local_maintenance_validation` in `maintidoc-ui-local`. Redistribution and membership changes are outside the approved scope. |

Official project provenance is PDF §2 pp. 1–2 for authorized sources and §4.2 p. 4 and §9 pp. 6–7 for verified references and current authorization. The group and the equipment namespace are the existing local implementation profile. The decision record in `data/phase6/s4/series-3000-source-approval.json` contains the exact source hash, approved group, local scope and owner instruction. [Existing validation and import](../phase1/manual_import.py) · [Existing ingestion adapter](../phase1/manual_processing.py)

### Isolated ingestion and rollback plan

1. Record the pre-change catalogue hash and the existing documents' index IDs, generation IDs and counts. Record the verified owner decision. Confirm healthy storage and the existing dedicated services before model reads.
2. Use the existing Compose files with a separate project and fresh named volumes for the rehearsal. The network policy limits the app to loopback and the existing approved ports. Schedule the rehearsal when those ports are free or use a separately isolated host with the same port policy. Keep the active catalogue, source files and collections out of the rehearsal. Reuse the existing PDF validation, ingestion and index services with the approved local group.
3. Register only the verified PDF through `register_pdf` in the rehearsal catalogue. It takes the existing catalogue lock, identifies duplicates by content SHA-256, re-verifies a prior source, writes imports content-addressed, preserves the catalogue history and publishes atomically. Initial registration leaves ACL and index state pending.
4. Run the existing per-document processing path on that file only. It validates the bytes and page limits, extracts native text and page assets, uses protected local OCR where required by the existing pipeline, chunks and binds source metadata, stores the source and generated objects in MinIO and metadata in PostgreSQL, embeds eligible text and visuals using the verified local models, and writes Qdrant points scoped to its new index ID. The service verifies source, point hashes, counts and live policy before activation. Repeat registration only as an idempotence check. Reuse an already verified generation and index rather than rebuilding them.
5. Verify authorized source and retrieval access, denial to the existing other-group test identity, page and chunk binding, both Series positives, and the fictitious reference. Verify the three current app registrations are untouched. After reviewing the isolated evidence, carry out active registration only under the explicitly approved source and ACL decision, using the existing single-document path and recording the new IDs. FullSuite checks local provenance and then the active source hash and ACL in PostgreSQL and MinIO.
6. If an active publication fails or must be withdrawn, use the existing `IndexService.change_access` with an empty group set for the **Series document ID only**, through an authorized administrator. This durably blocks access, including previously published sessions. Then restore the pre-change catalogue projection or remove only the new entry under the existing catalogue lock, with the latest catalogue backed up and concurrent changes reconciled. Preserve the PDF, MinIO and Qdrant objects, per-job evidence and other documents. `IndexService.rollback` can reactivate an authorized retained index and is unsuitable as a de-registration mechanism for a new document. [Index verification, access change and rollback](../../src/maintidoc/indexing/service.py)

## 3. Implementation and remaining live validation

The launcher gates FullSuite on volume status, the owner decision, indexed source coverage, asset identities, dedicated services and the live Series authority check. It verifies the Qwen manifest digest against the same bytes it parses and rejects conflicting sizes for the same blob descriptor. The existing single-pass locked index manifest remains in place. The native Qdrant comparison now includes both Series cases. The pilot groups simple-query cold and warm p95 separately and records the proposed sprint warm-text limit with an explicit denominator for failed and unmeasured trials. The live worker probe faults only its launcher-owned CPU child, verifies a replacement inference and waits for actual expiry with the configured 300-second retention. Historical 5-second lifecycle evidence is retained and explains why the real 300-second check is still useful. [Historical lifecycle evidence](../../data/phase6/s4/i02-real-lifecycle-20261212T175207875635Z/summary.json)

After the storage gate passes and the approved source is indexed, run:

```powershell
.\scripts\phase6\Run-P6-S4-AssetRecovery.ps1 -FullSuite
```

The command verifies assets and services, runs the seven coexistence tests, the current oracle, Searchline cold/warm with ground-truth citation and model reuse, native Qdrant baseline and candidate comparison, image/text validation, sampled CPU/GPU parity, the paired FullSuite trials, the CPU worker fault and retention probe and the final reference regression. It produces one consolidated report with links to each underlying run. The representative documentary evaluation and the current live Keycloak/HTTP/MCP security suite are separate acceptance dependencies. Use the existing Phase 5 fictional-user and test-only workflow for ownership, denied other-group access, mid-request revocation and ticket-approval cases. Workstation asset access and the dedicated fixture environment are required. [Live validation protocol](S4_EVALUATION.md) · [Keycloak/HTTP/MCP fixture instructions](../phase5/S4_README.md)

| Gate | Evidence before P6-S4 acceptance |
|---|---|
| Official simple-query p95 < 30 s | Representative simple-query timings with declared thermal conditions, sample size and failures. The diagnostic pilot statistics remain provisional. |
| Official supported citations ≥ 90%, no leakage or unapproved ticket | Semantic support reviewed claim by claim against exact authorized excerpts. Real authorization, revocation and MCP approval fixture results. |
| Proposed warm text < 10 s | Grounded end-to-end warm requests with verified worker and Qwen reuse. Report the distribution and failed or missing requests. |
| Proposed Hit@5 ≥ 90% and Hit@20 ≥ 95% | Current native retrieval on a representative judged set. The retrospective counts of 216/224 and 218/224 remain historical ranking evidence. |
| Proposed answer correctness ≥ 90% and traceability 100% | Representative reviewed responses. Compare each claim and its exact source version, page and passage, then include negative cases and review unsupported instructions. |
| Zero regression failures | Current reference and targeted suites plus the distinct live cases on the eligible workstation. |

All live acceptance criteria remain pending. The source controls are prepared for the exact PDF and no catalogue or ACL mutation was performed. Backup readiness and the source-use authorization are distinct owner decisions.

## Local verification

The final preparation command verified the PDF and active catalogue readback and emitted `DEPENDENCY_REVIEW_READY`, with `DRIVE_ACCESS_DENIED` and `SOURCE_AUTHORIZATION_PENDING`. The FullSuite gate was exercised on this workstation profile and stopped with zero model experiments. The reference suite passed 645 tests with one existing Qdrant warning. The final targeted suite passed 111 tests. An initial targeted run exposed a missing category default for a blocked warm fixture. The correction kept that trial in scope and passed the rerun. The passing suites overlap. The real five-minute worker wait, real model recovery and final post-live regression remain pending. [Preparation JSON](../../data/phase6/s4/rt08-asset-recovery-20261213T145037875964Z.json) · [Blocked FullSuite](../../data/phase6/s4/rt08-asset-recovery-20261213T144558825406Z.json) · [Reference JUnit](../../data/phase6/s4/p6-s4-final-dependencies-20261213/reference.xml) · [Targeted JUnit](../../data/phase6/s4/p6-s4-final-dependencies-20261213/targeted-launcher.xml)

## Claim review handoff

The consolidated application evidence now binds each review packet to the SHA-256 of its trial file. It exposes trial and claim ordinals, source hashes and page/element pointers so the reviewer can open the exact saved trial. It adds no quoted passages or answer text to the packet. A complete machine reference requires a valid source digest, a positive integer page, an element ID and a quote match. Semantic support, answer correctness and unsupported-instruction checks await human review. Failed or blocked trials are marked unavailable for semantic review and stay in the evaluation denominator. The focused verification passed 45 tests. Compatibility was checked by reading the existing failed application pair without rerunning it. [Targeted JUnit](../../data/phase6/s4/p6-s4-final-dependencies-20261213/semantic-review.xml)

## DEC02 recorded — 13 December 2026

The owner approved the exact Series 3000 MkII PDF for local MAINTiDOC evaluation with `local_owner_demo` access through the existing `local_owner` principal. The source authorization evidence records the instruction verbatim. DEC01 remains pending.

A registration-only rehearsal used the existing import adapter in a separate catalogue under the repository evidence directory. The staged PDF SHA-256 matches the verified 43-page source. The repeated registration returned the existing entry with a byte-identical staged catalogue. Staged ACL and processing state are absent. The before/after fingerprints confirm that the active catalogue and its three indexed registrations, ACLs, index IDs and job states remain identical. The generic import metadata is generated by the existing adapter, and the separate decision record is the evidence of the chat authorization. No serving backend, Docker namespace, ingestion process or model asset was opened in this rehearsal.

The live preflight now recognizes the approval and reports `SOURCE_REGISTRATION_OR_INDEX_PENDING`. The next stage requires the storage gate and isolated live services. The registration-only rehearsal can be reused for that stage. [DEC02 source approval](../../data/phase6/s4/series-3000-source-approval.json) · [Isolated registration evidence](../../data/phase6/s4/series-3000-dec02-rehearsal-20261213T154900745284Z/report.json)

### Rehearsal backend isolation check

Rendered the existing Compose definitions for `maintidoc-ui-local` and `maintidoc-series-3000-dec02-rehearsal` using synthetic configuration credentials. The rehearsal resolves to three distinct project-scoped named volumes for Postgres, MinIO and Qdrant. All published ports bind to loopback. The two profiles share ports `15490`, `19190`, `19191` and `16390`. No containers or volumes were created by the check. [Compose isolation evidence](../../data/phase6/s4/series-3000-dec02-rehearsal-20261213T154900745284Z/compose-isolation-review.json)

The current Phase 1 processing adapter has fixed live backend connections. Passing the rehearsal catalogue root would only change its filesystem paths. The adapter now rejects that combination before reading the catalogue or contacting a service, for both ingestion and live reads. For the actual rehearsal, use explicit service clients bound to the rehearsal project and verify the project's mounted volume identities before the first write. The two projects require separate time windows on these ports. Keep both the storage gate and the DEC02 ACL restriction in force.

The isolation guard passed both staged-root tests. The focused suite passed 36 tests and the unchanged reference suite passed 645 with one existing Qdrant warning. A post-check matched the active catalogue and all three job-state hashes to the DEC02 baseline. DEC01 still blocks the live rehearsal and indexing. [Focused test evidence](../../data/phase6/s4/series-3000-dec02-rehearsal-20261213T154900745284Z/isolation-final-targeted.xml) · [Reference regression evidence](../../data/phase6/s4/series-3000-dec02-rehearsal-20261213T154900745284Z/isolation-reference.xml)

### Resume after a fresh storage check

The owner reported that D: works on the workstation. Work still receives WinError 5 on the drive and Docker's local engine pipe. That access restriction leaves the current workstation volume health, dirty bit, backup readiness and Docker run state unverified from Work. The earlier dirty-volume report is historical. No repair is required by this runbook if a fresh owner-session storage gate returns READY. If it still reports a storage fault, retain evidence and verify backup readiness before requesting a repair decision. [Read-only Work preflight](../../data/phase6/s4/rt08-asset-recovery-20261213T164357158972Z.json)

Run once in the owner Windows PowerShell 5.1 session, with Docker Desktop available and all four shared loopback ports free for a pending rehearsal.

```powershell
.\scripts\phase6\Run-P6-S4-AssetRecovery.ps1 -ResumeValidation
```

The consolidated launcher gates model reads on storage, renders and checks the Compose configuration, and validates the exact engine, project, running container, loopback bindings, Compose-labelled local volumes and mounts before connecting the services. It verifies the Series source, index counts, indexed passages and positive and negative ACLs in the rehearsal. The three documentary trials use the same application graph scoped to the Series-only catalogue, with expected references and a fictitious-reference control. The report binds those trials to their file hashes for further semantic review. The launcher keeps the rehearsal volumes and normally stops only the rehearsal containers it started. It stops safely if an existing service occupies a shared port. Use a rehearsal window before launching the active app. A pre-existing running rehearsal stays running and must release the shared ports before active publication.

After a passing rehearsal in the same run, the launcher publishes only the DEC02 source through normal single-document processing, verifies the matching generation and index, checks current live authority, and compares other catalogue entries and job hashes. A failed publication attempts to block only the Series document and withdraw only its catalogue entry after the block. The failed job, objects, vectors and previous catalogue projection are kept. A partial publication or failed rollback requires reviewing that specific document before retrying. If the source is already correctly indexed, the resume command skips rehearsal and publication, verifies current authority, and continues with the existing FullSuite.

Use `-SeriesRehearsal` for the isolated stage alone. The original `-FullSuite` mode still requires an indexed Series source. Neither mode qualifies Keycloak, MCP or the representative evaluation on its own. The work so far verifies Compose rendering and the local safety gates. Docker-backed ingestion, application trials, active publication and end-to-end qualification remain pending.

The launcher was exercised from this session in `-ResumeValidation` mode. It returned `DRIVE_ACCESS_DENIED` before model access, rehearsal or active writes. The active catalogue and all three pre-existing job files still match the DEC02 baseline digests. Both real Compose configurations passed static validation with synthetic credentials. The initial focused command lacked the Phase 1 adapter on the import path. The rerun with the required import path passed 38 tests, including simulated publication and rollback. [Blocked launcher evidence](../../data/phase6/s4/rt08-asset-recovery-20261213T164933669258Z.json) · [Focused tests](../../data/phase6/s4/series-3000-dec02-rehearsal-20261213T154900745284Z/backend-resume-final-targeted.xml)

The reference regression passed 645 tests with one existing Qdrant server-version warning and zero failures, errors or skips. These local tests do not substitute for the Docker-backed rehearsal or post-live regression. [Reference JUnit](../../data/phase6/s4/series-3000-dec02-rehearsal-20261213T154900745284Z/backend-publication-reference.xml)
