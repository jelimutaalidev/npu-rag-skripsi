# CHEAT SHEET SIDANG

<div align="center">

**PROGRAM STUDI SISTEM INFORMASI / INFORMATIKA**
**UNIVERSITAS NUSA PUTRA**

---

**Judul Skripsi:**
# Self-Correcting RAG untuk Buku Pedoman Akademik Universitas Nusa Putra

**Agustus 2026**

</div>

---

## QUICK REFERENCE CARD

> **Cetak halaman ini dan bawa ke meja sidang sebagai referensi cepat.**

### Angka yang WAJIB Diingat

| Metrik | Baseline | Agentic | Peningkatan |
|--------|----------|---------|-------------|
| Faithfulness | 0.7041 | 0.8507 | **+20.82%** |
| Answer Relevancy | 0.6684 | 0.8680 | **+29.86%** |
| Context Precision | 0.3333 | 0.6504 | **+95.14%** |
| Context Recall | 0.6667 | 0.8889 | **+33.33%** |

### 5 Kesalahan yang Harus Diakui

| # | Section | Kesalahan | Angka Benar |
|---|---------|-----------|-------------|
| 1 | 4.4.1 | S3 Faithfulness typo | 0.8083 (+51.26%) |
| 2 | 4.4.2 | Ranking AR salah | Peringkat 3, bukan 2 |
| 3 | 4.4.2 | S3 AR menurun | -9.60%, bukan naik |
| 4 | 4.4.2 | S1 "kedua sistem" ambigu | Hanya agentic |
| 5 | 4.4.3 | idx 5 bukan majority vote | Config: [2, 6] |

### Kalimat Kunci

> "Semua discrepancy adalah **kesalahan redaksional**, bukan kesalahan eksperimen. Data di `results_FINAL.json` valid."

> "Temuan inti tetap valid — peningkatan Context Precision +95.14% dan keberhasilan self-correction mechanism."

---

## DAFTAR ISI

1. [Discrepancy #1: S3 Faithfulness](#discrepancy-1)
2. [Discrepancy #2: Ranking Answer Relevancy](#discrepancy-2)
3. [Discrepancy #3: S3 Answer Relevancy](#discrepancy-3)
4. [Discrepancy #4: S1 "Mendekati Sempurna"](#discrepancy-4)
5. [Discrepancy #5: Majority Vote](#discrepancy-5)
6. [Pertanyaan Umum](#pertanyaan-umum)
7. [Tips Sidang](#tips-sidang)

---

<a id="discrepancy-1"></a>
## DISCREPANCY #1: S3 FAITHFULNESS

### Data

```
Aktual:    0.8083 (+51.26%)
Tertulis:  0.8284 (+55.03%)
Selisih:   0.0201 (2%)
```

### Jawaban

**Q: "Angka 0.8284 ini dari mana?"**

> "Ini **typo**. Angka aktual adalah 0.8083 (+51.26%). Selisih hanya 2% dan tidak mengubah signifikansi temuan — S3 tetap menunjukkan peningkatan Faithfulness terbesar."

**Q: "Apakah kamu yakin dengan data?"**

> "Ya. Angka 0.8083 dihitung dari:
> - idx=6: 0.4250
> - idx=7: 1.0000
> - idx=8: 1.0000
> 
> Rata-rata: (0.4250 + 1.0 + 1.0) / 3 = 0.8083"

**Q: "Apakah ada bukti angka 0.8284 pernah ada?"**

> "Tidak. Saya sudah telusuri seluruh file — tidak ditemukan kecuali di teks skripsi. Kemungkinan besar typo saat penulisan."

---

<a id="discrepancy-2"></a>
## DISCREPANCY #2: RANKING ANSWER RELEVANCY

### Data

```
Aktual Ranking:
  1. Context Precision:  +95.14%
  2. Context Recall:     +33.33%
  3. Answer Relevancy:   +29.86%  ← klaim bilang #2
  4. Faithfulness:       +20.82%
  5. Answer Correctness: +16.09%
```

### Jawaban

**Q: "Kamu tulis peningkatan tertinggi kedua, tapi peringkat tiga?"**

> "Yang saya maksud adalah perbandingan dengan Faithfulness (+20.82%). Dalam konteks sub-bab 4.4, Answer Relevancy memang lebih tinggi. Namun secara menyeluruh, peringkat ketiga. Kalimat perlu dikoreksi."

**Q: "Jadi kamu salah ranking?"**

> "Ya, peringkat yang benar adalah ketiga. Namun temuan inti tetap valid — 29.86% tetap signifikan."

**Q: "Apakah ini mempengaruhi kesimpulan?"**

> "Tidak. Kesalahan hanya pada peringkat relatif, bukan pada nilai atau interpretasi."

---

<a id="discrepancy-3"></a>
## DISCREPANCY #3: S3 ANSWER RELEVANCY

### Data

```
S1: +53.95%  (meningkat)
S2: +68.44%  (meningkat)
S3: -9.60%   (MENURUN!)
```

### Jawaban

**Q: "Kamu tulis S3 perbaikan lebih besar, tapi menurun?"**

> "Untuk Answer Relevancy, S3 memang menurun -9.60%. Namun ini **trade-off**:
> - S3 Answer Relevancy: -9.60% (menurun)
> - S3 Context Recall: +50.00% (meningkat)
> 
> Agentic menghasilkan jawaban lebih **lengkap** tapi sedikit kurang **fokus**."

**Q: "Apakah ini kegagalan?"**

> "Bukan. Ini trade-off umum dalam optimasi RAG. Context Recall S3 meningkat dari 0.6667 ke 1.0 (+50%) — semua informasi berhasil ditarik."

**Q: "Kenapa S1 dan S2 malah meningkat?"**

> "Karena baseline S1 (0.5994) dan S2 (0.5260) masih rendah — banyak ruang perbaikan. S3 baseline sudah 0.8798 (hampir sempurna)."

---

<a id="discrepancy-4"></a>
## DISCREPANCY #4: S1 "MENDEKATI SEMPURNA"

### Data

```
S1 Baseline: 0.5994 (jauh dari sempurna)
S1 Agentic:  0.9227 (mendekati sempurna)
```

### Jawaban

**Q: "Kamu tulis S1 mendekati sempurna kedua sistem, tapi baseline-nya 0.5994?"**

> "Kalimatnya ambigu. Yang saya maksud adalah **S1 di agentic** sudah mendekati sempurna (0.9227). Seharusnya: 'S1 sudah mendekati sempurna pada **sistem agentic**'."

**Q: "Apakah baseline tidak perlu diperbaiki?"**

> "Baseline memang masih perlu perbaikan — ini motivasi penelitian. Dengan agentic, S1 meningkat +53.95%."

---

<a id="discrepancy-5"></a>
## DISCREPANCY #5: MAJORITY VOTE

### Data

```
Config: majority_vote_idxs: [2, 6]
Idx 5: single run (BUKAN majority vote)
```

### Jawaban

**Q: "Kamu tulis idx 2 dan 5 majority vote, tapi config-nya [2, 6]?"**

> "Typo. Yang majority vote adalah **idx 2 dan idx 6**. Yang ingin saya sampaikan: ada 2 soal tetap CP=0 meskipun pakai agentic — ini batasan reformulasi kueri."

**Q: "Kenapa idx 5 tidak majority vote?"**

> "Idx 5 tidak mengalami anomali. Yang anomali: idx 2 (3 run CP=0) dan idx 6 (variabilitas tinggi)."

---

<a id="pertanyaan-umum"></a>
## PERTANYAAN UMUM

**Q: "Apakah ada kesalahan lain?"**

> "Ada 5 discrepancy yang sudah sayaidentifikasi. Semua kesalahan redaksional, bukan eksperimen. Data valid."

**Q: "Bagaimana saya yakin data valid?"**

> "Saya bisa tunjukkan `results_FINAL.json` langsung. Pipeline eksperimen ada di `src/conventional_rag.py` dan `src/agentic_rag.py` — bisa di-review."

**Q: "Apakah skripsi ini bisa direproduce?"**

> "Ya. Langkah:
> 1. Install dependencies
> 2. Siapkan ChromaDB
> 3. Jalankan `python _full_eval_final.py`
> 4. Hasil tersimpan di `results_FINAL.json`"

**Q: "Apakah temuan inti tetap valid?"**

> "Ya:
> 1. Context Precision +95.14% — peningkatan paling dramatis
> 2. Self-correction berhasil
> 3. Multi-hop queries manfaat terbesar
> 4. Masih ada batasan (idx 2, 5 CP=0)"

**Q: "Apa kontribusi terbesar?"**

> "1. Arsitektur self-correcting RAG
> 2. Evaluasi komprehensif 5 metrik RAGAS
> 3. Analisis berdasarkan kompleksitas kueri
> 4. Identifikasi batasan chunking"

---

## STUDI KASUS: ALIH JENJANG D3→S1 (IDX 7)

### Lokasi Data

```
File:         data/results/results_FINAL.json
Idx:          7 (S3 - Cross-section)
Pertanyaan:   data/eval/eval_questions.jsonl:8
Ground Truth: 2 tahun (4 semester), 30 SKS
```

### Jawaban

```
Baseline:  "1 tahun (2 semester)"         ← SALAH
Agentic:   "2 tahun (4 semester), 30 SKS" ← BENAR
```

### Metrik

| Metrik | Baseline | Agentic |
|--------|----------|---------|
| Faithfulness | 0.5714 | 1.0000 |
| Context Recall | 0.5000 | 1.0000 |
| Context Precision | 0.0000 | 0.5000 |

### Penjelasan

**Q: "Mengapa baseline salah?"**

> "Baseline hanya menarik informasi dari Sub-bab 2.7.2 (tentang SCP) dan tidak mengambil dari Sub-bab 2.5.1 (tentang ketentuan alih jenjang). RAG konvensional hanya melakukan satu retrieval, sehingga informasi penting terlewat."

**Q: "Mengapa agentic benar?"**

> "Modul decompose_question berhasil membedah kueri menjadi 2 sub-pertanyaan mandiri:
> 1. Tahun minimal kuliah alih jenjang
> 2. Konversi SKS SCP
>
> Sistem kemudian menarik informasi dari dua sumber berbeda dan menyintesis jawaban yang lengkap."

**Q: "Berapa iterasi?"**

> "Hanya 1 iterasi. Kueri memiliki 2 komponen yang jelas terpisah, sehingga decompose langsung berhasil tanpa perlu reformulasi."

---

<a id="tips-sidang"></a>
## TIPS SIDANG

### DO

| | |
|---|---|
| ✓ | Tunjukkan data saat menjelaskan |
| ✓ | Akui kesalahan dengan jujur |
| ✓ | Fokus pada temuan inti |
| ✓ | Tunjukkan pemahaman mendalam |
| ✓ | Bawa print-out `results_FINAL.json` |

### DON'T

| | |
|---|---|
| ✗ | Bicara tanpa bukti |
| ✗ | Membela diri berkelit |
| ✗ | Terpaku pada angka salah |
| ✗ | Hafalkan jawaban mentah |
| ✗ | Andalkan ingatan saja |

### Strategi

| Situasi | Strategi |
|---------|----------|
| Dosen temukan kesalahan | Akui, jelaskan konteks, tunjukkan temuan inti valid |
| Dosen tanya angka tidak cocok | "Itu typo. Angka aktual adalah X." |
| Dosen tanya mengapa salah | "Kesalahan penulisan. Analisis dan kesimpulan tetap valid." |
| Dosen tanya kesalahan lain | Jujur: "Ya, ada beberapa discrepancy kecil." |

---

## PENUTUP

Semua discrepancy adalah **kesalahan redaksional** yang tidak mempengaruhi:
- Validitas data eksperimen
- Kebenaran implementasi kode
- Kesimpulan utama penelitian

> **Dosen lebih menghargai kejujuran + pemahaman mendalam daripada pembelaan berkelit.**

---

**Dokumen Pendukung:**
- `BUKTI-KUAT-SIDANG.md` — Bukti lengkap dengan data & kode
- `CLAIMS-REFERENCE-SHEET.md` — Peta klaim ke bukti
- `BAB4-QUICK-NAVIGATOR.md` — Navigasi cepat

**Disiapkan:** Agustus 2026
**Berdasarkan:** Verifikasi terhadap `data/results/results_FINAL.json`
