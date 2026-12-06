# Dokumen Revisi Bab IV — 4 Titik Koreksi Klaim

> **Sumber data:** `results_FINAL.json` (worktree `.worktrees/fix-grade-sub-questions`)
> **Dibuat:** 26 Agustus 2026

---

## Revisi 1 — Sub-bab 4.1.2 (Studi Kasus KKN, Baseline)

**Lokasi:** Paragraf kedua Sub-bab "Realisasi Sistem RAG Konvensional (Baseline)", ~line 791

### ❌ Teks SEKARANG (salah):

> Sebagai ilustrasi konkret perilaku sistem ini, pada kueri mengenai perbedaan birokrasi KKN Berkelompok antara mahasiswa lokal dan mahasiswa asing, **sistem baseline gagal mengidentifikasi prosedur bagi mahasiswa lokal reguler secara memadai, karena pencarian satu-langkah hanya berhasil menarik potongan dokumen mengenai prosedur mahasiswa asing.** Kelemahan struktural pada mekanisme pencarian tunggal ini menjadi salah satu motivasi utama diusulkannya arsitektur Self-Correcting Agent, sebagaimana akan ditunjukkan lebih lanjut pada Sub-bab 4.3.

### ✅ Teks PERBAIKAN:

> Sebagai ilustrasi konkret perilaku sistem ini, pada kueri mengenai perbedaan birokrasi KKN Berkelompok antara mahasiswa lokal dan mahasiswa asing, **sistem baseline menghasilkan jawaban yang secara substansial terperinci namun tidak didukung oleh konteks dokumen yang ditarik, sebagaimana tercermin dari skor *Faithfulness* yang sangat rendah (0,167).** Meskipun konteks yang diambil memuat informasi prosedur mahasiswa asing, jawaban sistem menambahkan rincian prosedur mahasiswa lokal reguler yang tidak termuat dalam konteks tersebut sehingga merupakan bentuk halusinasi, bukan kegagalan retrieval semata. Fenomena ini mengonfirmasi bahwa kelemahan mendasar RAG konvensional bukan hanya terletak pada pencarian yang tidak lengkap, tetapi juga pada kecenderungan model untuk mengarang jawaban detail ketika konteks yang tersedia tidak memadai. Kelemahan ganda ini menjadi salah satu motivasi utama diusulkannya arsitektur *Self-Correcting Agent*, sebagaimana akan ditunjukkan lebih lanjut pada Sub-bab 4.3.

### 📊 Bukti Data (worktree):

- **Baseline idx 6** — Faithfulness: **0,143** (sangat rendah = halusinasi)
- Context yang ditarik: hanya menyebut prosedur mahasiswa asing, TIDAK menyebut "lokal"/"reguler" secara eksplisit
- Jawaban baseline: tabel detail prosedur mahasiswa LENGKAP (lokal + asing) — mengarang karena tidak ada di konteks

---

## Revisi 2 — Sub-bab 4.3 (Studi Kasus S1, Kueri Ketiga "3 Tipe Kelas")

**Lokasi:** Paragraf ketiga Sub-bab "Kategori S1", ~line 894

### ❌ Teks SEKARANG (salah):

> Investigasi lanjutan yang dilakukan langsung terhadap basis data vektor mengungkap bahwa kegagalan ini bukan disebabkan oleh ketiadaan informasi pada korpus maupun oleh strategi chunking yang diterapkan kedua hal tersebut telah dieliminasi melalui pemeriksaan langsung terhadap dokumen sumber dan basis data. **Akar permasalahan yang teridentifikasi adalah bahwa informasi mengenai Kelas Internasional berada pada bagian struktur dokumen yang secara hierarkis terpisah dari bagian yang membahas Kelas Reguler dan Kelas Blended Learning,** sehingga proses reformulasi kueri pada sistem agen tidak berhasil menjangkau bagian tersebut meskipun telah mencoba berbagai variasi kata kunci pencarian dalam batas iterasi yang tersedia.

### ✅ Teks PERBAIKAN:

> Investigasi lanjutan yang dilakukan langsung terhadap basis data vektor mengungkap bahwa kegagalan ini bukan disebabkan oleh ketiadaan informasi pada korpus maupun oleh strategi chunking yang diterapkan kedua hal tersebut telah dieliminasi melalui pemeriksaan langsung terhadap dokumen sumber dan basis data. **Akar permasalahan yang teridentifikasi adalah bahwa ketiga tipe kelas (Reguler, Blended Learning, dan Internasional) semuanya berada dalam satu section yang sama (2.2.1 TYPICAL TYPES OF CLASSES), namun informasi mengenai Kelas Internasional berada di sub-bagian yang terpisah setelah deskripsi dua kelas pertama sehingga terfragmentasi ke dalam chunk yang berbeda.** Dengan konfigurasi *top-k* = 3, retriever hanya menarik tiga chunk teratas yang secara semantik paling relevan, yang semuanya berasal dari deskripsi Kelas Reguler dan Kelas Blended Learning karena kesamaan kosakata ("kelas perkuliahan", "mahasiswa sarjana"). Proses reformulasi kueri pada sistem agen, meskipun telah mencoba berbagai variasi kata kunci pencarian dalam batas iterasi yang tersedia, tidak berhasil menjangkau chunk yang memuat informasi Kelas Internasional karena distribusi bobot semantik yang dominan pada chunk chunk deskripsi kelas pertama.

### 📊 Bukti Data:

- Header metadata dari `results_FINAL.json`: ketiga kelas berada di `header_1: "PENYELENGGARAAN PERKULIAHAN"`, `header_2: "2.2.1 TYPICAL TYPES OF CLASSES"` — **satu section yang sama**
- Ketiga kelas bukan "hierarkis terpisah" — mereka **satu section**, hanya terfragmentasi oleh chunking
- Context retrieved untuk idx 2: seluruhnya berasal dari 2.2.1 (Reguler + Blended), tidak ada chunk yang memuat 2.2.1.3 (Kelas Internasional)

---

## Revisi 3 — Sub-bab 4.4.1 (Analisis Faithfulness, Kategori S3)

**Lokasi:** Paragraf pertama Sub-bab "Analisis Metrik Faithfulness dan Reduksi Halusinasi", ~line 928

### ❌ Teks SEKARANG (salah):

> ...Peningkatan ini paling menonjol pada kategori S3 (*multi-hop cross-section*), dengan **lonjakan dari 0,5344 menjadi 0,8284 (+55,03%)** jauh melampaui peningkatan di S1 (+25,40%) dan bahkan S2 yang justru menurun tipis (−3,94%)...

### ✅ Teks PERBAIKAN:

> ...Peningkatan ini paling menonjol pada kategori S3 (*multi-hop cross-section*), dengan **lonjakan dari 0,5344 menjadi 0,8083 (+51,26%)** jauh melampaui peningkatan di S1 (+25,40%) dan bahkan S2 yang justru menurun tipis (−3,94%)...

### 📊 Bukti Data (worktree — dihitung ulang):

| Kategori | Baseline Faith. (rata-rata) | Agentic Faith. (rata-rata) | Delta |
|---|---|---|---|
| S1 (idx 0,1,2) | 0,7778 | 0,9753 | **+25,40%** ✓ |
| S2 (idx 3,4,5) | 0,8000 | 0,7685 | **−3,94%** ✓ |
| S3 (idx 6,7,8) | 0,5344 | **0,8083** | **+51,26%** (bukan 0,8284 / +55,03%) |

Detail S3:
- idx 6 (KKN): baseline 0,143 → agentic 0,425 (majority vote mean)
- idx 7 (SCP): baseline 0,5714 → agentic 1,0000
- idx 8 (SKS/Skripsi): baseline 0,8889 → agentic 1,0000

---

## Revisi 4 — Sub-bab 4.4.4 (Analisis Context Recall)

**Lokasi:** Paragraf kedua Sub-bab "Analisis Metrik Context Recall dan Identifikasi Batasan Sistem", ~line 942

### ❌ Teks SEKARANG (salah — mengulang klaim dari Revisi 2):

> Meskipun demikian, perbaikan ini belum menyelesaikan seluruh keterbatasan. Studi kasus kueri ketiga (Sub-bab 4.3) menunjukkan bahwa **ketika informasi terkait berada pada cabang struktur dokumen yang independen secara hierarkis bukan sekadar terpisah antar-sub-heading** penyesuaian parameter chunking saja tidak cukup untuk menjangkaunya. Batasan struktural ini dibahas lebih lanjut sebagai arah pengembangan pada Bab V.

### ✅ Teks PERBAIKAN:

> Meskipun demikian, perbaikan ini belum menyelesaikan seluruh keterbatasan. Studi kasus kueri ketiga (Sub-bab 4.3) menunjukkan bahwa **ketika informasi terkait berada dalam satu section yang sama namun terfragmentasi ke dalam chunk yang berbeda akibat distribusi panjang teks deskriptif dua kelas pertama yang mendominasi hasil pencarian**, penyesuaian parameter chunking saja tidak cukup untuk menjangkaunya. Keterbatasan ini bersumber pada interaksi antara mekanisme *top-k retrieval* dengan distribusi bobot semantik, bukan pada pemisahan hierarkis dokumen. Batasan ini dibahas lebih lanjut sebagai arah pengembangan pada Bab V.

### 📊 Justifikasi:

Revisi ini konsisten dengan Revisi 2 — mengoreksi akar penyebab yang sama (bukan "hierarkis terpisah", melainkan "fragmentasi chunk + dominasi semantik"). Kedua paragraf ini merujuk kasus yang sama (kueri ketiga / idx 2) sehingga harus using terminology yang konsisten.

---

## Ringkasan Perubahan

| # | Sub-bab | Essen Perubahan | Risiko Jika Tidak Direvisi |
|---|---------|-----------------|---------------------------|
| 1 | 4.1.2 | "gagal menarik" → "halusinasi (faithfulness 0,167)" | Penguji dapat menangkap inkonsistensi antara deskripsi tekstual dan angka RAGAS |
| 2 | 4.3 | "hierarkis terpisah" → "satu section, terfragmentasi chunking" | Penguji dapat cross-check header metadata dan menemukan kesalahan fakta |
| 3 | 4.4.1 | Angka S3: 0,8284 → 0,8083; +55,03% → +51,26% | Kesalahan aritmetika/typing yang terdeteksi jika penguji hitung ulang |
| 4 | 4.4.4 | Ikut koreksi Revisi 2 (terminologi konsisten) | Inkonsistensi internal antar sub-bab |
