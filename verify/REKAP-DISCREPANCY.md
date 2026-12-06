# REKAP DISCREPANCY — Verifikasi Klaim Skripsi

**Tanggal Verifikasi:** 3 Agustus 2026
**File Data:** `data/results/results_FINAL.json`
**Worktree:** `.worktrees/fix-grade-sub-questions`

---

## Ringkasan Eksekutif

| Section | Total Klaim | BENAR | SALAH | PERLU KLAUSULA |
|---------|-------------|-------|-------|----------------|
| 4.4.1 Faithfulness | 4 | 3 | 1 | 0 |
| 4.4.2 Answer Relevancy | 4 | 1 | 3 | 0 |
| 4.4.3 Context Precision | 3 | 2 | 1 | 0 |
| 4.4.4 Context Recall | 3 | 2 | 0 | 1 |
| **TOTAL** | **14** | **8** | **5** | **1** |

---

## DISCREPANCY #1 — S3 Faithfulness (Section 4.4.1)

**File:** `verify/VERIFICATION-4.4.1-faithfulness-analysis.md`

### Klaim Skripsi
> "...lonjakan dari 0,5344 menjadi 0,8284 (+55,03%)"

### Data Aktual
```
Baseline S3:  0.5344  (BENAR)
Agentic S3:   0.8083  (klaim: 0.8284)
Peningkatan:  +51.26% (klaim: +55.03%)
```

### Selisih
| Item | Klaim | Aktual | Selisih |
|------|-------|--------|---------|
| Agentic Faithfulness | 0.8284 | 0.8083 | **-0.0201** |
| Persentase | +55.03% | +51.26% | **-3.77%** |

### Status: ⚠️ SALAH
**Rekomendasi:** Ganti "0,8284 (+55,03%)" dengan "0,8083 (+51,26%)"

---

## DISCREPANCY #2 — Ranking Answer Relevancy (Section 4.4.2)

**File:** `verify/VERIFICATION-4.4.2-answer-relevancy.md`

### Klaim Skripsi
> "...peningkatan tertinggi kedua setelah Context Precision"

### Data Aktual — Ranking Peningkatan (5 metrik)
```
1. Context Precision:  +95.14%
2. Context Recall:     +33.33%  ← ini #2
3. Answer Relevancy:   +29.86%  ← ini #3, bukan #2
4. Faithfulness:       +20.82%
5. Answer Correctness: +16.09%
```

### Status: ⚠️ SALAH
**Rekomendasi:** Ganti "peningkatan tertinggi kedua" menjadi "peningkatan ketiga"

---

## DISCREPANCY #3 — S3 Answer Relevancy (Section 4.4.2)

**File:** `verify/VERIFICATION-4.4.2-answer-relevancy.md`

### Klaim Skripsi
> "...kueri yang membutuhkan penggabungan beberapa fakta (S2, S3) menunjukkan perbaikan lebih besar dibanding kueri faktual sederhana (S1)"

### Data Aktual
```
S1: 0.5994 -> 0.9227 (+53.95%)
S2: 0.5260 -> 0.8860 (+68.44%)  > S1? BENAR
S3: 0.8798 -> 0.7953 (-9.60%)   > S1? SALAH — S3 MENURUN!
```

### Detail S3 per soal
```
idx=6: 0.9347 -> 0.8056 (-0.1291)  MENURUN
idx=7: 0.7936 -> 0.8417 (+0.0481)  MENAIK
idx=8: 0.9110 -> 0.7387 (-0.1723)  MENURUN
```

### Status: ⚠️ SALAH
**Rekomendasi:** Tinjau ulang klaim tentang S3 — data menunjukkan penurunan rata-rata -9.60%

---

## DISCREPANCY #4 — S1 "Mendekati Sempurna" (Section 4.4.2)

**File:** `verify/VERIFICATION-4.4.2-answer-relevancy.md`

### Klaim Skripsi
> "...kueri faktual sederhana (S1), yang skornya sudah mendekati sempurna pada kedua sistem sejak awal"

### Data Aktual
```
S1 Baseline avg: 0.5994  (jauh dari sempurna)
S1 Agentic avg:  0.9227  (mendekati sempurna)
```

### Detail per soal S1
```
idx=0: baseline=0.4738  (TIDAK sempurna)
idx=1: baseline=0.7503  (TIDAK sempurna)
idx=2: baseline=0.5740  (TIDAK sempurna)
```

### Status: ⚠️ SALAH
**Rekomendasi:** Ganti "kedua sistem" menjadi "sistem agentic" atau hapus klaim ini

---

## DISCREPANCY #5 — Majority Vote idx 5 (Section 4.4.3)

**File:** `verify/VERIFICATION-4.4.3-context-precision.md`

### Klaim Skripsi
> "2 dari 9 kueri pada sistem yang diusulkan tetap mencatatkan Context Precision 0,0000 (idx 2 dan idx 5), keduanya merupakan kasus yang juga menjalani protokol verifikasi majority vote akibat anomali pada hasil awal"

### Data Aktual
```
Config majority_vote_idxs: [2, 6]
```

| Idx | Klaim Majority Vote | Aktual Majority Vote |
|-----|---------------------|---------------------|
| 2 | YA | YA |
| 5 | YA | **TIDAK** |

### Detail Raw Data
```
idx=2: dict (majority vote) — mean=0.0000, scores=[0.0, 0.0, 0.0]
idx=5: float (single run)   — value=0.0000  ← BUKAN majority vote
idx=6: dict (majority vote) — mean=0.8532, scores=[0.8042, 1.0, 0.7556]
```

### Status: ⚠️ SALAH
**Rekomendasi:** Ganti "idx 2 dan idx 5" dengan "idx 2" saja, atau ganti "majority vote" dengan "anomali" untuk idx 5

---

## DISCREPANCY PERLU KLAUSULA — idx 8 Context Recall (Section 4.4.4)

**File:** `verify/VERIFICATION-4.4.4-context-recall.md`

### Klaim Skripsi
> "...penyesuaian parameter segmentasi... berhasil menyatukan sebagian besar informasi tersebut, sebagaimana dikonfirmasi oleh studi kasus kueri kedelapan pada Sub-bab 4.3"

### Data Aktual
```
idx=8 (S3):
  Context Recall:    1.0000 -> 1.0000  (TIDAK BERUBAH)
  Context Precision: 0.0000 -> 0.5000  (MEMBAIK)
```

### Status: ⚠️ PERLU KLAUSULA
**Analisis:** CR idx 8 sudah sempurna (1.0) di baseline → tidak ada ruang perbaikan CR. Klaim "konfirmasi perbaikan" perlu dijelaskan merujuk pada CP (0→0.5) atau qualitative case study, bukan CR.

**Rekomendasi:** Perjelas referensi "konfirmasi" di teks

---

## Tabel Rekap Semua Discrepancy

| # | Section | Klaim yang Salah | Data Aktual | Selisih |
|---|---------|------------------|-------------|---------|
| 1 | 4.4.1 | S3 Faithfulness 0.8284 (+55.03%) | 0.8083 (+51.26%) | -0.0201 / -3.77% |
| 2 | 4.4.2 | AR peningkatan tertinggi kedua | AR peringkat 3 (CR lebih tinggi) | -1 peringkat |
| 3 | 4.4.2 | S3 perbaikan > S1 | S3 menurun -9.60% | -63.55% vs klaim |
| 4 | 4.4.2 | S1 mendekati sempurna kedua sistem | S1 baseline 0.5994 | -0.2006 dari 0.8 |
| 5 | 4.4.3 | idx 5 majority vote | idx 5 single run | - |

---

## Rekomendasi Perbaikan

### Prioritas Tinggi (harus diperbaiki)
1. **S3 Faithfulness:** Ganti "0,8284 (+55,03%)" → "0,8083 (+51,26%)"
2. **Ranking AR:** Ganti "peningkatan tertinggi kedua" → "peningkatan ketiga"
3. **S3 Answer Relevancy:** Tinjau ulang klaim — S3 menurun, bukan membaik

### Prioritas Sedang
4. **S1 sempurna:** Ganti "kedua sistem" → "sistem agentic"
5. **Majority vote:** Koreksi "idx 2 dan idx 5" → "idx 2" atau ganti ke "idx 2 dan idx 6"

### Prioritas Rendah
6. **idx 8 konfirmasi:** Tambah klausula tentang referensi metrik

---

## File Verifikasi Lengkap

```
verify/
├── VERIFICATION-4.1.2-baseline-rag.md          (12/12 BENAR)
├── VERIFICATION-4.1.3-self-correcting-agent.md (semua BENAR)
├── VERIFICATION-4.2-ragas-quantitative.md      (sebagian BENAR — 4 metrik vs 5)
├── VERIFICATION-4.2-comparative-analysis.md    (12/12 BENAR)
├── VERIFICATION-4.3-complexity-analysis.md     (5/5 BENAR)
├── VERIFICATION-4.3.1-s1-single-hop.md         (7/7 BENAR)
├── VERIFICATION-4.3.2-s2-multi-hop-intra.md    (6/6 BENAR)
├── VERIFICATION-4.3.3-s3-multi-hop-cross.md    (7/7 BENAR)
├── VERIFICATION-4.4.1-faithfulness-analysis.md (3 BENAR, 1 SALAH)
├── VERIFICATION-4.4.2-answer-relevancy.md      (1 BENAR, 3 SALAH)
├── VERIFICATION-4.4.3-context-precision.md     (2 BENAR, 1 SALAH)
├── VERIFICATION-4.4.4-context-recall.md        (2 BENAR, 1 PERLU KLAUSULA)
└── REKAP-DISCREPANCY.md                        ← DOKUMEN INI
```
