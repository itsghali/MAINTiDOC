# MAINTiDOC

> **Multimodal & Agentic Maintenance Documentation Assistant**  
> *Assistant documentaire multimodal et agentique pour la maintenance industrielle et technique*

---

## 1. Project Overview

**MAINTiDOC** is an AI-powered assistant engineered to accelerate and secure industrial and technical maintenance operations. It provides maintenance technicians and operators with:

- **Multimodal Document Understanding:** Semantic querying and deep retrieval over complex technical documentation (equipment manuals, maintenance guides, schematics, electrical diagrams, engineering tables).
- **Visual Anomaly Analysis:** Interpretation of equipment photographs, sensor readouts, error codes, and physical damage captured in the field.
- **Agentic Workflows via Model Context Protocol (MCP):** Automated, grounded interactions with external technical tools, diagnostic systems, maintenance logs, and inventory databases.
- **Strictly Grounded & Cited Answers:** Zero-hallucination operational guidance citing specific source documents, sections, page numbers, and figures.
- **Human-in-the-Loop Safeguards:** Mandatory confirmation gates for critical or security-sensitive maintenance interventions.

---

## 2. Official Source of Requirements

The sole primary source of truth for all business, functional, and architectural requirements is:

**`Projet IA Générative Multi Modale V2.pdf`**  
*(Integrative Project Specification / Cahier des charges)*

### Core Rule of Truth
- **No speculative requirements:** Requirements must derive directly from the official PDF.
- **No premature architectural locks:** No framework, database, or model is considered final until formally justified, specified, and approved.
- **Unknown items marked explicitly:** Any requirement, parameter, or decision not yet specified in the PDF or subsequent approved steps is marked `TBD — To Be Defined` or `OPEN QUESTION`.

> [!NOTE]
> **Existing Prototype Notice:**  
> An early exploratory prototype exists in `../lab2/MaintiDoc_SAN/`. Compatibility with the validated architecture has not yet been reviewed. In accordance with project governance, no existing code is modified, deleted, or assumed as baseline until formally evaluated in the appropriate step.

---

## 3. Documentation-First Methodology

MAINTiDOC adheres strictly to a **20-step documentation-first lifecycle**. No implementation or feature development is permitted until its upstream specifications, architecture, and governance controls have been formally documented and approved.

```text
Official PDF / Cahier des charges
        ↓
01. Requirements analysis          [CURRENT STEP: IN PROGRESS]
        ↓
02. Functional specification       [NOT STARTED]
        ↓
03. Use cases                      [NOT STARTED]
        ↓
04. Business workflow              [NOT STARTED]
        ↓
05. Functional architecture        [NOT STARTED]
        ↓
06. Multimodal RAG architecture    [NOT STARTED]
        ↓
07. Agentic AI + MCP architecture  [NOT STARTED]
        ↓
08. Data strategy                  [NOT STARTED]
        ↓
09. Security                       [NOT STARTED]
        ↓
10. Fine-tuning strategy           [NOT STARTED]
        ↓
11. Prompt & structured outputs    [NOT STARTED]
        ↓
12. Evaluation strategy            [NOT STARTED]
        ↓
13. UI/UX                          [NOT STARTED]
        ↓
14. Technical architecture         [NOT STARTED]
        ↓
15. Diagrams                       [NOT STARTED]
        ↓
16. Backlog & roadmap              [NOT STARTED]
        ↓
17. PoC                            [NOT STARTED]
        ↓
18. Testing                        [NOT STARTED]
        ↓
19. Deployment                     [NOT STARTED]
        ↓
20. Final documentation & defense  [NOT STARTED]
```

---

## 4. Repository Navigation & Step Directory

The repository documentation is organized into sequential step folders under `docs/`:

| Step | Folder | Description | Status |
| :---: | :--- | :--- | :---: |
| **01** | [`docs/01_requirements/`](docs/01_requirements/README.md) | Requirements analysis extracted from the PDF | **IN PROGRESS** |
| **02** | [`docs/02_functional_specification/`](docs/02_functional_specification/README.md) | Actors, business rules, inputs/outputs | NOT STARTED |
| **03** | [`docs/03_use_cases/`](docs/03_use_cases/README.md) | Primary operational scenarios and edge cases | NOT STARTED |
| **04** | [`docs/04_business_workflow/`](docs/04_business_workflow/README.md) | Maintenance process and decision flows | NOT STARTED |
| **05** | [`docs/05_functional_architecture/`](docs/05_functional_architecture/README.md) | Functional components and responsibilities | NOT STARTED |
| **06** | [`docs/06_multimodal_rag/`](docs/06_multimodal_rag/README.md) | Ingestion, multimodal retrieval, citations | NOT STARTED |
| **07** | [`docs/07_agentic_mcp/`](docs/07_agentic_mcp/README.md) | Agent workflows, tools, MCP architecture, HITL | NOT STARTED |
| **08** | [`docs/08_data/`](docs/08_data/README.md) | Technical corpus, metadata model, governance | NOT STARTED |
| **09** | [`docs/09_security/`](docs/09_security/README.md) | Security requirements, access control, audit | NOT STARTED |
| **10** | [`docs/10_finetuning/`](docs/10_finetuning/README.md) | Domain fine-tuning strategy & datasets | NOT STARTED |
| **11** | [`docs/11_prompts_outputs/`](docs/11_prompts_outputs/README.md) | Prompt engineering & structured schemas | NOT STARTED |
| **12** | [`docs/12_evaluation/`](docs/12_evaluation/README.md) | Evaluation metrics, benchmarks, test sets | NOT STARTED |
| **13** | [`docs/13_ui_ux/`](docs/13_ui_ux/README.md) | Operator user flows, screen wireframes | NOT STARTED |
| **14** | [`docs/14_technical_architecture/`](docs/14_technical_architecture/README.md) | Technology choices, deployment topology | NOT STARTED |
| **15** | [`docs/15_diagrams/`](docs/15_diagrams/README.md) | Architectural and sequence diagrams index | NOT STARTED |
| **16** | [`docs/16_backlog_roadmap/`](docs/16_backlog_roadmap/README.md) | Implementation backlog and milestones | NOT STARTED |
| **17** | [`docs/17_poc/`](docs/17_poc/README.md) | Proof-of-concept scope and validation | NOT STARTED |
| **18** | [`docs/18_testing/`](docs/18_testing/README.md) | Test strategy, test levels, regression | NOT STARTED |
| **19** | [`docs/19_deployment/`](docs/19_deployment/README.md) | Deployment environments and monitoring | NOT STARTED |
| **20** | [`docs/20_final_documentation/`](docs/20_final_documentation/README.md) | Defense plan, final report, demo scenario | NOT STARTED |

### Global Documents
- [`AGENTS.md`](AGENTS.md): Global governance rules and operating procedures for AI agents and contributors.
- [`ARCHITECTURE.md`](ARCHITECTURE.md): Global architecture overview, principles, and decision status.
- [`docs/CHANGELOG.md`](docs/CHANGELOG.md): Append-only audit log of all AI-assisted changes (`CHG-XXXX`).
- [`docs/decisions/`](docs/decisions/README.md): Architecture Decision Records (ADRs).

---

## 5. Current Project Status

- **Active Step:** `01_requirements` (Status: **IN PROGRESS**)
- **Subsequent Steps (02–20):** Status: **NOT STARTED**
- **Application Code:** **UNMODIFIED** (No runtime implementation until upstream phases are approved).

---

## 6. Contributor & Agent Guidelines

All human and AI contributors must follow the protocol defined in [`AGENTS.md`](AGENTS.md):

1. **Understand before coding:** Never write application code without an approved requirement and specification.
2. **Consult source requirements:** Verify against `Projet IA Générative Multi Modale V2.pdf`.
3. **Scope containment:** Only edit files belonging to the active authorized step.
4. **Log every change:** Every meaningful modification must append an entry to [`docs/CHANGELOG.md`](docs/CHANGELOG.md).
5. **No destructive actions:** Preserve existing files, exploratory prototypes, and historical logs.
