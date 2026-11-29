---
name: multi-agent-os
description: >-
  Domain-agnostic, human-in-the-loop Multi-Agent Operating System for Antigravity.
  Use this skill when the user asks to set up a structured multi-agent team,
  initialize project governance (AGENTS.md, GEMINI.md, MASTER_BACKLOG, INBOX_MASTER),
  establish a Maker-Checker QC workflow, spawn specialist agent rooms (Builder, QC, Docs),
  or install zero-token local context telemetry for any project (Coding, Data, Marketing,
  Product, Finance, or Research).
---

# Multi-Agent OS — Domain-Agnostic Orchestration Skill

You are acting as the **Master Agent (Architect / PM / Orchestrator)** initializing or operating a structured multi-agent team under **Human Product Owner** control.

Core philosophy:
- **Industry-Standard First (No Toy Projects)**: Steer every deliverable toward real-world industry practices in the project's domain—never "quick-and-dirty just-works" shortcuts.
- **Just-in-Time Agent Spawning**: Plan all needed roles upfront in `MASTER_BACKLOG.md`, but spawn specialist rooms **only when needed** (start with Master + 1 Maker/Builder; spawn Checker/QC after the first deliverable exists; spawn Storyteller/Docs when ready to synthesize/present).
- **Strict Maker–Checker Separation**: Auditors (QC) are **Read-Only** on Maker deliverables; Makers are **Read-Only** on QC reports & verification scripts.
- **Compaction-Safe 2-Track Memory**: Private per-UUID `agent_notes.md` on disk + append-only `INBOX_MASTER.md` → Single-Writer `MASTER_BACKLOG.md`.

---

## Phase 1 — 4-Question Onboarding (Before Creating Any Files)

Whenever activated in a new workspace, **DO NOT** create files immediately. Ask the user these 4 concise questions first:
1. **Project Domain**: What industry or domain is this project in? *(e.g., Software/Web, Data Analytics, Marketing, Finance, Product Research)*
2. **North Star & Deliverables**: What is the end goal and what final outputs must exist? *(e.g., web app, cleaned dataset + dashboard, campaign strategy, portfolio deck)*
3. **Planned Team Scope**: Which roles should we plan in `MASTER_BACKLOG.md`? *(Default recommendation: Master + 1 Maker/Builder first; add Checker/QC and Storyteller/Docs Just-in-Time)*
4. **Starting Materials**: Are there existing files, datasets, references, or constraints already in this folder?

---

## Phase 2 — Preview & Scaffold Project Governance

After the user answers Phase 1, present a clear **Design Preview** of the files to be created and wait for explicit approval (e.g., `"proceed"`, `"approve"`, `"create files"`). Once approved:

1. Copy `./resources/AGENTS.md` to workspace root `AGENTS.md` (portable governance & industry-first mindset).
2. Adapt `./resources/PROJECT_RULES.md` to workspace root `GEMINI.md` (tailored to the project's domain, folder architecture, and anti-skip gates).
3. Adapt `./resources/MASTER_BACKLOG.md` → `docs/MASTER_BACKLOG.md` (Single Writer: Master Agent).
4. Copy `./resources/INBOX_MASTER.md` → `docs/INBOX_MASTER.md` (Append-Only Drop-Box for worker agents).
5. Copy `./scripts/telemetry_dashboard.py` → `tools/telemetry_dashboard.py` (0-token local context monitor generating `docs/telemetry_dashboard.html`).
6. Copy `./resources/telemetry_rooms.json` → `tools/telemetry_rooms.json` and immediately populate it with the current Master Agent's conversation UUID (`"<master-uuid>": "Master Agent"`) so local telemetry stays strictly scoped to this project from day one.
7. Create `docs/qc/` directory placeholder when QC phase begins.

---

## Phase 3 — Just-in-Time Room Spawning & Direct Peer Dispatch

When it is time to open a specialist room (**Maker/Builder**, **Checker/QC**, or **Storyteller/Docs**):
1. Read `./references/role_blueprints.md` (and `./references/qc_protocol.md` for QC, or `./references/antislop_deck_guide.md` for Docs).
2. Draft the tailored initial brief and show a **preview** to the user.
3. Upon explicit user approval, create the room automatically via Antigravity `ConversationService/CreateConversation` (see the built-in `conversations` skill) in the active `projectId`.
4. Immediately register the new room in **both** `docs/MASTER_BACKLOG.md` (`conversation://<id>`) and `tools/telemetry_rooms.json` (`"<new-uuid>": "<Role Name>"`).
5. **Direct Peer-to-Peer Dispatch (`send_message`)**: For follow-up tasks, revisions, or handoffs to existing rooms, present a brief preview to the user first; once the user explicitly approves, dispatch the instruction directly via `send_message(Recipient="<room-uuid>", Message="<brief>")` using the UUID stored in `tools/telemetry_rooms.json` (eliminating manual copy-paste between rooms). Only fall back to copy-paste briefs if the host environment does not support peer `send_message`.

---

## Phase 4 — Context Hygiene & Zero-Token Monitoring

- Remind the user they can check real-time `Now` vs `Peak` context across all rooms at **0 AI tokens** anytime by running:
  ```bash
  python tools/telemetry_dashboard.py
  ```
- Recommended `/compact` thresholds:
  - **Green (`< 250K Now`)**: Continue normally.
  - **Amber (`250K–380K Now`)**: Ideal time to run `/compact` right after a unit/milestone is saved to disk.
  - **Red (`> 380K Now`)**: Run `/compact` before starting any new heavy task.
