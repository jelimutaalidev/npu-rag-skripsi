# Panduan Penempatan — Tabel 4.4 dan Lampiran A

---

## 1. DAFTAR LAMPIRAN

**Lokasi:** Setelah "DAFTAR GAMBAR", sebelum "DAFTAR ISTILAH"

**Tambahkan baris:**

```
DAFTAR LAMPIRAN

Lampiran A    Jawaban Lengkap Sistem pada Tiga Kueri Evaluasi     xv
```

(Nomor halaman `xv` disesuaikan dengan nomor halaman aktual)

---

## 2. DAFTAR ISI

**Lokasi:** Di DAFTAR ISI, pastikan sudah ada entry untuk DAFTAR LAMPIRAN

```
DAFTAR LAMPIRAN ...................................... xv
```

---

## 3. BAB IV — Tabel 4.4

**Lokasi:** Setelah Gambar 4.1 (baris 597), SEBELUM "Analisis Performa Berdasarkan Kategori Kompleksitas Kueri" (baris 599)

**Tepatnya:** Setelah paragraf:
> "Visualisasi pada Gambar 4.1 mempertegas keunggulan arsitektur yang diusulkan pada seluruh metrik pengujian."

**Tambahkan:**

```
Sebagai ilustrasi konkret kinerja kedua sistem, Tabel 4.4 menyajikan perbandingan respons pada tiga kueri evaluasi yang mewakili skenario berbeda: kueri single-hop faktual sederhana (No. 1), kueri multi-hop intra-section dengan dua topik informasi (No. 2), dan kueri multi-hop lintas-section (No. 3). Klasifikasi kueri mengacu pada taksonomi yang diuraikan pada Sub-bab 3.4. Jawaban lengkap ketiga kueri tersebut disajikan pada Lampiran A.

[Tabel 4.4 — lihat file final_tabel_4_4.md]

Tabel 4.4 menunjukkan bahwa mekanisme self-correction memberikan kontribusi paling signifikan pada kueri dengan kompleksitas tinggi. Pada kueri No. 3 (S3), baseline menghasilkan jawaban yang secara faktual salah pada satu aspek (durasi minimal 1 tahun, bukan 2 tahun), sementara agentic berhasil mengoreksi diri dan menghasilkan jawaban yang benar pada kedua aspek. Pada kueri No. 2 (S2), kedua sistem menghasilkan jawaban yang benar secara parsial — namun hanya agentic yang berhasil menarik informasi lengkap tentang 6 kegiatan ilmiah melalui iterasi tambahan. Fenomena ini mengkonfirmasi bahwa iterative retrieval bukan sekadar meningkatkan kuantitas dokumen yang ditarik, tetapi juga memperluas cakupan topik yang tercakup dalam jawaban akhir.
```

**Lanjutan (tetap di BAB IV, masuk ke analisis per kategori):**

```
Guna memahami secara mendalam bagaimana arsitektur Self-Correcting Agent meningkatkan akurasi dibandingkan dengan RAG konvensional, analisis berikut memecah performa berdasarkan tingkat kompleksitas kueri.
```

---

## 4. LAMPIRAN A

**Lokasi:** Setelah Daftar Pustaka, di akhir dokumen

**Isi:** Salin seluruh isi dari `final_lampiran_a.md`

**Format:**
- Judul: "LAMPIRAN A" (Heading 1)
- Subjudul: "Jawaban Lengkap Sistem pada Tiga Kueri Evaluasi" (Heading 2)
- Setiap kueri: A.1, A.2, A.3 (Heading 3)

---

## Ringkasan Lokasi

| Komponen | Lokasi di Dokumen | File Referensi |
|----------|-------------------|----------------|
| DAFTAR LAMPIRAN (entry) | Setelah DAFTAR GAMBAR | placement_guide.md |
| Tabel 4.4 + teks | BAB IV, setelah Gambar 4.1 | final_tabel_4_4.md |
| Lampiran A (isi) | Setelah Daftar Pustaka | final_lampiran_a.md |
