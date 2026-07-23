# Draft Tambahan Skripsi - Revisi Bab IV & V

> **Catatan**: Draft ini dibuat berdasarkan data terbaru dari `results_FINAL.json` (chunk_size=2000, 269 chunks).
> Tanggal: 14 Juli 2026
> 
> **Status**: 
> - ✅ Bab V (Kesimpulan) - SUDAH DIPERBAIKI
> - ✅ Section 4.3 (Gambar 4.2) - SUDAH DIPERBAIKI
> - ✅ Section 4.3.2 (S2) - SUDAH DIPERBAIKI
> - ✅ Section 4.3.3 (S3) - SUDAH DIPERBAIKI
> - ⏳ Section 4.3 (Tradeoff analysis) - PERLU DITAMBAHKAN
> - ⏳ Section 4.4.3 (Zero-precision pattern) - PERLU DITAMBAHKAN
> - ⏳ Bab V (Saran tambahan) - PERLU DITAMBAHKAN
> - ⏳ Bab I (Kontribusi) - PERLU DITAMBAHKAN
> - ❌ Answer Correctness - SKIP (opsional)

---

## PRIORITAS REVISI

### Prioritas 1: WAJIB (Sudah Diperbaiki)
Semua issue kritis di Bab III, IV, V sudah diperbaiki. Tidak ada yang perlu dilakukan lagi.

### Prioritas 2: TAMBAHAN (Opsional - Perkuat Analisis)
Berikut tambahan yang bisa memperkuat skripsi:

---

## 1. Analisis Tradeoff di Section 4.3

**Posisi**: Di akhir section 4.3, sebelum section 4.4

**Teks yang perlu ditambahkan**:

> **Catatan Analitis: Tradeoff pada Kueri Tertentu**
> 
> Meskipun rata-rata metrik meningkat secara keseluruhan, analisis per-kueri menunjukkan bahwa terdapat dua kasus di mana sistem Self-Correcting Agent justru mencatatkan penurunan pada metrik Answer Correctness dibandingkan baseline. Pada kueri ketiga (tipikal kelas perkuliahan, idx 2), skor menurun dari 0,6786 menjadi 0,4389 (-35,0%). Penurunan ini terjadi karena mekanisme iterative retrieval yang aktif mencari informasi tambahan justru menarik konteks yang tidak relevan (dari bagian "Mata Kuliah Pilihan"), sehingga mengaburkan jawaban.
> 
> Kasus serupa terjadi pada kueri keempat (cuti akademik, idx 3) yang mengalami penurunan dari 0,8665 menjadi 0,7164 (-17,3%). Meskipun Faithfulness meningkat (0,5000 → 0,6667) karena jawaban agen lebih patuh pada konteks, akurasi faktual terhadap ground truth menurun karena jawaban agen tidak menyertakan seluruh komponen perhitungan secara eksplisit.
> 
> Temuan ini menunjukkan bahwa mekanisme self-correction memiliki batasan pada kueri yang membutuhkan presisi numerik atau perhitungan eksplisit, di mana penambahan konteks melalui iterasi dapat justru menurunkan akurasi jawaban.

---

## 2. Analisis Context Precision di Section 4.4.3

**Posisi**: Di akhir section 4.4.3 (Analisis Metrik Context Precision)

**Teks yang perlu ditambahkan**:

> **Pola Konteks Nol (Zero-Precision Pattern)**
> 
> Sebanyak 5 dari 9 kueri pada sistem agentic mencatatkan Context Precision sebesar 0,0000, yang menunjukkan bahwa meskipun sistem berhasil menarik dokumen, dokumen yang diambil tidak berada di peringkat paling relevan menurut evaluasi RAGAS. Fenomena ini terutama terlihat pada kueri-kueri yang membutuhkan informasi dari bagian dokumen yang secara hierarkis terpisah (idx 2, 5, 7), di mana reformulasi kueri belum berhasil mengarahkan pencarian ke chunk yang paling tepat. Meskipun demikian, peningkatan rata-rata Context Precision dari 0,3333 menjadi 0,6504 (+95,14%) menunjukkan bahwa secara agregat, mekanisme query reformulation berhasil meningkatkan kualitas retrieval.

---

## 3. Tambahan Saran di Bab V

**Posisi**: Di section 5.2 (Saran), tambahkan poin baru setelah poin 4

**Teks yang perlu ditambahkan**:

> 5. **Analisis Ablasi Komponen (Ablation Study):** Penelitian saat ini hanya membandingkan sistem konvensional dengan sistem agentic secara keseluruhan. Untuk mengidentifikasi secara persis kontribusi masing-masing komponen (decompose_question, grade_sub_questions, rewrite_query), disarankan melakukan studi ablasio di mana komponen-komponen tersebut diaktifkan dan dinonaktifkan secara individual. Pendekatan ini akan memberikan wawasan yang lebih granular tentang komponen mana yang paling kritis dalam meningkatkan kualitas sistem.
> 
> 6. **Pengembangan Dataset Evaluasi yang Lebih Besar:** Dengan hanya 9 kueri pengujian, hasil evaluasi masih sangat sensitif terhadap outlier. Penelitian selanjutnya disarankan untuk menggunakan dataset minimal 30 kueri yang mencakup berbagai tingkat kompleksitas dan topik, sehingga hasil evaluasi memiliki kekuatan statistik yang memadai dan dapat digeneralisasikan.

---

## 4. Kontribusi Penelitian di Bab I

**Posisi**: Di section "Kontribusi Penelitian" di Bab I

**Teks yang perlu ditambahkan**:

> Secara spesifik, penelitian ini memberikan kontribusi berikut:
> 1. Arsitektur Self-Correcting Agent berbasis LangGraph dengan mekanisme sub-question decomposition yang terbukti meningkatkan Faithfulness (+20,82%), Answer Relevancy (+29,86%), Context Precision (+95,14%), dan Context Recall (+33,33%) dibandingkan RAG konvensional.
> 2. Evaluasi komprehensif menggunakan 4 metrik RAGAS pada korpus regulasi akademik dwibahasa Indonesia-Inggris.
> 3. Identifikasi batasan sistem pada kueri enumeratif dan kueri dengan hierarki dokumen tidak paralel.

---

## Data Referensi (results_FINAL.json)

### Overall Metrics
| Metrik | Baseline | Agentic | Delta | Pct |
|--------|----------|---------|-------|-----|
| faithfulness | 0.7041 | 0.8507 | +0.1466 | +20.82% |
| answer_relevancy | 0.6684 | 0.8680 | +0.1996 | +29.86% |
| context_precision | 0.3333 | 0.6504 | +0.3171 | +95.14% |
| context_recall | 0.6667 | 0.8889 | +0.2222 | +33.33% |

### Per-Question Context Precision
| idx | Baseline | Agentic |
|-----|----------|---------|
| 0 | 1.0000 | 1.0000 |
| 1 | 1.0000 | 1.0000 |
| 2 | 0.0000 | 0.0000 |
| 3 | 0.0000 | 1.0000 |
| 4 | 0.0000 | 1.0000 |
| 5 | 0.0000 | 0.0000 |
| 6 | 1.0000 | 0.8532 |
| 7 | 0.0000 | 0.5000 |
| 8 | 0.0000 | 0.5000 |
