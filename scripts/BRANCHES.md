# Repository Branch Inventory & Consolidation Recommendations

Snapshot taken during Phase 6 post-delivery consolidation (`feat/p6-s4-generic-low-latency`). **No branches have been deleted.**

| Branch | Last Commit Date | Tip (Short SHA) | Ahead / Behind `main` | Contained in `feat/p6-s4-generic-low-latency` | Recommendation | Reason |
|---|---|---|---:|---|---|---|
| `main` | 2026-11-26 | `3c0e95b` | +0 / -0 | YES | **Keep** | Local default branch (behind `origin/main` by 7 commits; fast-forward after PR #33 merge). |
| `origin/main` | 2026-11-27 | `ef09b3e` | +7 / -0 | YES | **Keep** | Remote default branch; target of PR #33 (`P6-S4 / Phase 6 delivered: I13 freeze + governance`). |
| `feat/p6-s4-generic-low-latency` | 2026-12-18 | `a23312e` | +131 / -0 (vs local `main`) | YES (HEAD) | **Delete after merge** | Active P6-S4 / Phase 6 delivery branch (PR #33). Tag `phase6-delivered` on the merge commit after merging. |
| `docs/phase5-security-extension-consolidated` | 2026-12-18 | `e9c2f09` | +132 / -0 | NO (1 merge commit ahead) | **Delete after merge** | Consolidated PR #34 bringing `origin/docs/phase5-security-extension` onto Phase 6 history. |
| `origin/docs/phase5-security-extension` | 2026-12-08 | `2ad7afa` | +12 / -0 | NO | **Delete after merge** | Original docs-only branch for P5-S5..S7 (#28-#30); superseded by PR #34 once merged. |
| `feat/i03-s1-independent-worker-managers` (`origin/...`) | 2026-12-14 | `72d712e` | +9 / -0 | YES | **Delete after merge** | Fully contained in `feat/p6-s4-generic-low-latency` (historical P6-S4 checkpoint CHG-0288). |
| `feat/p6-rag-runtime-optimization` (`origin/...`) | 2026-12-10 | `59bdaad` | +8 / -0 | YES | **Delete after merge** | Fully contained in `feat/p6-s4-generic-low-latency`. |
| `feat/p6-s4-reactive-rag` | 2026-12-14 | `40d1d16` | +92 / -0 | YES | **Delete after merge** | Fully contained in `feat/p6-s4-generic-low-latency`. |
| `origin/feat/p6-s4-reactive-rag` | 2026-12-14 | `fad11ac` | +100 / -0 | YES | **Delete after merge** | Fully contained in `feat/p6-s4-generic-low-latency` (same tip as `backup/p6-s4-reactive-20261214`). |
| `origin/feat/p6-s4-generic-multimodal-rag` | 2026-12-14 | `fad11ac` | +100 / -0 | YES | **Delete after merge** | Fully contained in `feat/p6-s4-generic-low-latency`. |
| `origin/backup/p6-s4-quality-screened-20261214` | 2026-12-14 | `c245095` | +84 / -0 | YES | **Archive tag** (e.g. `archive/p6-s4-quality-screened-20261214`) | Historical CHG-0295/0296 quality-screened backup; already an ancestor of `feat/p6-s4-generic-low-latency`. |
| `origin/backup/p6-s4-reactive-20261214` | 2026-12-14 | `fad11ac` | +100 / -0 | YES | **Archive tag** (e.g. `archive/p6-s4-reactive-20261214`) | Historical CHG-0296 backup; already an ancestor of `feat/p6-s4-generic-low-latency`. |
| `origin/backup/p6-s4-reactive-rag-20261214` | 2026-12-14 | `fad11ac` | +100 / -0 | YES | **Delete after merge** | Duplicate ref pointing to `fad11ac`, identical to `origin/backup/p6-s4-reactive-20261214`. |
| `origin/codex/p6-s2-project-sync-0231` | 2026-12-03 | `5a50ae2` | +8 / -0 | NO | **Archive tag or delete after review** | Early P6-S2 project sync prototype (`5a50ae2`); superseded by `5341548`..`ef09b3e` already on `origin/main`. |
