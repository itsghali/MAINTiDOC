# Repository Branch Inventory & Consolidation Recommendations

Snapshot taken during P5-S6 closure (`CHG-0339`, relative to `main` at `bd532c5` — merge of PR #36 / P5-S5 `CHG-0336`). **No branches have been deleted.**

| Branch | Last Commit Date | Tip (Short SHA) | Ahead / Behind `main` | Status / Recommendation | Notes |
|---|---|---|---:|---|---|
| `main` (`origin/main`) | 2026-12-19 | `bd532c5` | +0 / -0 | **Keep** | Default branch at PR #36 merge (P5-S5 `CHG-0336`). Advances on PR #37 merge (P5-S6 `CHG-0339`). |
| `feat/p5-s6-hardening` (`origin/...`) | 2026-12-19 | `2f1ad70` (pre-closure) | +15 / -0 | **Delete after PR #37 merge** | Active P5-S6 hardening branch (PR #37, issue `#29`). |
| `feat/p5-s5-privacy` (`origin/...`) | 2026-12-19 | `8e951b5` | +0 / -1 | **Merged (PR #36)** | Safe to delete after review; fully merged into `main`. |
| `chore/consolidation-followup` (`origin/...`) | 2026-12-18 | `4cfdd96` | +0 / -6 | **Merged (PR #35)** | Fully merged into `main` (`.gitattributes`, `Backup-LocalState.ps1`). |
| `docs/phase5-security-extension-consolidated` (`origin/...`) | 2026-12-18 | `982fcaf` | +0 / -9 | **Merged (PR #34)** | Fully merged into `main`. |
| `feat/p6-s4-generic-low-latency` (`origin/...`) | 2026-12-18 | `cdcfb31` | +0 / -17 | **Merged (PR #33)** | Fully merged into `main`; tag `phase6-delivered` on `434ae3a`. |
| `feat/p6-s4-reactive-rag` | 2026-12-14 | `40d1d16` | +0 / -61 | **Delete (ancestor of `main`)** | Historical P6-S4 branch. |
| `origin/feat/p6-s4-reactive-rag` | 2026-12-14 | `fad11ac` | +0 / -53 | **Delete (ancestor of `main`)** | Same tip as `origin/backup/p6-s4-reactive-20261214`. |
| `origin/feat/p6-s4-generic-multimodal-rag` | 2026-12-14 | `fad11ac` | +0 / -53 | **Delete (ancestor of `main`)** | Same tip as `origin/backup/p6-s4-reactive-20261214`. |
| `feat/i03-s1-independent-worker-managers` (`origin/...`) | 2026-12-14 | `72d712e` | +0 / -144 | **Delete (ancestor of `main`)** | Historical P6-S4 checkpoint CHG-0288. |
| `feat/p6-rag-runtime-optimization` (`origin/...`) | 2026-12-10 | `59bdaad` | +0 / -145 | **Delete (ancestor of `main`)** | Fully contained in `main`. |
| `origin/docs/phase5-security-extension` | 2026-12-08 | `2ad7afa` | +0 / -141 | **Delete (superseded)** | Superseded by merged PR #34. |
| `origin/backup/p6-s4-quality-screened-20261214` | 2026-12-14 | `c245095` | +0 / -69 | **Archive tag (ancestor of `main`)** | Historical CHG-0294/0295 backup ref. |
| `origin/backup/p6-s4-reactive-20261214` | 2026-12-14 | `fad11ac` | +0 / -53 | **Archive tag (ancestor of `main`)** | Historical CHG-0296 backup ref. |
| `origin/backup/p6-s4-reactive-rag-20261214` | 2026-12-14 | `fad11ac` | +0 / -53 | **Delete (duplicate ref)** | Identical tip to `origin/backup/p6-s4-reactive-20261214`. |
| `origin/codex/p6-s2-project-sync-0231` | 2026-12-03 | `5a50ae2` | +1 / -146 | **Keep (open draft PR #27)** | Untouched per owner instruction. |
