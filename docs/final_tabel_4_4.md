# LOKASI: BAB IV, setelah Tabel 4.3 + Gambar 4.1, SEBELUM "Analisis Performa Berdasarkan Kategori Kompleksitas Kueri"

# Tepatnya: setelah paragraf "Visualisasi pada Gambar 4.1 mempertegas keunggulan..." (baris 597)
# dan SEBELUM paragraf "Guna memahami secara mendalam..." (baris 599)

---

Sebagai ilustrasi konkret kinerja kedua sistem, Tabel 4.4 menyajikan perbandingan respons pada tiga kueri evaluasi yang mewakili skenario berbeda: kueri single-hop faktual sederhana (No. 1), kueri multi-hop intra-section dengan dua topik informasi (No. 2), dan kueri multi-hop lintas-section (No. 3). Klasifikasi kueri mengacu pada taksonomi yang diuraikan pada Sub-bab 3.4. Jawaban lengkap ketiga kueri tersebut disajikan pada Lampiran A.

**Tabel 4.4 Contoh Perbandingan Respons Sistem pada Tiga Kueri Evaluasi**

| No | Kueri | Kategori | GT (Ringkas) | Jawaban Baseline | Jawaban Agentic | Analisis |
|----|-------|----------|-------------|-----------------|----------------|----------|
| 1 | Apa nama divisi di Universitas Nusa Putra yang memiliki fungsi untuk mengembangkan kurikulum program studi setiap lima tahun sekali? | S1 (Single-hop) | Curriculum Development Unit (CDU) | **Curriculum Development Unit** ✓ | **Curriculum Development Unit** ✓ (lebih lengkap, menyebut "setiap lima tahun sekali") | Keduanya benar. Agentic lebih lengkap. Kueri sederhana tidak membutuhkan self-correction. |
| 2 | Apa saja rincian spesifik dari 8 sertifikat kompetensi dan 6 partisipasi kegiatan ilmiah yang diwajibkan sebagai syarat mutlak agar mahasiswa dapat mengikuti Sidang Final Project? | S2 (Multi-hop Intra-section) | 4 sertifikat umum + 4 prodi. 6 kegiatan: 2 seminar, 2 konferensi, 2 workshop. | 8 sertifikat: ✓. 6 kegiatan: **GAGAL** — "rincian spesifik mengenai enam (6) partisipasi kegiatan ilmiah yang wajib tidak tercantum secara lengkap." | 8 sertifikat: ✓. 6 kegiatan: **✓ lengkap** — 2 seminar, 2 konferensi, 2 workshop dengan rincian masing-masing. | Baseline hanya menarik chunk soal sertifikat, melewatkan chunk soal kegiatan ilmiah. Agentic berhasil via iterasi ke-2. |
| 3 | Apabila seorang mahasiswa alih jenjang dari D3 ke S1 ingin mengikuti Study Completion Program (SCP) MBKM Mandiri jalur Internship, berapa tahun minimal ia wajib berkuliah di kampus ini dan berapa total konversi SKS maksimal yang akan ia dapatkan dari SCP tersebut? | S3 (Multi-hop Cross-section) | Minimal 2 tahun (4 semester). Total SKS konversi maksimal 30 SKS. | **1 tahun** (✗ salah). 30 SKS (✓). Faithfulness: 0,5714. | **2 tahun (4 semester)** ✓. **30 SKS** ✓. Faithfulness: 1,0000. | Baseline salah menghitung durasi. Agentic menarik chunk section 2.5 (alih jenjang) yang menyebut "2 tahun" secara eksplisit. |

Tabel 4.4 menunjukkan bahwa mekanisme self-correction memberikan kontribusi paling signifikan pada kueri dengan kompleksitas tinggi. Pada kueri No. 3 (S3), baseline menghasilkan jawaban yang secara faktual salah pada satu aspek (durasi minimal 1 tahun, bukan 2 tahun), sementara agentic berhasil mengoreksi diri dan menghasilkan jawaban yang benar pada kedua aspek. Pada kueri No. 2 (S2), kedua sistem menghasilkan jawaban yang benar secara parsial — namun hanya agentic yang berhasil menarik informasi lengkap tentang 6 kegiatan ilmiah melalui iterasi tambahan. Fenomena ini mengkonfirmasi bahwa iterative retrieval bukan sekadar meningkatkan kuantitas dokumen yang ditarik, tetapi juga memperluas cakupan topik yang tercakup dalam jawaban akhir.
