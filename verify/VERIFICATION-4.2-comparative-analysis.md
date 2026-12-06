# Verifikasi Klaim Skripsi: Analisis Komparatif Agregat Metrik RAGAS

## Klaim yang Diverifikasi

> 4.2 Hasil Pengujian Kuantitatif Metrik RAGAS (Tabel 4.3)
>
> | Metrik Evaluasi | RAG Konvensional (Baseline) | Self-Correcting Agent (Usulan) | Selisih Skor | Persentase Peningkatan |
> |-----------------|----------------------------|--------------------------------|--------------|------------------------|
> | Faithfulness | 0.7041 | 0.8507 | +0.1466 | +20.82% |
> | Answer Relevancy | 0.6684 | 0.8680 | +0.1996 | +29.86% |
> | Context Precision | 0.3333 | 0.6504 | +0.3171 | +95.14% |
> | Context Recall | 0.6667 | 0.8889 | +0.2222 | +33.33% |
>
> Loncatan performa yang paling signifikan dan dramatis terjadi pada dimensi Context Precision dengan peningkatan memecahkan rekor sebesar 95,14%.

---

## Sub-Klaim & Status Verifikasi

| # | Sub-Klaim | Bukti | Status |
|---|-----------|-------|--------|
| 1 | Baseline Faithfulness: 0.7041 | `results_FINAL.json` | **BENAR** |
| 2 | Baseline Answer Relevancy: 0.6684 | `results_FINAL.json` | **BENAR** |
| 3 | Baseline Context Precision: 0.3333 | `results_FINAL.json` | **BENAR** |
| 4 | Baseline Context Recall: 0.6667 | `results_FINAL.json` | **BENAR** |
| 5 | Agentic Faithfulness: 0.8507 | `results_FINAL.json` | **BENAR** |
| 6 | Agentic Answer Relevancy: 0.8680 | `results_FINAL.json` | **BENAR** |
| 7 | Agentic Context Precision: 0.6504 | `results_FINAL.json` | **BENAR** |
| 8 | Agentic Context Recall: 0.8889 | `results_FINAL.json` | **BENAR** |
| 9 | Faithfulness +20.82% | `results_FINAL.json` | **BENAR** |
| 10 | Answer Relevancy +29.86% | `results_FINAL.json` | **BENAR** |
| 11 | Context Precision +95.14% | `results_FINAL.json` | **BENAR** |
| 12 | Context Recall +33.33% | `results_FINAL.json` | **BENAR** |

---

## Bukti Detail

### 1. Verifikasi Angka

**File:** `data/results/results_FINAL.json`

```
Metrik               Baseline     Agentic      Selisih      Peningkatan
---------------------------------------------------------------------
Faithfulness         0.7041       0.8507       +0.1466      +20.82%
Answer Relevancy     0.6684       0.8680       +0.1996      +29.86%
Context Precision    0.3333       0.6504       +0.3171      +95.14%
Context Recall       0.6667       0.8889       +0.2222      +33.33%
```

**Semua angka cocok 100%** dengan klaim skripsi.

### 2. Verifikasi Perhitungan Persentase

Rumus: `Δ_score = (Agentic - Baseline) / Baseline × 100%`

```
Faithfulness:      (0.8507 - 0.7041) / 0.7041 × 100 = 20.82% ✓
Answer Relevancy:  (0.8680 - 0.6684) / 0.6684 × 100 = 29.86% ✓
Context Precision: (0.6504 - 0.3333) / 0.3333 × 100 = 95.14% ✓
Context Recall:    (0.8889 - 0.6667) / 0.6667 × 100 = 33.33% ✓
```

**Semua perhitungan benar.**

### 3. Analisis Klaim "Memecahkan Rekor 95.14%"

Klaim: *"Loncatan performa yang paling signifikan dan dramatis terjadi pada dimensi Context Precision dengan peningkatan memecahkan rekor sebesar 95,14%."*

**Verifikasi:**
- Context Precision: 95.14% → **PENINGKATAN TERTINGGI** ✓
- Context Recall: 33.33%
- Answer Relevancy: 29.86%
- Faithfulness: 20.82%

**Klaim benar** — Context Precision memang memiliki peningkatan persentase tertinggi.

---

## Insight Tambahan

### Baseline Context Precision Rendah (0.3333)

Angka ini mengindikasikan bahwa hanya **1 dari 3 dokumen** yang diambil oleh baseline benar-benar relevan dengan query. Ini konsisten dengan temuan sebelumnya pada kueri KKN (idx 6) di mana konteks didominasi info mahasiswa asing.

### Agentic Context Precision Naik ke 0.6504

Peningkatan dari 0.3333 ke 0.6504 berarti sekarang **2 dari 3 dokumen** relevan. Ini menunjukkan mekanisme query reformulation dan iterative retrieval berhasil menyaring noise.

### Context Recall Sempurna pada Beberapa Kueri

Agentic Context Recall (0.8889) mendekati sempurna, menunjukkan agen hampir selalu berhasil mengambil semua dokumen yang dibutuhkan.

---

## Kesimpulan

Klaim pada Tabel 4.3 dan analisis komparatif **TERVERIFIKASI BENAR** seluruhnya.

- Semua angka skor → **BENAR**
- Semua selisih → **BENAR**
- Semua persentase → **BENAR**
- Klaim "memecahkan rekor 95.14%" → **BENAR** (peningkatan tertinggi)

---

## File Terkait

| File | Fungsi |
|------|--------|
| `data/results/results_FINAL.json` | Data hasil eksperimen (skor RAGAS) |
| `verify/04_chunk_statistics.py` | Script verifikasi statistik chunk |
| `verify/05_baseline_kkn.py` | Script verifikasi baseline KKN |
