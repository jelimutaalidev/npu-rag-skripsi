# Verifikasi Klaim Skripsi: Analisis Metrik Faithfulness dan Reduksi Halusinasi

## Klaim yang Diverifikasi

> 4.4.1 Analisis Metrik Faithfulness dan Reduksi Halusinasi
>
> Arsitektur Self-Correcting Agent berhasil meningkatkan nilai Faithfulness secara signifikan sebesar 20,82% (dari 0,7041 menjadi 0,8507). Peningkatan ini paling menonjol pada kategori S3 (multi-hop cross-section), dengan lonjakan dari 0,5344 menjadi 0,8284 (+55,03%) jauh melampaui peningkatan di S1 (+25,40%) dan bahkan S2 yang justru menurun tipis (−3,94%).

---

## Sub-Klaim & Status Verifikasi

| # | Sub-Klaim | Bukti | Status |
|---|-----------|-------|--------|
| 1 | Overall: +20.82% (0.7041→0.8507) | `results_FINAL.json` | **BENAR** |
| 2 | S1: +25.40% | `results_FINAL.json` | **BENAR** |
| 3 | S2: -3.94% | `results_FINAL.json` | **BENAR** |
| 4 | S3: +55.03% (0.5344→0.8284) | `results_FINAL.json` | **SALAH** |

---

## Bukti Detail

### 1. Overall Faithfulness

**File:** `data/results/results_FINAL.json`

```
Baseline:  0.7041
Agentic:   0.8507
Peningkatan: +20.82%
```

**Klaim:** "+20,82% (dari 0,7041 menjadi 0.8507)" → **BENAR**

### 2. S1 Faithfulness

```
Baseline:  0.7778
Agentic:   0.9753
Peningkatan: +25.40%
```

**Klaim:** "+25,40%" → **BENAR**

### 3. S2 Faithfulness

```
Baseline:  0.8000
Agentic:   0.7685
Peningkatan: -3.94%
```

**Klaim:** "S2 yang justru menurun tipis (−3,94%)" → **BENAR**

### 4. S3 Faithfulness ⚠️ DISCREPANCY

**Klaim Skripsi:**
```
Baseline:  0.5344
Agentic:   0.8284
Peningkatan: +55.03%
```

**Data Aktual:**
```
Baseline:  0.5344
Agentic:   0.8083
Peningkatan: +51.26%
```

**Status:** ⚠️ **DISCREPANCY**

| Item | Klaim | Aktual | Selisih |
|------|-------|--------|---------|
| Agentic Faithfulness | 0.8284 | 0.8083 | -0.0201 |
| Persentase | +55.03% | +51.26% | -3.77% |

**Analisis:**
- Baseline 0.5344 → **BENAR**
- Agentic 0.8284 → **SALAH** (aktual: 0.8083)
- Persentase +55.03% → **SALAH** (aktual: +51.26%)

Selisih 0.0201 pada Agentic Faithfulness menghasilkan perbedaan persentase ~3.77%. Ini mungkin typo atau perhitungan dari data yang berbeda.

---

## Rangkuman Perbandingan

| Kategori | Baseline | Agentic | Klaim Skripsi | Aktual | Status |
|----------|----------|---------|---------------|--------|--------|
| Overall | 0.7041 | 0.8507 | +20.82% | +20.82% | BENAR |
| S1 | 0.7778 | 0.9753 | +25.40% | +25.40% | BENAR |
| S2 | 0.8000 | 0.7685 | -3.94% | -3.94% | BENAR |
| S3 | 0.5344 | 0.8284 | +55.03% | +51.26% | **SALAH** |

---

## Kesimpulan

Klaim pada Sub-bab 4.4.1 **SEBAGIAN BENAR**:

- Overall +20.82% → **BENAR**
- S1 +25.40% → **BENAR**
- S2 -3.94% → **BENAR**
- S3 +55.03% → **SALAH** (aktual: +51.26%)

**Rekomendasi Perbaikan:**
Ganti "0,8284 menjadi 0,8284 (+55,03%)" dengan "0,8083 (+51,26%)" atau verifikasi ulang dari mana angka 0.8284 berasal.

---

## File Terkait

| File | Fungsi |
|------|--------|
| `data/results/results_FINAL.json` | Data hasil eksperimen |
| `verify/VERIFICATION-4.3-complexity-analysis.md` | Verifikasi S1/S2/S3 sebelumnya |
