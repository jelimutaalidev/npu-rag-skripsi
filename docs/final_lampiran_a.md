# LOKASI: Akhir dokumen, SETELAH Daftar Pustaka, SEBELUM Dokumen Berakhir

# Jangan lupa tambahkan di DAFTAR LAMPIRAN:
# "Lampiran A: Jawaban Lengkap Sistem pada Tiga Kueri Evaluasi ........... xv"
# (sesuaikan nomor halaman dengan format dokumen Anda)

---

# LAMPIRAN A

## Jawaban Lengkap Sistem pada Tiga Kueri Evaluasi

Lampiran ini menyajikan jawaban lengkap dari kedua sistem (baseline dan agentic) pada tiga kueri evaluasi yang dibahas pada Tabel 4.4 di Sub-bab 4.2.

---

### A.1 Kueri IDX 0 — Nama Divisi CDU

**Pertanyaan:**

Apa nama divisi di Universitas Nusa Putra yang memiliki fungsi untuk mengembangkan kurikulum program studi setiap lima tahun sekali?

**Ground Truth:**

Curriculum Development Unit (CDU).

**Jawaban Baseline (76 karakter):**

Divisi yang memiliki fungsi tersebut adalah **Curriculum Development Unit**.

**Jawaban Agentic (156 karakter):**

Divisi yang memiliki fungsi mengembangkan kurikulum program studi setiap lima tahun sekali di Universitas Nusa Putra adalah **Curriculum Development Unit**.

**Metrik RAGAS:**

| Metrik | Baseline | Agentic |
|--------|----------|---------|
| Faithfulness | 1,0000 | 1,0000 |
| Answer Relevancy | 0,4738 | 0,9891 |
| Context Precision | 1,0000 | 1,0000 |
| Context Recall | 1,0000 | 1,0000 |

---

### A.2 Kueri IDX 5 — 8 Sertifikat + 6 Kegiatan Ilmiah

**Pertanyaan:**

Apa saja rincian spesifik dari 8 sertifikat kompetensi dan 6 partisipasi kegiatan ilmiah yang diwajibkan sebagai syarat mutlak agar mahasiswa dapat mengikuti Sidang Final Project?

**Ground Truth:**

Syarat sertifikat mencakup 4 sertifikat umum (Bahasa Inggris, Bahasa PBB, Public Speaking, dan Tes Potensi Akademik) serta 4 sertifikat kompetensi dari program studi. Syarat 6 kegiatan ilmiah meliputi kehadiran audiens/peserta di 2 seminar nasional (1 di dalam prodi, 1 di luar prodi), 2 konferensi internasional (1 linier dengan keilmuan, 1 di luar keilmuan), dan 2 workshop kemahasiswaan (1 di dalam prodi, 1 di luar prodi).

**Jawaban Baseline (1.870 karakter):**

Rincian 8 Sertifikat Kompetensi yang wajib dimiliki mahasiswa

| No | Jenis Sertifikat | Keterangan |
|----|------------------|------------|
| 1 | Sertifikasi Bahasa Inggris | Sertifikat yang menunjukkan kemampuan berbahasa Inggris sesuai standar internasional. |
| 2 | Sertifikasi Bahasa PBB | Sertifikat yang menilai kemampuan berbahasa sesuai dengan bahasa resmi Perserikatan Bangsa-Bangsa (misalnya Bahasa Arab, Mandarin, Spanyol, dll.). |
| 3 | Sertifikasi Public Speaking | Sertifikat yang membuktikan kemampuan berbicara di depan umum, dengan pendekatan inklusif (bisa berupa presentasi lisan, video, atau format lain yang disesuaikan). |
| 4 | Sertifikasi Tes Potensi Akademik | Sertifikat hasil tes yang mengukur potensi akademik mahasiswa (misalnya tes logika, numerik, verbal). |
| 5-8 | Sertifikasi Kompetensi Program Studi | Empat sertifikat yang spesifik untuk masing-masing program studi. Isi dan standar sertifikat ditentukan oleh tiap program studi (misalnya sertifikat laboratorium, desain produk, analisis data, dll.). |

Semua delapan sertifikat tersebut akan dicantumkan pada Surat Keterangan Pendamping Ijazah (SKPI) dan menjadi syarat mutlak untuk dapat mengikuti Sidang Final Project.

---

Partisipasi dalam 6 Kegiatan Ilmiah (syarat mutlak)

Dalam dokumen yang diberikan hanya disebutkan beberapa jenis kegiatan ilmiah, yaitu:

1. Konferensi internasional
2. Seminar nasional
3. Workshop
4. Kuliah umum

Selain itu, untuk mahasiswa difabel terdapat opsi tambahan:
- Membuat laporan pidato menggunakan bahasa nasional atau bahasa isyarat sesuai dengan karakteristik program studi.

Namun, rincian spesifik mengenai enam (6) partisipasi kegiatan ilmiah yang wajib tidak tercantum secara lengkap dalam konteks yang diberikan.

> **Saya tidak menemukan informasi tersebut dalam dokumen.**

**Jawaban Agentic (1.706 karakter):**

1. Rincian 8 Sertifikat Kompetensi yang wajib dimiliki

- Sertifikat Kompetensi Umum (4 sertifikat)
  1. Sertifikasi Bahasa Inggris.
  2. Sertifikasi Bahasa PBB (United Nations).
  3. Sertifikasi Public Speaking.
  4. Sertifikasi Tes Potensi Akademik.

- Sertifikat Kompetensi Program Studi (4 sertifikat)

Sertifikat ini ditentukan secara khusus oleh masing-masing program studi. Setiap program studi menetapkan jenis kompetensi yang harus dibuktikan oleh mahasiswanya, sehingga jumlahnya menjadi empat sertifikat tambahan di luar kompetensi umum.

Kedelapan sertifikat tersebut akan dicantumkan pada Surat Keterangan Pendamping Ijazah (SKPI) dan menjadi syarat mutlak untuk dapat mengikuti Sidang Final Project.

---

2. Rincian 6 Partisipasi Kegiatan Ilmiah yang wajib dipenuhi

Mahasiswa harus menjadi peserta atau audiens dalam minimal enam kegiatan ilmiah, yang terbagi menjadi tiga jenis kegiatan dengan dua kali partisipasi masing-masing:

1. Seminar Nasional (2 kali)
   - 1 seminar nasional yang diselenggarakan dalam program studi mahasiswa.
   - 1 seminar nasional yang diselenggarakan di program studi lain di Universitas Nusa Putra.

2. Konferensi Internasional (2 kali)
   - 1 konferensi internasional yang sesuai dengan latar belakang keilmuan mahasiswa.
   - 1 konferensi internasional yang berada di luar latar belakang keilmuan mahasiswa.

3. Workshop (2 kali)
   - 1 workshop yang diorganisir oleh mahasiswa dalam program studi mereka.
   - 1 workshop yang diorganisir oleh mahasiswa di luar program studi di Universitas Nusa Putra.

Keenam partisipasi tersebut juga menjadi syarat mutlak agar mahasiswa dapat mengikuti Sidang Final Project.

**Metrik RAGAS:**

| Metrik | Baseline | Agentic |
|--------|----------|---------|
| Faithfulness | 0,9000 | 0,8889 |
| Answer Relevancy | 0,0000 | 0,9131 |
| Context Precision | 0,0000 | 0,0000 |
| Context Recall | 0,5000 | 1,0000 |

---

### A.3 Kueri IDX 7 — Alih Jenjang D3→S1, SCP MBKM

**Pertanyaan:**

Apabila seorang mahasiswa alih jenjang dari D3 ke S1 ingin mengikuti Study Completion Program (SCP) MBKM Mandiri jalur Internship, berapa tahun minimal ia wajib berkuliah di kampus ini dan berapa total konversi SKS maksimal yang akan ia dapatkan dari SCP tersebut?

**Ground Truth:**

Mahasiswa alih jenjang diwajibkan untuk berkuliah minimal selama 2 tahun atau 4 semester. Total kredit konversi maksimal yang diakui dari program SCP adalah sebanyak 30 SKS yang dikonversi selama dua semester.

**Jawaban Baseline (537 karakter):**

Mahasiswa alih-jenjang D3 → S1 yang ingin mengikuti Study Completion Program (SCP) – jalur Internship harus menempuh minimal dua semester, yaitu semester 6 dan semester 7. Karena satu tahun akademik terdiri dari dua semester, maka minimal ia wajib berkuliah selama 1 tahun di Universitas Nusa Putra.

Selama dua semester tersebut, program SCP memberikan konversi total 30 SKS (15 SKS per semester: 13 SKS mata kuliah konversi + 2 SKS Seminar SCP). Jadi, total SKS konversi maksimal yang dapat diperoleh adalah 30 SKS.

**Jawaban Agentic (392 karakter):**

1. Tahun minimal yang wajib ditempuh

Mahasiswa alih jenjang dari D3 ke S1 di Universitas Nusa Putra diwajibkan menjalani perkuliahan minimal selama 2 tahun (4 semester) di kampus ini.

2. Total konversi SKS maksimal dari SCP

Program Study Completion Program (SCP) MBKM Mandiri memberikan total konversi sebesar 30 SKS yang diakui selama dua semester (15 SKS per semester).

**Metrik RAGAS:**

| Metrik | Baseline | Agentic |
|--------|----------|---------|
| Faithfulness | 0,5714 | 1,0000 |
| Answer Relevancy | 0,7936 | 0,8417 |
| Context Precision | 0,0000 | 0,5000 |
| Context Recall | 0,5000 | 1,0000 |
