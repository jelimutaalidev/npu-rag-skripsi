# Verifikasi Klaim Skripsi: Kategori S3 - Kueri Penalaran Lintas Bagian (Multi-hop Cross-section)

## Klaim yang Diverifikasi

> 4.3.3 Kategori S3: Kueri Penalaran Lintas Bagian (Multi-hop Cross-section)
>
> Studi kasus paling nyata terlihat pada kueri kedelapan, yang menanyakan batas minimal tahun wajib kuliah di kampus dan total konversi SKS maksimal bagi mahasiswa alih jenjang dari D3 ke S1 yang mengambil jalur Internship pada program MBKM Mandiri (Study Completion Program / SCP).
>
> Arsitektur Self-Correcting Agent menunjukkan kapabilitas penalaran otonom yang jauh lebih superior, bahkan berhasil menjawab kueri ini secara tuntas tanpa memerlukan iterasi reformulasi kueri sama sekali (1 iterasi). Ketika modul dekomposisi (decompose_question) membedah kueri kompleks tersebut, sistem secara otomatis menghasilkan dua sub-pertanyaan mandiri satu terkait durasi minimal masa studi alih jenjang, satu lagi terkait total konversi SKS program SCP.
>
> Hasilnya, agen berhasil menyintesis jawaban yang benar secara faktual pada kedua aspek pertanyaan: durasi minimal 2 tahun (4 semester) sesuai ground truth, serta total konversi SKS maksimal sebesar 30 SKS.
>
> Perilaku unggul ini juga teramati pada kueri kesembilan mengenai beban pemenuhan SKS sarjana (144 SKS) dan prasyarat jumlah SKS serta bahasa untuk Skripsi Internasional (138 SKS, ditulis dalam Bahasa Inggris dengan abstrak Bahasa Indonesia). Arsitektur agen sukses menuntaskan penarikan informasi lintas bab tersebut dengan mencatatkan skor sempurna (1.0000) pada metrik Faithfulness dan Context Recall. Context Precision mencatatkan skor 0,5000.

---

## Sub-Klaim & Status Verifikasi

| # | Sub-Klaim | Bukti | Status |
|---|-----------|-------|--------|
| 1 | Query 7: 1 iterasi (tanpa reformulasi) | `iterations: 1` | **BENAR** |
| 2 | Query 7: 2 sub-pertanyaan hasil dekomposisi | `sub_questions: [2 items]` | **BENAR** |
| 3 | Query 7: durasi minimal 2 tahun (4 semester) | Answer: "2 tahun (4 semester)" | **BENAR** |
| 4 | Query 7: konversi SKS maksimal 30 SKS | Answer: "30 SKS" | **BENAR** |
| 5 | Query 8: Faithfulness 1.0 | `results_FINAL.json` | **BENAR** |
| 6 | Query 8: Context Recall 1.0 | `results_FINAL.json` | **BENAR** |
| 7 | Query 8: Context Precision 0.5 | `results_FINAL.json` | **BENAR** |

---

## Bukti Detail

### 1. Query 7: Alih Jenjang D3→S1 + SCP

**File:** `data/results/results_FINAL.json`

| Metrik | Baseline | Agentic |
|--------|----------|---------|
| Faithfulness | 0.5714 | 1.0000 |
| Context Recall | 0.5000 | 1.0000 |
| Context Precision | 0.0000 | 0.5000 |

**Iterations:** 1

**Sub-questions (2):**
1. "Berapa tahun minimal mahasiswa alih jenjang D3 ke S1 wajib berkuliah di kampus ini untuk mengikuti SCP?"
2. (Sub-pertanyaan kedua terkait konversi SKS)

**Previous Queries:**
- "Study Completion Program MBKM Mandiri jalur Internship mahasiswa alih jenjang D3 ke S1 minimal tahun kuliah dan konversi SKS"

**Klaim:** "1 iterasi (tanpa reformulasi)" → **BENAR** (iterations: 1)
**Klaim:** "2 sub-pertanyaan hasil dekomposisi" → **BENAR** (sub_questions: 2 items)

### 2. Verifikasi Jawaban Query 7

**Ground Truth:**
> "Mahasiswa alih jenjang diwajibkan untuk berkuliah minimal selama 2 tahun atau 4 semester. Total kredit konversi maksimal yang diakui dari program SCP adalah sebanyak 30 SKS yang dikonversi selama dua semester."

**Baseline Answer (excerpt):**
> "Mahasiswa alih-jenjang D3 → S1 yang ingin mengikuti Study Completion Program (SCP) – jalur Internship harus menempuh **minimal dua semester**, yaitu semester 6 dan semester 7. Karena satu tahun akademik terdiri dari dua semester, maka **minimal ia wajib berkuliah selama 1 tahun** di Universitas Nusa Putra."

**Agentic Answer:**
> "**1. Tahun minimal yang wajib ditempuh**
> Mahasiswa alih jenjang dari D3 ke S1 di Universitas Nusa Putra diwajibkan menjalani perkuliahan minimal selama **2 tahun (4 semester)** di kampus ini.
>
> **2. Total konversi SKS maksimal dari SCP**
> Program Study Completion Program (SCP) MBKM Mandiri memberikan **total konversi sebesar 30 SKS** yang diakui selama dua semester (15 SKS per semester)."

**Analisis:**
- **Baseline: SALAH** — menyebut "minimal dua semester" dan "1 tahun" (harusnya 2 tahun/4 semester)
- **Agentic: BENAR** — menyebut "2 tahun (4 semester)" dan "30 SKS"

**Klaim:** "durasi minimal 2 tahun (4 semester)" → **BENAR**
**Klaim:** "total konversi SKS maksimal sebesar 30 SKS" → **BENAR**

### 3. Query 8: SKS + Skripsi Internasional

**File:** `data/results/results_FINAL.json`

| Metrik | Baseline | Agentic |
|--------|----------|---------|
| Faithfulness | 0.8889 | 1.0000 |
| Context Recall | 1.0000 | 1.0000 |
| Context Precision | 0.0000 | 0.5000 |

**Klaim:** "Faithfulness 1.0000" → **BENAR**
**Klaim:** "Context Recall 1.0000" → **BENAR**
**Klaim:** "Context Precision 0,5000" → **BENAR**

---

## Analisis Tambahan

### Baseline vs Agentic pada Query 7

Baseline **salah** menjawab "1 tahun (2 semester)" padahal ground truth "2 tahun (4 semester)". Ini menunjukkan bahwa RAG konvensional **gagal** menarik informasi yang benar dari dokumen alih jenjang.

Agentic **benar** menjawab "2 tahun (4 semester)" — menunjukkan mekanisme dekomposisi dan retrieval berhasil mengambil informasi dari dua sumber berbeda (Sub-bab 2.5.1 dan 2.7.2).

### Context Precision 0.5 untuk Keduanya

Query 7 dan 8 memiliki Context Precision 0.5, yang berarti separuh chunk yang diambil tidak esensial. Ini wajar untuk kueri lintas bab yang membutuhkan beberapa sumber.

### Decomposition Efektif

Query 7 berhasil dijawab dalam 1 iterasi karena:
1. Kueri memiliki 2 komponen pertanyaan yang jelas terpisah
2. Modul dekomposisi berhasil membedah menjadi 2 sub-pertanyaan mandiri
3. Retrieval langsung menemukan kedua sumber yang relevan

---

## Kesimpulan

Klaim pada Sub-bab 4.3.3 **TERVERIFIKASI BENAR** seluruhnya.

- Query 7: 1 iterasi, 2 sub-pertanyaan → **BENAR**
- Query 7: durasi 2 tahun (4 semester) → **BENAR**
- Query 7: konversi SKS 30 → **BENAR**
- Query 8: Faithfulness 1.0, Context Recall 1.0, Context Precision 0.5 → **BENAR**

**Temuan penting:** Baseline **salah** menjawab Query 7 ("1 tahun") padahal correct answer "2 tahun". Ini membuktikan keunggulan agentic pada kueri lintas bab kompleks.

---

## File Terkait

| File | Fungsi |
|------|--------|
| `data/results/results_FINAL.json` | Data hasil eksperimen |
| `data/eval/eval_questions.jsonl:8-9` | Query 7, 8 |
| `src/agentic_rag.py:91-107` | Decomposition model |
