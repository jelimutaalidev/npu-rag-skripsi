# Temuan: Baseline Gagal vs Agentic Berhasil pada Query Custom "Syarat Sidang"

> **Konteks:** Query bebas (free-form) lewat demo frontend — BUKAN bagian dari 9 soal eval.
> **Tanggal:** 2026-08-05
> **Tujuan dokumen:** Catatan analisis + insight untuk dijelaskan kepada dosen penguji.

---

## 1. Query & Hasil

**Query (custom):** `apa syarat mahasiswa ikut sidang?`

| Pipeline | Hasil |
|---|---|
| **Baseline (Conventional RAG)** | ❌ *"Saya tidak menemukan informasi tersebut dalam dokumen."* |
| **Agentic RAG (Self-Correcting)** | ✅ Jawaban lengkap: 144 SKS (Sarjana), 54 SKS (Magister), 138 SKS (kelas internasional), bimbingan min. 8x, persetujuan proposal, 8 sertifikat kompetensi, sidang di depan dewan penguji. |

**Ini kasus ideal:** demo menunjukkan agentic mengungguli baseline secara jelas pada pertanyaan yang tidak dipersiapkan sebelumnya.

---

## 2. Mengapa Baseline Gagal (Root Cause)

Baseline = **single-pass retrieval**: query mentah → retriever k=3 → LLM jawab dari 3 chunk itu saja.

Retrieval query `apa syarat mahasiswa ikut sidang?` mengembalikan (k=3):

| Rank | Chunk | Relevansi |
|---|---|---|
| [0] | 3.2.1 PERATURAN BAGI MAHASISWA ASING | ✗ (syarat WNA jadi mahasiswa, bukan syarat sidang) |
| [1] | 2.9.2.5 SIDANG SKRIPSI DAN TESIS | ◐ relevan tapi **deskriptif — TIDAK ada angka syarat** |
| [2] | 3.8 UNSUR ORGANISASI MAHASISWA | ✗ (syarat ketua UKM) |

**Poin kunci:** chunk 2.9.2.5 (len 1040) hanya menjelaskan "sidang adalah tahap akhir, mempertahankan di depan dewan penguji" — **tidak memuat syarat kuantitatif**. Seluruh syarat angka tercecer di section lain:

| Syarat | Lokasi chunk |
|---|---|
| 144 SKS (Sarjana) / 54 SKS (Magister) | 2.11 GRADUATION KELULUSAN |
| 138 SKS (kelas internasional) + abstrak Bahasa Indonesia | 3.9 INTERNATIONAL THESIS |
| Bimbingan min. 8x | 2.9.1 GUIDANCE (BIMBINGAN SKRIPSI/TESIS) |
| 8 sertifikat kompetensi | 2.11.3 CERTIFICATE OF COMPANION DIPLOMA (SKPI) |
| Pertahanan di depan dewan penguji | 2.9.2.5 SIDANG SKRIPSI DAN TESIS |

Baseline hanya mengambil top-3 untuk **satu** query → tidak menyentuh satupun chunk syarat → LLM menjawab jujur "tidak ditemukan" (sesuai SYSTEM_PROMPT ketat `conventional_rag.py`).

---

## 3. Mengapa Agentic Berhasil

Agentic = **decompose → generate_query → retrieve → grade → rewrite_query** (loop, max 5).

1. **`decompose_question`** memecah pertanyaan menjadi sub-pertanyaan spesifik (SKS, bimbingan, sertifikat, dst).
2. **`generate_query` / `rewrite_query`** mereformulasi query menjadi lebih terarah → menjangkau chunk 2.11, 3.9, 2.9.1, 2.11.3 yang tersebar lintas-section.
3. **`grade_sub_questions`** menilai apakah sub-pertanyaan sudah terjawab; jika belum → **rewrite** dengan query baru.
4. Jawaban dirakit dari **5+ chunk berbeda** → lengkap & terverifikasi.

> Karena informasi tersebar antar-section, pertanyaan ini termasuk **S3 (multi-hop cross-section)** — persis tipe soal yang membedakan agentic dari baseline.

---

## 4. Verifikasi Keakuratan Jawaban Agentic

Semua klaim jawaban **ditelusuri & cocok persis** dengan isi chunk di ChromaDB (269 chunk):

- ✅ 144 SKS / 54 SKS → `2.11 GRADUATION`
- ✅ 138 SKS + abstrak Bahasa Indonesia → `3.9 INTERNATIONAL THESIS`
- ✅ "minimal terdapat delapan kali sesi bimbingan" → `2.9.1 GUIDANCE`
- ✅ 8 sertifikat kompetensi → `2.11.3 SKPI`
- ✅ Sidang di depan dewan penguji → `2.9.2.5`

**Kesimpulan: BUKAN hallucination.** Jawaban diformulasikan dari fakta eksplisit di dokumen.

---

## 5. Insight untuk Dosen Penguji (Poin Utama)

1. **Self-correction terbukti bekerja pada query di luar dataset eval** — bukan cuma "menghafal" 9 soal yang sudah dilatih/dievaluasi. Ini menjawab kritik umum: *"sistemnya cuma pandai di soal yang dipakai untuk evaluasi"*.
2. **Kasus ini menunjukkan batas baseline secara eksplisit:** pertanyaan yang butuh informasi tersebar lintas section TIDAK bisa dijawab 1-pass. Baseline tidak gagal karena LLM-nya jelek, tapi karena **retrieval-nya cuma sekali**.
3. **Rewrite loop adalah pembeda:** `found 0/2 → rewrite → generate_query` memungkinkan agentic mengejar chunk yang terlewat di iterasi pertama.
4. **Sifat non-deterministik LLM = kejujuran akademik:** hasil live bisa bervariasi antar run (temp=0 di Groq tidak menjamin deterministik). Evaluasi formal memakai rerata RAGAS + majority vote (idx 2, 6). Ini justru memperkuat metodologi.

---

## 6. Catatan & Kewaspadaan

- ⚠️ Query custom ini **TIDAK ada di `results_FINAL.json`** → server demo menjalankannya **live**, bukan replay. Artinya hasil **tidak dijamin identik** di run berikutnya.
- ⚠️ Jika ingin dipakai sebagai demo wajib/sidang yang dijamin repeatable, tambahkan pencocokan query custom ini ke mekanisme replay (`demo/replay.py`), atau jalankan 2-3x dan catat hasilnya di sini.
- Server demo: `demo/stream_server.py` (replay untuk 9 soal eval, live untuk selainnya).

---

## 7. Riwayat Verifikasi

| Langkah | Bukti |
|---|---|
| Retrieval baseline k=3 utk query tsb | [0] 3.2.1, [1] 2.9.2.5, [2] 3.8 — diinspeksi via retriever |
| Isi chunk 2.9.2.5 | deskriptif, tanpa angka syarat (len 1040) |
| Chunk 2.11 / 3.9 / 2.9.1 / 2.11.3 | memuat semua syarat kuantitatif yang dijawab agentic |
| Klaim "8 kali bimbingan" | teks persis: *"minimal terdapat delapan kali sesi bimbingan"* |
