# Master Backlog, Roadmap & Story Log — <PROJECT NAME>

> **Exclusive Maintainer (Single Writer)**: **Master Agent**.  
> **Dual Purpose**:
> 1. **Development Compass & Parking Lot** across all specialist agents.
> 2. **Story Material** for the **Storyteller / Docs Agent** when building final documentation and presentations.
>
> **Access Rule**: Worker agents **DO NOT need to read this file automatically** to preserve context hygiene.

---

## 1. Agent Team Architecture *(Just-in-Time Spawning)*

| Official Agent Name | Universal Role | Room Status | Primary Focus & Access Boundaries |
| :--- | :--- | :---: | :--- |
| **Master Agent** | *Architect / PM* | ✅ Active | Single Writer for `MASTER_BACKLOG.md`, processes `INBOX_MASTER.md`, spawns rooms via `CreateConversation`, enforces industry standards |
| **Builder Agent 1** | *Maker / Execution* | ⏳ Planned | Step-by-step execution of core work units · Read-Only on `docs/qc/`, `tests/`, & `MASTER_BACKLOG.md` |
| **QC & Audit Agent** | *Checker (Read-Only)* | ⏳ Waiting for Output #1 | Independent audit + checklists in `docs/qc/` · Read-Only on Builder production files |
| **Docs & Presentation Agent** | *Storyteller (Read-Only)* | ⏳ Waiting for Mature Outputs | Read-Only across verified artifacts → synthesizes final report & Anti-Slop presentation deck |

---

## 2. Work Unit / Deliverable Progress Map

| # | Work Unit / Module | Owner | Build Status | QC Status | Notes / Output Evidence |
| :-: | :--- | :---: | :---: | :---: | :--- |
| 1 | `<Unit #1>` | Builder 1 | ⏳ Planned | ⏳ Pending | — |

---

## 3. Reminders & Parking Lot *(From `docs/INBOX_MASTER.md`)*

| ID | Source | Topic / Idea | Impact & Next Action | Status |
| :---: | :---: | :--- | :--- | :---: |
| **REM-01** | — | *(None yet)* | — | — |

---

## 4. Story & Learning Log *(Presentation Material for Docs Agent)*
- *(Record real anomalies caught, architectural decisions, and key lessons learned here)*

---

## 5. Master Agent Sync Log
- **YYYY-MM-DD**: Initialized workspace using `multi-agent-os`.
