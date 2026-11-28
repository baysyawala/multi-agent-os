# Master Backlog, Roadmap & Story Log — <NAMA PROYEK>

> **Pengelola Eksklusif (*Single Writer*)**: **Master Agent**.  
> **Fungsi Ganda**:
> 1. **Kompas Pengembangan & *Parking Lot*** lintas agent.
> 2. **Sumber Cerita (*Story Material*)** untuk **Storyteller / Docs Agent** saat menyusun dokumentasi akhir & presentasi.
>
> **Aturan Akses**: Agent pekerja **TIDAK perlu membaca file ini secara otomatis** demi menjaga *context hygiene*.

---

## 1. Arsitektur Tim Agent *(Just-in-Time Spawning)*

| Nama Resmi Agent | Peran Universal | Status Room | Fokus Utama & Batasan Akses |
| :--- | :--- | :---: | :--- |
| **Master Agent** | *Architect / PM* | ✅ Aktif | Single Writer `MASTER_BACKLOG.md`, olah `INBOX_MASTER.md`, spawn room via `CreateConversation`, jaga standar industri |
| **Builder Agent 1** | *Maker / Execution* | ⏳ Direncanakan | Eksekusi bertahap unit kerja utama · Dilarang edit `docs/qc/`, `tests/`, & `MASTER_BACKLOG.md` |
| **QC & Audit Agent** | *Checker (Read-Only)* | ⏳ Menunggu Output #1 | Audit independen + checklist di `docs/qc/` · Dilarang edit file produksi Builder |
| **Docs & Presentation Agent** | *Storyteller (Read-Only)* | ⏳ Menunggu Proyek Matang | Read-Only seluruh artefak → susun laporan akhir & deck Anti-Slop |

---

## 2. Peta Progres Unit Kerja / Deliverable

| # | Unit Kerja / Modul | Owner | Status Build | Status QC | Catatan / Bukti Output |
| :-: | :--- | :---: | :---: | :---: | :--- |
| 1 | `<Unit #1>` | Builder 1 | ⏳ Rencana | ⏳ Belum | — |

---

## 3. Daftar Reminder & *Parking Lot* (Dari `docs/INBOX_MASTER.md`)

| ID | Sumber | Topik / Ide | Dampak & Rencana Tindak Lanjut | Status |
| :---: | :---: | :--- | :--- | :---: |
| **REM-01** | — | *(Belum ada)* | — | — |

---

## 4. *Story & Learning Log* *(Bahan Presentasi Docs Agent)*
- *(Catat temuan anomali nyata, keputusan arsitektur, & lesson learned penting di sini)*

---

## 5. Log Sinkronisasi Master Agent
- **YYYY-MM-DD**: Inisialisasi workspace menggunakan `multi-agent-os`.
