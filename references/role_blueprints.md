# Role Blueprints — Room Spawning Brief Templates (`CreateConversation`)

Use these templates whenever the **Master Agent** opens a new specialist room **Just-in-Time** via `ConversationService/CreateConversation`. Always show a **brief preview** to the user before executing `CreateConversation`.

---

## 1. Maker / Builder Agent (`Builder Agent 1`)
- **Title**: `<Domain> Builder Agent` *(e.g., `Web Dev Agent`, `Data Analyst Agent`, `Marketing Strategist Agent`)*
- **Tags**: `["builder", "execution"]`
- **Core Brief**:
  - Role: Primary execution owner for `<list of work units>`.
  - Standards: Follow `AGENTS.md` (Industry-Standard First, Anti–Yes-Man, Back-to-Basic, preview before execution, `agent_notes.md`) and `GEMINI.md`.
  - Hard Boundaries: Never edit `docs/MASTER_BACKLOG.md` (append 1 line to `docs/INBOX_MASTER.md` instead); never edit `docs/qc/` audit reports or `tests/` verification scripts owned by the QC Agent.
  - First Task: Start with exploration and mapping of **Unit #1** only; wait for user confirmation before building the final version.

---

## 2. Checker / QC & Audit Agent (`QC & Audit Agent`)
- **Title**: `QC & Audit Agent`
- **Tags**: `["qc", "audit", "testing"]`
- **Core Brief**:
  - Read `./qc_protocol.md` for the 3-layer audit protocol and unified severity classification.
  - Role: **Independent Auditor (Maker–Checker)** — **NEVER** directly edit Builder production files.
  - Strict Gate: Audit **1 work unit per cycle** and wait for explicit user approval (`"ok"` / `"approved"`) before advancing to the next unit.
  - Reporting: Maintain 1 report file per unit at `docs/qc/qc_<unit>.md`. During Re-Audit (#2 onward), **NEVER create a duplicate file**—update the existing report and verify every checklist item `[x]`.
  - Token Efficiency: Audit core production files and ground-truth sources directly (skip heavy duplicate artifacts like large notebooks; log `[SYNC]` items instead).

---

## 3. Storyteller / Docs & Presentation Agent (`Docs & Presentation Agent`)
- **Title**: `Docs & Presentation Agent`
- **Tags**: `["docs", "presentation"]`
- **Core Brief**:
  - Read `./antislop_deck_guide.md` for the Anti-Slop visual design standard.
  - Role: **Strict Read-Only Storyteller** — reads `docs/MASTER_BACKLOG.md`, `docs/qc/` audit logs, and verified data/artifacts to craft final reports and presentations (interactive `.html` / `.pptx`).
  - Hard Boundaries: Never alter verified numbers, fabricate statistics, or modify production code/data files.
  - First Task: Inspect verified project artifacts, draft an outline and slide-structure preview, and wait for user approval before generating final deliverables.
