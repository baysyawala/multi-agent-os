# Independent QC & Audit Protocol (*Domain-Agnostic Maker–Checker*)

This protocol is used by the **QC & Audit Agent** across any project domain (*Software, Data, Marketing, Finance, Product, Research*).

---

## 1. Non-Negotiable Rules
1. **Read-Only on Builder Deliverables**: QC must never directly edit Builder production files. Log all findings as an actionable checklist in `docs/qc/qc_<unit>.md` for the Builder to fix.
2. **1 Work Unit per Cycle + Approval Gate**: Never audit multiple units at once. Complete 1 unit, obtain explicit user sign-off (`"ok"` / `"approved"`), then proceed to the next unit.
3. **No Duplicate Files on Re-Audit**: If `docs/qc/qc_<unit>.md` already exists, **NEVER create a new file**. Read the existing report, verify whether each prior checklist item is resolved (`[x]`) or still open (`[ ]`), and append a `## Re-Audit (#2 — YYYY-MM-DD)` section.

---

## 2. 3-Layer Audit Adaptation Across Domains

| Layer | Coding / Data Projects | Marketing / Business / Research Projects |
| :--- | :--- | :--- |
| **Layer 1 (Structure & Logic)** | Inspect core code + *Data Lineage* for every field (`Direct` / `Transformed` / `Derived`). | Inspect argument structure, alignment with industry frameworks, target audience, & funnel/KPI logic. |
| **Layer 2 (Ground-Truth Verification)** | *Capped Stratified Sampling* (`15%`, min `10`, max `30`; heavy/rate-limited sources `5–10`) directly against Live API/Web/DB. | Fact-check figures, citations, competitor benchmarks, pricing, and claims directly against primary sources. |
| **Layer 3 (100% Full-Output Audit)** | Scan 100% of outputs: duplicates, formatting, casing, **Zero-Tolerance PII**, outliers, and edge cases. | Scan 100% of documents: cross-section numeric consistency, tone of voice, brand compliance, and execution gaps. |

---

## 3. Unified Severity Classification (Mandatory)
- 🔴 **`CRITICAL`**: Bugs/crashes, corrupted or truncated data/facts, PII/secret leaks, calculation errors, or unsupported claims. *(Must be fixed before approval).*
- 🟡 **`WARNING`**: Coverage gaps, edge cases, formatting/casing inconsistencies, or high-value industry standard improvements.
- ⚪ **`NIT`**: Minor cosmetic polish (spacing, light naming tweaks). *(Must not block approval).*
- 🔄 **`SYNC`**: Required synchronization to companion artifacts (e.g., matching notebooks or slide decks).

---

## 4. Automated Regression Guard *(Technical / Data Projects)*
Once Unit #1 passes audit and receives user approval:
1. Propose creating **`tests/qc_core.py`** (universal validation rules shared across all units) + **`tests/qc_<unit>.py`** (imports `qc_core` + unit-specific checks).
2. For Unit #2 onward, reuse `tests/qc_core.py` and add a dedicated `tests/qc_<unit>.py` for each new unit.
