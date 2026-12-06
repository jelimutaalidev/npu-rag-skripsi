# Verifikasi Klaim Skripsi: Analisis Metrik Answer Relevancy dan Pola Penalaran Agen

## Klaim yang Diverifikasi

> 4.4.2 Analisis Metrik Answer Relevancy dan Pola Penalaran Agen
>
> Metrik Answer Relevancy mengevaluasi seberapa langsung dan relevan jawaban sistem terhadap intensi pertanyaan pengguna. Kinerja sistem yang diusulkan pada metrik ini meningkat sebesar 29,86% (dari 0,6684 menjadi 0,8680) peningkatan tertinggi kedua setelah Context Precision. Besarnya lonjakan ini konsisten dengan pola pada Faithfulness: kueri yang membutuhkan penggabungan beberapa fakta (S2, S3) menunjukkan perbaikan lebih besar dibanding kueri faktual sederhana (S1), yang skornya sudah mendekati sempurna pada kedua sistem sejak awal.

---

## Sub-Klaim & Status Verifikasi

| # | Sub-Klaim | Status |
|---|-----------|--------|
| 1 | Overall: +29.86% (0,6684→0,8680) | **BENAR** |
| 2 | Peningkatan tertinggi kedua setelah Context Precision | **SALAH** |
| 3 | S2, S3 perbaikan lebih besar dari S1 | **SALAH** (S3 menurun) |
| 4 | S1 skor mendekati sempurna pada kedua sistem | **SALAH** |

---

## Bukti Detail

### 1. Overall Answer Relevancy — BENAR

**File:** `data/results/results_FINAL.json`

```
Baseline:  0.6684
Agentic:   0.8680
Peningkatan: +29.86%
```

**Status:** **BENAR** — Angka persis.

---

### 2. Ranking Peningkatan Metrik — SALAH

**Klaim Skripsi:** "peningkatan tertinggi kedua setelah Context Precision"

**Data Aktual (5 metrik):**

```
Rank  Metrik                Baseline  Agentic  Peningkatan
 1    Context Precision     0.3333    0.6504   +95.14%
 2    Context Recall        0.6667    0.8889   +33.33%
 3    Answer Relevancy      0.6684    0.8680   +29.86%  <--- KLAIM BILANG #2
 4    Faithfulness          0.7041    0.8507   +20.82%
 5    Answer Correctness    0.6667    0.7740   +16.09%
```

**Status:** **SALAH** — Answer Relevancy adalah peringkat **3**, bukan 2. Context Recall (+33.33%) lebih tinggi dari Answer Relevancy (+29.86%).

**Rekomendasi:** Ganti "peningkatan tertinggi kedua" menjadi "peningkatan ketiga" atau hapus klaim peringkat.

---

### 3. Per Kategori: S2, S3 > S1 — SALAH

**Klaim Skripsi:** "kueri yang membutuhkan penggabungan beberapa fakta (S2, S3) menunjukkan perbaikan lebih besar dibanding kueri faktual sederhana (S1)"

**Data Aktual:**

```
Kategori  Baseline  Agentic  Peningkatan
S1        0.5994    0.9227   +53.95%
S2        0.5260    0.8860   +68.44%    > S1? BENAR
S3        0.8798    0.7953   -9.60%     > S1? SALAH
```

**Detail S3 per soal:**

```
idx  Baseline  Agentic   Selisih
 6   0.9347    0.8056    -0.1291  (MENURUN)
 7   0.7936    0.8417    +0.0481  (MENAIK)
 8   0.9110    0.7387    -0.1723  (MENURUN)
```

**Status:** **SALAH** — S3 justru **menurun** rata-rata -9.60%. Dari 3 soal S3, 2 soal menurun (idx=6, idx=8), hanya 1 soal naik (idx=7).

**Kemungkinan penyebab:**
- Baseline S3 sudah sangat tinggi (0.8798) → ceiling effect
- Agentic menghasilkan jawaban lebih lengkap tapi kurang fokus pada inti pertanyaan

---

### 4. S1 "mendekati sempurna pada kedua sistem" — SALAH

**Klaim Skripsi:** "yang skornya sudah mendekati sempurna pada kedua sistem sejak awal"

**Data Aktual:**

```
S1 Baseline avg: 0.5994  (>= 0.8? TIDAK)
S1 Agentic avg:  0.9227  (>= 0.8? YA)
```

**Detail per soal S1:**

```
idx  Baseline  Agentic
 0   0.4738    0.9891   (baseline TIDAK sempurna)
 1   0.7503    0.9384   (baseline TIDAK sempurna)
 2   0.5740    0.8406   (baseline TIDAK sempurna)
```

**Status:** **SALAH** — S1 baseline rata-rata hanya 0.5994, jauh dari "mendekati sempurna". Hanya S1 agentic yang mendekati sempurna (0.9227).

**Rekomendasi:** Ganti "kedua sistem" menjadi "sistem agentic" atau hapus klaim ini.

---

## Ringkasan Status

| Sub-Klaim | Status | Catatan |
|-----------|--------|---------|
| Overall +29.86% | **BENAR** | Angka persis |
| Peningkatan tertinggi kedua | **SALAH** | Peringkat 3, bukan 2 |
| S2, S3 > S1 | **SALAH** | S3 menurun -9.60% |
| S1 mendekati sempurna kedua sistem | **SALAH** | Baseline hanya 0.5994 |

**Total: 1 BENAR, 3 SALAH**

---

## File Terkait

| File | Fungsi |
|------|--------|
| `data/results/results_FINAL.json` | Data hasil eksperimen |
| `verify\_check_442.py` | Script verifikasi |
| `verify/VERIFICATION-4.2-comparative-analysis.md` | Verifikasi peringkat metrik |
