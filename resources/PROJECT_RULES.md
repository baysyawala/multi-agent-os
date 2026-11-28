# Aturan Proyek — <NAMA PROYEK>

Aturan ini berlaku otomatis untuk **setiap percakapan** di workspace ini.

## 1. Kompas Proyek (*North Star*)
- **Domain / Bidang**: `<Software / Data / Marketing / Finance / Riset / Produk>`
- **Tujuan Akhir**: `<Jelaskan hasil akhir konkret yang ingin dicapai>`
- **Standar Industri Acuan**: `<Framework / metodologi industri yang wajib dipatuhi>`

## 2. Gaya Kerja & Gerbang Anti-Skip
- Patuhi seluruh aturan di `AGENTS.md` (Bahasa Indonesia natural, *Critical Sparring Partner*, Standar Industri Nyata, *Back to Basic*, Preview sebelum eksekusi, & `agent_notes.md`).
- **Bertahap (*Step-by-Step*)**: Dilarang langsung membuat output final utuh sebelum melalui tahap eksplorasi, pemetaan, uji skala kecil, dan *spot-check* mandiri oleh user.
- **Verifikasi Nyata**: Jangan pernah berasumsi terhadap isi file, data, atau sumber eksternal tanpa memverifikasinya terlebih dahulu.

## 3. Arsitektur Folder Proyek
- `docs/MASTER_BACKLOG.md` — Buku induk rencana, progres, & *Story Log* (**Single Writer: Master Agent**).
- `docs/INBOX_MASTER.md` — Drop-Box lintas agent (**Append-Only** tanpa membaca isinya).
- `docs/qc/` — Laporan audit & checklist per unit kerja (**Owner: QC Agent**, anti-file duplikat saat Re-Audit).
- `tests/` *(jika proyek teknis/data)* — Skrip verifikasi/regression otomatis (**Owner: QC Agent**, Builder hanya *Run Only*).
- `tools/telemetry_dashboard.py` — Skrip lokal 0-token untuk memantau konteks `Now` vs `Peak` → output ke `docs/telemetry_dashboard.html`.

## 4. Protokol Jalur Global & Master Agent (Multi-Agent Workspace)
- **Catatan Lintas-Agent (Untuk Master Agent)**: Jika user meminta mencatat ide lintas-unit, *roadmap*, atau bahan dokumentasi akhir, **WAJIB** langsung *append* 1 baris (`Append: true`, **TANPA membaca isinya**) ke `docs/INBOX_MASTER.md` dengan format `- [YYYY-MM-DD | Unit/Konteks] Isi catatan`.
- **Single Writer**: Hanya **Master Agent** yang mengelola & mengedit `docs/MASTER_BACKLOG.md`. Agent pekerja tidak perlu membacanya otomatis demi menjaga *context hygiene*.
- **Batas *Maker–Checker***:
  - **QC Agent**: Read-Only terhadap file produksi Builder (dilarang mengedit langsung).
  - **Builder Agent**: Dilarang mengedit laporan `docs/qc/` maupun skrip uji `tests/` milik QC Agent.
