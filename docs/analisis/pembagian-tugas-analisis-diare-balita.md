# Pembagian Tugas Analisis Dataset Diare Balita — 25 Visualisasi

**Kelompok:** 07 — Data Analitik & Data Science
**Issue:** #25 (M5)
**Dokumen acuan:** `rencana-analisis-diare-balita.md`
**Status:** Usulan pembagian tugas; belum disahkan kelompok

## 1. Tujuan

Pembagian ini menyelaraskan nomor dan judul analisis dengan rencana 25 visualisasi. Paulus menyiapkan pembaruan dokumentasi M5 sesuai informasi terbaru dalam diskusi. Assignee Issue #25 yang tercantum pada informasi awal adalah Febri-Silaen; perubahan penugasan resmi perlu dikoordinasikan melalui GitHub.

PIC per analisis di bawah bertanggung jawab atas spesifikasi, perhitungan EDA, pemeriksaan angka dan interpretasi awal untuk analisisnya. Usulan ini membagi lima analisis kepada setiap anggota dengan mempertimbangkan keterkaitan pekerjaan, tetapi jumlah analisis yang sama tidak menjamin beban kerja sama. Tinjau pembagian sebelum menyetujui PR, terutama karena Jesica menangani implementasi dashboard dan Binsar juga menangani ETL/backend.

## 2. Daftar penanggung jawab per analisis

| No. | Judul analisis | PIC usulan |
|---:|---|---|
| 01 | Distribusi status diare pada dataset final | Binsar |
| 02 | Distribusi kelompok umur dan status diare | Febri |
| 03 | Distribusi jenis kelamin menurut status diare | Febri |
| 04 | Komposisi status diare berdasarkan kabupaten | Febri |
| 05 | Peringkat jumlah observasi diare berdasarkan kecamatan | Febri |
| 06 | Pola berat badan berdasarkan umur dan jenis kelamin | Paulus |
| 07 | Pola tinggi badan berdasarkan umur dan jenis kelamin | Paulus |
| 08 | Perbandingan distribusi antropometri menurut status diare dan kelompok umur | Paulus |
| 09 | Pola jenis makanan berdasarkan kelompok umur | Paulus |
| 10 | Distribusi status diare menurut jenis makanan | Jesica |
| 11 | Frekuensi makan dan status diare | Paulus |
| 12 | Sumber air dan status diare | Johanna |
| 13 | Pengelolaan air minum dan status diare | Johanna |
| 14 | Kebiasaan cuci tangan dan status diare | Johanna |
| 15 | Kombinasi pengelolaan air dan kebiasaan cuci tangan | Johanna |
| 16 | Status imunisasi rotavirus dan status diare | Febri |
| 17 | Distribusi status imunisasi berdasarkan kelompok umur | Jesica |
| 18 | Distribusi frekuensi BAB berdasarkan status diare | Jesica |
| 19 | Distribusi status diare berdasarkan bentuk feses | Jesica |
| 20 | Hubungan bentuk feses dengan frekuensi BAB | Jesica |
| 21 | Perbandingan suhu tubuh menurut status diare | Binsar |
| 22 | Jumlah observasi bertanggal diagnosis lengkap menurut bulan dan tahun | Binsar |
| 23 | Kelengkapan informasi tanggal menurut status diare | Binsar |
| 24 | Kelengkapan kolom pada dataset final | Binsar |
| 25 | Perbandingan proporsi status diare pada faktor kesehatan keluarga | Johanna |

## 3. Rekap pembagian tugas

| Anggota | Nomor analisis | Jumlah |
|---|---|---:|
| Febri | 02, 03, 04, 05, 16 | 5 |
| Johanna | 12, 13, 14, 15, 25 | 5 |
| Paulus | 06, 07, 08, 09, 11 | 5 |
| Jesica | 10, 17, 18, 19, 20 | 5 |
| Binsar | 01, 21, 22, 23, 24 | 5 |
| **Total** | **01–25, tanpa duplikasi** | **25** |

## 4. Koordinasi lintas peran (usulan)

| Anggota | Peran utama | Dukungan terhadap analisis |
|---|---|---|
| Paulus | Preprocessing dan dokumentasi M5 | Schema, validasi ID, harmonisasi kategori, antropometri, kualitas data. |
| Johanna | Koordinator EDA | Meninjau metode, konsistensi perhitungan, statistik dan storytelling seluruh 25 analisis; menggabungkan hasil PIC. |
| Binsar | ETL, warehouse, backend | Menyiapkan query/agregasi dan rekonsiliasi hasil dengan dataset resmi; membantu memastikan versi input M6 sesuai schema canonical. |
| Jesica | Frontend/dashboard | Implementasi seluruh 25 grafik sesuai spesifikasi dan hasil EDA; filter, label, tooltip, dan pengujian tampilan. |
| Febri | Pemodelan | Meninjau relevansi fitur dan batasan kebocoran target; memastikan hasil EDA tidak dijadikan bukti performa model. |

PIC analisis berbeda dari PIC implementasi aplikasi. Johanna mengoordinasikan kualitas analisis; Jesica mengimplementasikan tampilan semua grafik; Binsar membantu penyediaan data. Alokasi analisis di atas bukan penetapan resmi untuk pekerjaan M6 atau training model.

## 5. Standar hasil setiap PIC saat implementasi EDA

Setiap PIC menggunakan clean dataset resmi dengan versi yang disepakati. Output minimal: tabel agregat beserta definisi penyebut, grafik, catatan filter dan jumlah valid/kosong, metode perhitungan, interpretasi sesuai bukti, keterbatasan, dan referensi kode/query yang dapat dijalankan ulang. Jangan menulis hasil statistik sebelum perhitungan. Data individual tetap berada di lingkungan berizin; dashboard menggunakan agregasi dengan proteksi sel kecil.

## 6. Validasi pembagian dan kesiapan M5

- [x] Nomor dan judul 25 analisis sesuai dokumen rencana.
- [x] Setiap analisis memiliki satu PIC utama dan tidak ada nomor ganda.
- [ ] Pembagian beban serta peran EDA/dashboard disepakati kelima anggota.
- [ ] Assignee dan branch Issue #25 telah dikoordinasikan dengan Febri.
- [x] Rencana menggunakan dataset resmi repository; pemetaan sumber pengumpulan yang tidak tersedia telah dihapus.
- [ ] Ketidaksesuaian artefak preprocessing 21 kolom dan schema canonical 26 kolom dituntaskan sebagai dependensi M6.

Penugasan ini adalah usulan untuk diskusi. Setelah kelompok sepakat, perbarui status, PIC bila diperlukan, dan rekap tanpa mengubah daftar analisis secara sepihak.
