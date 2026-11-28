# multi-agent-os — Antigravity AI Skill

**A Domain-Agnostic, Human-in-the-Loop Multi-Agent Operating System Skill for Google Antigravity.**  
*(Includes plain-Markdown governance templates like `AGENTS.md`, `MASTER_BACKLOG.md`, and `INBOX_MASTER.md` that can also be reused manually in any AI workspace.)*

---

## Why This Exists & Who Is This For?

Running a complex project inside a single long AI chat consistently fails in four ways:
1. **Yes-Man Bias & Toy Output**: AI agrees with flawed premises and rushes to build "just-works" prototypes instead of real-world industry-standard solutions.
2. **Context Rot & Memory Loss**: Around 400K–500K tokens, context compaction strips out nuanced constraints and checklist items.
3. **No Independent Quality Control**: The same agent that builds a deliverable rarely catches its own blind spots.
4. **Uncontrolled Token Burn**: Loading heavy files or keeping sprawling single-room histories wastes cached tokens on every turn.

`multi-agent-os` is specifically designed for:
- **Learners Starting From Zero (*Back to Basic*)**: Every agent explains new concepts using concrete analogies, official industry theory, and step-by-step gates—so you genuinely master the craft instead of blindly copy-pasting AI output.
- **Portfolio Builders Across Any Domain** *(Software, Data Analytics, Marketing, Finance, Product, Operations)*: Rather than rushing to produce something that "just works," the Master and specialist agents actively challenge weak ideas and steer every deliverable toward **real-world industry standards**.

---

## Team Architecture & End-to-End Workflow

`multi-agent-os` separates **Universal Governance (OS)** from **Project Domain (App)** through 4 specialized agent roles under **Human Product Owner** control:

| Stage | Owner | Action & Output | Control Gate |
| :---: | :--- | :--- | :--- |
| **0** | **Human PO + Master Agent** | Answer 4 onboarding questions, define North Star, scaffold `AGENTS.md`, `GEMINI.md`, `docs/MASTER_BACKLOG.md`, `docs/INBOX_MASTER.md`, and `tools/telemetry_dashboard.py`. | Explicit user approval before file creation. |
| **1** | **Maker / Builder Agent** | Execute work step-by-step using real-world industry standards, explain concepts from zero, and produce deliverables. | Preview gate + mandatory `agent_notes.md` check. |
| **2** | **Checker / QC Agent** | Perform independent **Read-Only** audit (code/logic, live source verification, full output check) and log findings to `docs/qc/`. | **Forbidden** from editing Builder files; uniform `CRITICAL` / `WARNING` / `NIT` severity. |
| **3** | **Human PO → Builder → QC** | User reviews audit (`oke`) → Builder fixes issues & runs verification script (`tests/`) → QC runs Re-Audit (#2) on the **same** report file. | Anti-duplicate report rule; Builders **forbidden** from editing `tests/`. |
| **4** | **Storyteller / Docs Agent** | Synthesize verified project artifacts and `MASTER_BACKLOG.md` into an Anti-Slop executive presentation or portfolio report. | **Strict Read-Only** on all source data and code. |

---

## Core Governance Pillars

1. **Real-World Industry Standard & Anti-Yes-Man (`AGENTS.md`)**
   - Every agent acts as a *Critical Sparring Partner*: challenges weak assumptions with evidence and trade-offs, and refuses "quick-and-dirty" shortcuts.
2. **2-Track Memory System (100% Compaction-Safe)**
   - **Private Memory (`<Artifact Dir>/agent_notes.md`)**: Isolated per agent UUID on disk; mandatory checklist gate before any final output—immune to `/compact`.
   - **Global Drop-Box (`INBOX_MASTER.md` → `MASTER_BACKLOG.md`)**: Worker agents append 1 line without reading; only the Master Agent maintains the backlog (*Single Writer*).
3. **Just-in-Time Agent Spawning**
   - Plan the full team architecture upfront, but spawn specialist rooms only when needed—keeping token usage lean and briefs grounded in real deliverables.
4. **Zero-Token Context Telemetry (`tools/telemetry_dashboard.py`)**
   - Standalone local Python script that scans Antigravity agent logs (`transcript.jsonl`) with **0 AI tokens**, displaying real-time `Now` vs `Peak` context windows and automatic `/compact` health indicators (`<250K` Safe · `250K–380K` Ideal Compact · `>380K` Compact Now).
5. **Anti-Slop Executive Presentation Standard**
   - Swiss editorial design guidelines for HTML/PDF slide decks—zero generic AI gradients, glassmorphism, or card clutter.

---

## Cross-Domain Adaptability

| Universal Role | Software / Web | Data Analytics | Marketing / Growth |
| :--- | :--- | :--- | :--- |
| **Master Agent** | Tech Lead / PM | Analytics Lead | Campaign Director |
| **Maker (Builder)** | Backend / Frontend Dev | Python / SQL / BI Analyst | Copywriter / Ads Strategist |
| **Checker (QC)** | QA / Code Auditor | Data & Lineage Validator | Brand & Fact-Check Auditor |
| **Storyteller (Docs)** | Tech Spec & Pitch Deck | Executive Insights Deck | Client Strategy Report |

*Built and verified natively as an **Antigravity Global Skill** (`~/.gemini/config/skills/`). All governance templates inside `resources/` are standard Markdown and can be copied manually into any project or AI workspace.*

---

## Repository Structure

```text
multi-agent-os/
├── README.md                         # Portfolio overview & setup guide
├── LICENSE                           # MIT License
├── .gitignore                        # Local cache & privacy exclusions
├── SKILL.md                          # Main skill procedure (4-question onboarding & JIT spawning)
├── resources/                        # Portable templates copied into any new project
│   ├── AGENTS.md                     # Universal thinking profile, industry-first & agent_notes gate
│   ├── PROJECT_RULES.md              # Adaptive project rules template (GEMINI.md)
│   ├── MASTER_BACKLOG.md             # Single-writer project backlog & story log template
│   └── INBOX_MASTER.md               # Append-only cross-agent drop-box template
├── references/                       # On-demand detailed playbooks (Progressive Disclosure)
│   ├── role_blueprints.md            # Room spawn briefs for Maker, Checker (QC), and Storyteller
│   ├── qc_protocol.md                # Domain-agnostic Maker-Checker & anti-duplicate Re-Audit SOP
│   └── antislop_deck_guide.md        # Swiss editorial Anti-Slop presentation design manual
├── scripts/
│   └── telemetry_dashboard.py        # 0-token local context monitor (copied to project tools/)
└── examples/
    └── telemetry_dashboard_preview.png # Live 0-token telemetry dashboard showcase
```

---

## Quick Start

### 1. Install as an Antigravity Global Skill
```bash
git clone https://github.com/baysyawala/multi-agent-os.git ~/.gemini/config/skills/multi-agent-os
```
*(On Windows PowerShell, clone to `$HOME\.gemini\config\skills\multi-agent-os`.)*

### 2. Activate in Any New Project
Open any empty or existing workspace and prompt:
> *"Activate `multi-agent-os` for this project."*

The Master Agent will ask 4 onboarding questions, scaffold your project rules and backlog, copy `tools/telemetry_dashboard.py` into your project, and spawn specialist rooms on demand.

### 3. Monitor Context Health (0 Tokens)
Run locally from your project root anytime:
```bash
python tools/telemetry_dashboard.py
```
Generates `docs/telemetry_dashboard.html` inside your project and opens it in your browser.

![Zero-Token Local Context Telemetry Dashboard](./examples/telemetry_dashboard_preview.png)

---

## Proven in Production

Battle-tested on an 8-portal **Job Data Scraping & Market Analysis** pipeline:
- **Independent QC Agent** audited live APIs + 100% CSV statistics in 1 turn (`127K` context), catching **3 `CRITICAL` issues** (23% mislabeled currencies, PII leaks, missing `__main__` guard) and unlocking **+155% more valid listings** (`1,030 → 2,633` rows) on Portal #1 alone.
- **Builder Agent** executed fixes while strictly respecting ELT boundaries and reporting an edge case back to QC **without ever modifying `tests/`** — passing Re-Audit with **0 `CRITICAL`**, **30/30 live API match**, and **0 PII leaks** (`476` emails & `15` phone numbers cleanly scrubbed).

---

## Author & License

Created by **Bay Syawala - BayHub.id** ([github.com/baysyawala](https://github.com/baysyawala))  
Released under the [MIT License](./LICENSE).
