# Project Rules — <PROJECT NAME>

These rules apply automatically to **every conversation** in this workspace.

## 1. Project North Star
- **Domain**: `<Software / Data / Marketing / Finance / Research / Product>`
- **End Goal**: `<Describe the concrete final deliverables and success criteria>`
- **Reference Industry Standards**: `<Official frameworks, methodologies, or specs to follow>`

## 2. Working Style & Anti-Skip Gates
- Follow all principles in `AGENTS.md` (Critical Sparring Partner, Industry-Standard First, Back-to-Basic explanations, Design Preview before execution, and `agent_notes.md`).
- **Step-by-Step Execution**: Never generate a complete final deliverable before completing exploration, mapping, small-scale testing, and user spot-checking.
- **Verify Real Evidence**: Never assume file contents, schemas, data values, or external behavior without verifying first.

## 3. Workspace Folder Architecture
- `docs/MASTER_BACKLOG.md` — Master plan, progress tracker, and Story Log (**Single Writer: Master Agent**).
- `docs/INBOX_MASTER.md` — Cross-agent drop-box (**Append-Only** without reading its contents).
- `docs/qc/` — Independent audit reports and checklists per work unit (**Owner: QC Agent**, no duplicate files during Re-Audit).
- `tests/` *(for technical/data projects)* — Automated verification & regression scripts (**Owner: QC Agent**, Builder has *Run-Only* access).
- `tools/telemetry_dashboard.py` — Zero-token local Python script monitoring active context `Now` vs `Peak` → outputs `docs/telemetry_dashboard.html`.

## 4. Multi-Agent Coordination & Maker–Checker Boundaries
- **Cross-Agent Notes (For Master Agent)**: When the user asks to log a cross-unit idea, roadmap item, or presentation material, **IMMEDIATELY append 1 line** (`Append: true`, **WITHOUT reading the file**) to `docs/INBOX_MASTER.md` using the format `- [YYYY-MM-DD | Unit/Context] Concise note`.
- **Single Writer**: Only the **Master Agent** manages and edits `docs/MASTER_BACKLOG.md`. Worker agents do not need to read it automatically in order to preserve context hygiene.
- **Strict Maker–Checker Separation**:
  - **QC Agent**: Read-Only on Builder production files (never edit them directly).
  - **Builder Agent**: Never edit `docs/qc/` audit reports or `tests/` verification scripts owned by the QC Agent.
