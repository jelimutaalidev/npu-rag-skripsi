# Verifikasi Klaim Skripsi: Hasil Pengujian Kuantitatif Metrik RAGAS

## Klaim yang Diverifikasi

> 4.2 Hasil Pengujian Kuantitatif Metrik RAGAS
>
> Sebagai ilustrasi konkret sebelum menyajikan hasil pengujian secara kuantitatif, berikut ditampilkan satu contoh pasangan data uji yang digunakan (dari total 9 kueri evaluasi yang telah disusun pada Sub-bab 3.4):
>
> | Kueri | Ground Truth |
> |-------|--------------|
> | Berapa batas nilai Indeks Prestasi Kumulatif (IPK) minimal yang harus dipertahankan oleh mahasiswa asing pemegang beasiswa agar izin belajarnya dapat diperpanjang? | Batas nilai Indeks Prestasi Kumulatif (IPK) minimal yang harus dipertahankan adalah 2,85. |
>
> Pengujian kuantitatif dilakukan untuk mengukur dan membandingkan performa antara sistem Retrieval-Augmented Generation (RAG) konvensional dengan sistem Self-Correcting Agent yang diusulkan. Pengujian dieksekusi menggunakan 9 (sembilan) kueri akademik yang merepresentasikan tiga tingkat kompleksitas penalaran (single-hop, multi-hop intra-section, dan multi-hop cross-section). Evaluasi dilakukan secara otomatis menggunakan kerangka RAGAS dengan Large Language Model (LLM) sebagai evaluator (LLM Judge).
>
> Kinerja masing-masing arsitektur diukur berdasarkan 4 (empat) metrik utama: Faithfulness, Answer Relevancy, Context Precision, dan Context Recall.

---

## Sub-Klaim & Status Verifikasi

| # | Sub-Klaim | Bukti | Status |
|---|-----------|-------|--------|
| 1 | 9 kueri evaluasi | `data/eval/eval_questions.jsonl` — 9 baris | **BENAR** |
| 2 | Contoh kueri IPK & ground truth 2.85 | Baris 2 eval_questions.jsonl | **BENAR** |
| 3 | 3 tingkat kompleksitas (S1/S2/S3) | Kategori: S1={0,1,2}, S2={3,4,5}, S3={6,7,8} | **BENAR** |
| 4 | 4 metrik utama RAGAS | `results_FINAL.json` — 5 metrik (termasuk Answer Correctness) | **SEBAGIAN** |

---

## Bukti Detail

### 1. 9 Kueri Evaluasi

**File:** `data/eval/eval_questions.jsonl`

```
Baris 1: S1 - Divisi CDU (kurikulum 5 tahun)
Baris 2: S1 - IPK min 2,85 mahasiswa asing
Baris 3: S1 - 3 tipe kelas perkuliahan
Baris 4: S2 - Cuti akademik maksimal
Baris 5: S2 - Grade lulus + target 4 LO
Baris 6: S2 - 8 sertifikat + 6 kegiatan ilmiah
Baris 7: S3 - KKN: birokrasi lokal vs asing
Baris 8: S3 - Alih jenjang D3→S1 + SCP
Baris 9: S3 - SKS min + Skripsi Internasional
```

**Total: 9 kueri** — **BENAR**

### 2. Contoh Kueri IPK & Ground Truth 2.85

**File:** `data/eval/eval_questions.jsonl:2`

```json
{
  "question": "Berapa batas nilai Indeks Prestasi Kumulatif (IPK) minimal yang harus dipertahankan oleh mahasiswa asing pemegang beasiswa agar izin belajarnya dapat diperpanjang?",
  "ground_truth": "IPK minimal 2,85.",
  "category": "S1"
}
```

**Verifikasi:** Kueri dan ground truth **BENAR** sesuai klaim skripsi.

### 3. 3 Tingkat Kompleksitas (S1/S2/S3)

**File:** `data/eval/eval_questions.jsonl`

| Kategori | Deskripsi | Idx | Jumlah |
|----------|-----------|-----|--------|
| S1 | Single-hop | 0, 1, 2 | 3 |
| S2 | Multi-hop intra-section | 3, 4, 5 | 3 |
| S3 | Multi-hop cross-section | 6, 7, 8 | 3 |

**Total: 3 kategori × 3 kueri = 9 kueri** — **BENAR**

### 4. Metrik RAGAS

**File:** `data/results/results_FINAL.json`

**Klaim skripsi:** 4 metrik (Faithfulness, Answer Relevancy, Context Precision, Context Recall)

**Aktual:** 5 metrik

```json
{
  "ragas_metrics": [
    "faithfulness",
    "answer_relevancy",
    "context_precision",
    "context_recall",
    "answer_correctness"
  ]
}
```

**Catatan:** Skripsi menyebut 4 metrik utama, tapi hasil eksperimen menyertakan **5 metrik** (termasuk Answer Correctness). Ini bukan kesalahan, tapi perlu konsistensi — Answer Correctness mungkin tidak disebut sebagai "metrik utama" tapi tetap diukur.

---

## Hasil Pengujian (Data Aktual)

### Baseline (RAG Konvensional)

| Metrik | Skor |
|--------|------|
| Faithfulness | 0.7041 |
| Answer Relevancy | 0.6684 |
| Context Precision | 0.3333 |
| Context Recall | 0.6667 |
| Answer Correctness | 0.6667 |

### Self-Correcting Agent

| Metrik | Skor |
|--------|------|
| Faithfulness | 0.8507 |
| Answer Relevancy | 0.868 |
| Context Precision | 0.6504 |
| Context Recall | 0.8889 |
| Answer Correctness | 0.774 |

### Peningkatan (Agentic vs Baseline)

| Metrik | Peningkatan |
|--------|-------------|
| Faithfulness | +20.8% |
| Answer Relevancy | +30.0% |
| Context Precision | +95.1% |
| Context Recall | +33.3% |
| Answer Correctness | +16.1% |

---

## Kesimpulan

Klaim pada Sub-bab 4.2 **TERVERIFIKASI BENAR** dengan catatan:

- 9 kueri evaluasi → **BENAR**
- Contoh kueri & ground truth → **BENAR**
- 3 tingkat kompleksitas → **BENAR**
- 4 metrik utama → **SEBAGIAN** — aktual ada 5 metrik (termasuk Answer Correctness)

**Rekomendasi:** Pastikan konsistensi antara klaim "4 metrik utama" dengan data aktual yang menunjukkan 5 metrik. Jawab bahwa Answer Correctness diukur tapi tidak termasuk dalam "4 metrik utama" yang dibahas, atau tambahkan sebagai metrik ke-5.

---

## File Terkait

| File | Fungsi |
|------|--------|
| `data/eval/eval_questions.jsonl` | Dataset 9 kueri evaluasi |
| `data/results/results_FINAL.json` | Hasil eksperimen (skor RAGAS) |
| `AGENTS.md:24-26` | Konfigurasi eval dataset |
