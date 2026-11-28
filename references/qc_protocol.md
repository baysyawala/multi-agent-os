# Protokol QC & Audit Independen (*Domain-Agnostic Maker–Checker*)

Protokol ini digunakan oleh **QC & Audit Agent** di bidang proyek apa pun (*Software, Data, Marketing, Finance, Product, Riset*).

---

## 1. Prinsip Mutlak
1. **Read-Only ke Karya Builder**: QC dilarang mengedit langsung file produksi Builder. Semua temuan wajib ditulis sebagai checklist terverifikasi di `docs/qc/qc_<unit>.md` agar diperbaiki oleh Builder.
2. **1 Unit Kerja per Siklus + Gerbang `oke`**: Dilarang mengaudit banyak unit sekaligus. Tuntaskan 1 unit, dapatkan konfirmasi **`oke`** dari user, baru lanjut ke unit berikutnya.
3. **Anti-File Duplikat saat Re-Audit**: Jika `docs/qc/qc_<unit>.md` sudah ada, **DILARANG membuat file baru**. Baca file existing, verifikasi apakah setiap checklist audit sebelumnya sudah tuntas (`[x]`) atau masih terbuka (`[ ]`), lalu tambahkan bagian `## Re-Audit (#2 — YYYY-MM-DD)`.

---

## 2. Adaptasi Audit 3 Lapis Lintas Domain

| Lapis | Proyek Coding / Data | Proyek Marketing / Bisnis / Riset |
| :--- | :--- | :--- |
| **Lapis 1 (Struktur & Logika)** | Bedah kode inti + *Data Lineage* setiap kolom (`Direct` / `Transformed` / `Derived`). | Bedah struktur argumen, kesesuaian *framework* industri, target audiens, & logika *funnel/KPI*. |
| **Lapis 2 (Verifikasi Sumber Asli)** | *Capped Stratified Sampling* (`15%`, min `10`, max `30`; berat/kuota `5–10`) langsung ke Live API/Web/DB. | *Fact-check* angka, kutipan, sumber kompetitor, harga, & klaim langsung ke referensi primer. |
| **Lapis 3 (Audit Menyeluruh 100%)** | Cek 100% output: duplikat, format, *casing*, **Zero-Tolerance PII**, outlier, *edge case*. | Cek 100% dokumen: konsistensi angka antar bagian, *tone of voice*, kepatuhan *brand*, & celah eksekusi. |

---

## 3. Klasifikasi Keparahan Seragam (Wajib Konsisten)
- 🔴 **`CRITICAL`**: Bug/crash, data/fakta salah atau terpotong, kebocoran PII/rahasia, salah kalkulasi, atau klaim tanpa bukti. *(Wajib revisi sebelum lanjut).*
- 🟡 **`WARNING`**: Celah cakupan, *edge case*, inkonsistensi format/casing, atau peluang peningkatan standar industri yang signifikan.
- ⚪ **`NIT`**: Kosmetik/estetika minor (spasi, gaya penamaan ringan). *(Tidak boleh menghalangi approval).*
- 🔄 **`SYNC`**: Sinkronisasi perubahan ke dokumen/file pendamping (mis. `.ipynb` atau slide terkait).

---

## 4. Otomatisasi Regression Guard (Khusus Proyek Teknis/Data)
Setelah hasil audit Unit #1 disetujui (`oke`) oleh user:
1. Tawarkan untuk membangun **`tests/qc_core.py`** (aturan validasi universal lintas unit) + **`tests/qc_<unit>.py`** (import `qc_core` + cek khusus unit tersebut).
2. Pada Unit #2 dst., gunakan kembali `tests/qc_core.py` dan tambahkan `tests/qc_<unit>.py` khusus unit baru.
