# Laporan Pekerjaan dan Rencana Pengembangan Kelompok

**Proyek:** Analisis Risiko Kejadian Diare Akut pada Balita Berdasarkan Faktor Gizi dan Kesehatan Keluarga  
**Kelompok:** 07  
**Anggota:** Jesica Napitupulu, Binsar Siregar, Febri Silaen, Paulus Manurung, Johanna Tampubolon  
**Tanggal laporan:** 16 Desember 2026

## 1. Ringkasan Eksekutif

Laporan ini merangkum pekerjaan Kelompok 07 yang beranggotakan lima orang, bukan laporan kontribusi satu anggota. Proyek sudah mengembangkan alur end-to-end yang mencakup persiapan dan validasi data, preprocessing, ETL, data warehouse, analisis dan pemodelan, dashboard, pengujian, serta konfigurasi deployment.

Pencapaian utama yang tercatat dalam repository dan laporan mingguan meliputi:

- Dashboard memakai `dataset_diare_balita_v.xlsx` dengan 1.030 observasi, 21 kolom, 567 label Diare dan 463 Tidak Diare. Pemeriksaan data lokal menemukan 1.030 ID unik dan seluruh tanggal diagnosis terisi.
- Data latih yang dipertahankan memuat 873 label Diare dan 157 Tidak Diare. Kedua versi memiliki 1.030 ID yang sama, dengan 488 perubahan label. Tim perlu menelusuri perubahan sebelum memakai angka tersebut untuk publikasi.
- Pipeline preprocessing, ETL, warehouse, API backend, model Python, dan dashboard React tersedia di repository.
- Random Forest terpilih melalui validasi silang berulang dengan F1 macro 0,8293. Evaluasi bersarang menghasilkan 0,8335. Keduanya mengukur hasil internal pada data latih terdahulu.
- CI GitHub Actions sudah menguji Python, Go, frontend, serta proses pemuatan warehouse.
- [Dashboard produksi](https://dashboard-production-6568425a.up.railway.app/login) berjalan di Railway dan membaca MongoDB Atlas. Model lama tetap aktif tanpa pelatihan ulang.
- Terdapat rencana 25 analisis dan komponen visualisasi terkait di frontend; penyelesaian dan validasi angka setiap visualisasi masih perlu dikonfirmasi.

Kontribusi individual dirangkum berdasarkan laporan mingguan dan peran yang tercantum di README. Beberapa catatan anggota untuk minggu ke-14 masih kosong, sehingga hal tersebut ditandai sebagai belum dikonfirmasi, bukan dianggap tidak berkontribusi.

## 2. Pekerjaan yang Sudah Dilakukan

### 2.1 Ringkasan kontribusi lima anggota

| Anggota dan peran | Pekerjaan yang tercatat | Status/catatan |
|---|---|---|
| **Jesica Napitupulu — APP / Deployment Engineer** | Menyusun rencana analisis dan kebutuhan variabel, membantu digitalisasi data serta rencana visualisasi. Pada minggu ke-14, menyempurnakan dashboard React, halaman wilayah/waktu, storytelling, informasi data, modul klasifikasi dan evaluasi model, serta memeriksa navigasi dan tampilan. | PR #13 tercatat merged. Laporan minggu ke-14 memperkirakan 8 jam kerja. |
| **Binsar Siregar — ML Engineer** | Laporan minggu ke-13 mencatat pengumpulan data, penyatuan kolom, kunjungan pengumpulan data, input data manual ke Excel, serta pemeriksaan struktur, missing value, dan duplikasi. Tanggung jawab utamanya mencakup feature engineering, pemodelan, tuning, evaluasi, dan pemilihan model. | Laporan minggu ke-14 belum dilengkapi; progres model pada repository perlu dikonfirmasi bersama Binsar. |
| **Febri Silaen — Project Manager** | Mengkoordinasikan timeline, logbook dan milestone. Laporan minggu ke-13 mencatat pengumpulan dan digitalisasi data, pembuatan `etl/validate.py`, pemeriksaan kualitas data, serta penyesuaian milestone; PR #15 terkait validasi data tercatat merged. Minggu ke-14 mencatat draf naskah jurnal JTIIK, 14 rujukan terverifikasi, dan pembaruan informasi target jurnal. | Hasil pada laporan minggu ke-14 masih bertahap: rujukan 14/20, target jurnal menunggu persetujuan, dan bagian hasil model/kesimpulan belum diisi. Estimasi minggu ke-14: 9 jam. |
| **Paulus Manurung — Data Engineer** | Menyiapkan dataset sampel dan dokumentasi deskripsi dataset; laporan mingguan mencatat kontribusi pada PR #9 yang telah merged. Peran utamanya adalah akuisisi data, ETL, warehouse/skema bintang, dan kualitas data. Dokumen pembagian analisis mencantumkannya sebagai PIC usulan analisis antropometri dan nutrisi nomor 06–09 serta 11. | PIC 25 analisis dalam dokumen masih berstatus usulan dan perlu disepakati tim. |
| **Johanna Tampubolon — Data Analyst / Viz Designer** | Laporan minggu ke-13 mencatat persiapan dataset, pemeriksaan struktur data, missing value, duplikasi, format, dan kesiapan untuk ETL. Peran utamanya adalah EDA, desain dashboard, visualisasi, dan storytelling. | Laporan minggu ke-14 belum dilengkapi; hasil EDA dan visualisasi yang sudah diselesaikan perlu dikonfirmasi langsung. |

Rangkuman di atas tidak menyatakan seluruh pekerjaan teknis repository sebagai hasil satu orang. Tanggung jawab peran adalah pembagian kerja tim; catatan pekerjaan individual mengikuti laporan mingguan yang tersedia. Untuk Binsar dan Johanna, laporan minggu ke-14 secara eksplisit masih kosong dan perlu dilengkapi oleh anggota terkait.

### 2.2 Hasil teknis tim yang tersedia

Pekerjaan teknis berikut sudah tersedia di repository. Tabel kontribusi di atas merangkum bukti individual yang tercatat, sedangkan rincian berikut menjelaskan hasil proyek secara bersama.

#### A. Data cleaning dan preprocessing

Komponen preprocessing mencakup:

- Pemuatan data mentah.
- Pemahaman dan profil dataset.
- Verifikasi integritas.
- Pembersihan dan standardisasi nilai.
- Penanganan pencilan.
- Transformasi data.
- Validasi hasil.
- Ekspor dataset akhir dan manifest audit.

Direktori `app/preprocessing/` berisi implementasi modular beserta rangkaian pengujian unit untuk setiap tahap. Laporan pelaksanaan dan spesifikasi terdapat pada `docs/preprocessing/`.

#### B. ETL dan data warehouse

Implementasi ETL tersedia pada `etl/` dan skema warehouse pada `warehouse/`.

Warehouse menggunakan pendekatan skema bintang yang terdiri atas:

- `Fact_ObservasiBalita`
- `Dim_Balita`
- `Dim_Wilayah`
- `Dim_Waktu`
- `Dim_FaktorKesehatan`

Fungsi utama yang sudah tersedia meliputi ekstraksi, transformasi, pemuatan, validasi jumlah data, dan kueri analitik. Lima kueri contoh tersedia pada `warehouse/queries/`.

#### C. Dashboard dan visualisasi

Frontend React berisi 25 komponen analisis serta halaman khusus untuk:

- Profil wilayah.
- Gizi dan antropometri.
- Gejala klinis.
- Kesehatan keluarga.
- Kualitas data.
- Laporan dan bukti analisis.
- Pengelolaan data.

Frontend dapat memanggil API dashboard dan menampilkan KPI, filter wilayah, filter periode, hasil analitik, serta proses unggah/ekspor data.

#### D. API backend

Backend Go menyediakan endpoint dashboard, status warehouse, KPI, data, prediksi, dan informasi model. API juga menangani konfigurasi warehouse serta pembacaan SQLite dalam mode aman.

Backend mencakup pengujian yang memverifikasi endpoint, filter, nilai null, dan skema warehouse.

#### E. Pengembangan model

Model yang tersedia melakukan klasifikasi status diare dari fitur yang disetujui dan tidak menggunakan kolom penentu label sebagai fitur. Validasi menggunakan repeated stratified cross-validation, OOF evaluation, dan nested cross-validation.

Model terpilih adalah `RandomForestClassifier`. Nilai utama pada nested cross-validation adalah:

| Model | F1 macro | Recall Tidak Diare | Precision Tidak Diare | F1 Tidak Diare | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Logistic Regression | 0,8198 | 0,9363 | 0,5749 | 0,7119 | 0,9514 |
| Random Forest | 0,8335 | 0,7903 | 0,6673 | 0,7224 | 0,9514 |
| HistGradientBoosting | 0,7987 | 0,6240 | 0,6960 | 0,6560 | 0,9337 |

Prediksi OOF model terpilih menghasilkan:

- Recall Diare: 0,9233
- Precision Diare: 0,9595
- F1 Diare: 0,9410
- Recall Tidak Diare: 0,7834
- Precision Tidak Diare: 0,6474
- F1 Tidak Diare: 0,7089

Hasil ini menunjukkan model mampu mengenali kelas Diare dengan baik, tetapi performa kelas Tidak Diare perlu dipantau karena dataset tidak seimbang.

#### F. Pengujian otomatis

GitHub Actions menjalankan tiga alur pengujian:

- Pengujian Python dan pemuatan warehouse.
- Pengujian backend Go.
- Pengujian serta build frontend React.

Pengujian ini menjadi bentuk kontrol kualitas untuk memastikan perubahan kode tidak langsung merusak komponen lain.

#### G. Deployment dan infrastruktur

Repository telah dilengkapi:

- Dockerfile untuk frontend, backend, dan model.
- Docker Compose untuk menjalankan ketiga layanan secara terpisah.
- Caddy untuk HTTPS dan Basic Auth pada deployment publik.
- Konfigurasi Railway dan skrip publish.
- Dukungan MongoDB Atlas untuk warehouse produksi.
- Skrip mulai cepat Windows `start-all.bat`.
- Dokumentasi login, konfigurasi, migration, dan pengecekan deployment.

Pada eksperimen lokal, Docker Engine berhasil aktif setelah Docker Desktop dijalankan, ketiga container aktif, model berstatus healthy, warehouse terhubung, dan endpoint lokal merespons HTTP 200.

#### H. Hasil pengujian dan perbaikan grafik pada 16 Desember 2026

Pada menu **Data Visualization → Air, Higiene & Imunisasi**, dua grafik semula menolak seluruh catatan karena hanya mengenali jawaban Ya dan Tidak. Perbaikan mempertahankan setiap kategori sumber secara terpisah, termasuk Sudah dan Belum. Rekap kesehatan keluarga dan laporan menggunakan aturan yang sama.

| Pemeriksaan | Hasil |
|---|---|
| Grafik 16, status diare per kategori | Sudah 376/687 (54,7%) dan Belum 191/343 (55,7%) berlabel Diare. Seluruh 1.030 observasi terhitung. Selisih ini tidak membuktikan efektivitas vaksin. |
| Grafik 17, komposisi per umur | Enam kelompok tampil dengan 1.027 catatan. Kelompok usia 60 bulan berada di bawah ambang tampilan lima catatan. Semua observasi tetap tersimpan. |
| Pengujian | 137 tes frontend lulus. Pengujian Python saat pembaruan data mencatat 434 tes dan 89 subtes lulus. |
| Verifikasi produksi | [Deployment Railway](https://railway.com/project/82d5982c-aac2-4550-9f29-b5671239455f/service/96132d9e-dbce-46f7-b5aa-bd0ece3e38c0?id=5350f46a-a11f-41da-b67e-364ee8f6585e) berhasil. Berkas antarmuka baru terkonfirmasi. Permintaan status tanpa sesi mendapat HTTP 401. Setelah login, status, KPI, informasi model dan prediksi sintetis mendapat HTTP 200. |

![Uji grafik dengan data simulasi yang mereproduksi agregat warehouse](Grafik-Imunisasi-07.png)

Tampilan diuji di Chrome pada lebar 1.580 dan 390 piksel dengan data simulasi yang mengikuti agregat lokal. Pemeriksaan produksi menggunakan status dan KPI. Model tetap menerima usia 0–59 bulan. Kelompok usia 60 bulan memerlukan keputusan pembimbing.

## 3. Milestone yang Sudah Dicapai

| Tahap | Status | Bukti utama |
|---|---|---|
| Persiapan proposal dan pembagian peran | Selesai | `README.md`, `docs/proposal/` |
| Persiapan dataset awal dan dokumentasi | Selesai | `data/documentation/`, laporan Minggu 11–14 |
| Preprocessing dan quality report | Selesai | `app/preprocessing/`, `docs/preprocessing/` |
| EDA dan rencana 25 visualisasi | Selesai sebagai rencana | `docs/analisis/rencana-analisis-diare-balita.md` |
| Implementasi warehouse dan ETL | Selesai | `etl/`, `warehouse/` |
| Pengembangan dashboard | Selesai/berlanjut penyempurnaan | `frontend/` |
| Pengembangan dan evaluasi model | Artefak evaluasi tersedia; kesesuaiannya dengan data final dan naskah perlu dikonfirmasi | `models/`, `models/model_card/`, laporan Minggu 14 Febri |
| Pengujian CI | Selesai | `.github/workflows/ci.yml` |
| Deployment Docker lokal | Terkonfigurasi dan telah pernah diuji berjalan | `docker-compose.yml` |
| Deployment Railway | Aktif dan teruji dengan Atlas | `deploy/railway/`, `.railway/` dan hasil uji di bagian 2.2 H |
| Penyusunan naskah jurnal | Dalam proses penyempurnaan | `paper/draf/`, `paper/README.md` |

## 4. Kendala yang Dihadapi

### Kendala data

- Pada tahap awal, data aktual belum tersedia dan proyek menggunakan data dummy/sampel.
- Pengumpulan data dari sumber pencatatan kesehatan memerlukan digitalisasi manual.
- Beberapa nilai format, kelengkapan, dan konsistensi masih perlu diperiksa kembali.
- Dataset final berjumlah 1.030 baris, sehingga validasi eksternal pada populasi lain belum tersedia.

### Kendala dokumentasi dan koordinasi

- Beberapa laporan mingguan memiliki kolom status, kendala, dan estimasi jam kerja yang belum dilengkapi.
- Pembagian PIC untuk 25 analisis masih merupakan usulan yang perlu disahkan resmi.
- Isi laporan mingguan sudah tercatat, tetapi tidak semua kontribusi individu dapat dikaitkan secara mekanis dengan commit Git.
- Terdapat perbedaan status dataset/model antarartefak: model card repository melaporkan evaluasi pada dataset 1.030 baris, sedangkan laporan Minggu 14 Febri menyebut data model untuk naskah masih dummy dan hasilnya belum tersedia. Tim perlu memastikan artefak mana yang akan dijadikan hasil final.

### Kendala teknis

- Docker Desktop awalnya tidak berjalan, sehingga container dan dashboard belum dapat dijalankan sampai Docker Engine dinyalakan.
- Warehouse lokal dan deployment produksi menggunakan mekanisme penyimpanan yang berbeda, yaitu SQLite dan MongoDB Atlas. Perubahan dataset perlu diselaraskan supaya sumber aktif tidak tertukar.
- Deployment publik membutuhkan autentikasi, domain, DNS, TLS, firewall, dan manajemen kredensial.

### Kendala model

- Dataset tidak seimbang, dengan jumlah kasus Diare jauh lebih banyak daripada Tidak Diare.
- Metrik dari satu dataset belum membuktikan generalisasi pada rumah sakit atau periode lain.
- Beberapa fitur klinis sensitif dan model tidak boleh dipakai sebagai diagnosis tunggal.

## 5. Rencana Pekerjaan ke Depan

### Fase A — Finalisasi data dan validasi

1. Pastikan sumber data resmi sudah disepakati oleh kelompok.
2. Verifikasi kolom dataset terhadap data dictionary dan schema canonical.
3. Lakukan pemetaan ulang kategori yang memiliki format tidak konsisten.
4. Jalankan validasi duplikasi, missing value, rentang nilai, dan relasi antar tabel.
5. Selesaikan perbedaan jumlah kolom antara artefak preprocessing dan schema warehouse.
6. Simpan versi dataset, hash file, dan manifest proses agar semua hasil dapat direproduksi.

**Target:** data final dapat dilacak dari versi sumber sampai dashboard dan model.

### Fase B — Penyelesaian EDA dan 25 visualisasi

1. Konfirmasi PIC resmi untuk 25 analisis melalui issue/PR GitHub.
2. Pastikan setiap visualisasi memiliki definisi penyebut yang jelas.
3. Tambahkan jumlah valid, missing, ukuran sel kecil, dan keterbatasan pada setiap hasil.
4. Samakan logika filter dashboard dengan kueri warehouse.
5. Verifikasi angka visualisasi terhadap hasil langsung dari dataset.
6. Lengkapi interpretasi dan storytelling untuk setiap kelompok analisis.

**Target:** semua analisis dapat dibaca, direproduksi, dan tidak menyimpulkan korelasi sebagai kausalitas.

### Fase C — Peningkatan model

1. Tambahkan evaluasi pada data yang belum pernah dilihat secara terpisah.
2. Gunakan calibration atau penyesuaian ambang prediksi berdasarkan biaya kesalahan.
3. Bandingkan peningkatan performa kelas Tidak Diare.
4. Uji ulang model dengan validasi eksternal atau lintas periode bila data tersedia.
5. Periksa fairness berdasarkan jenis kelamin dan kelompok umur.
6. Dokumentasikan batas penggunaan model sebagai alat bantu skrining.

**Target:** model tidak hanya unggul pada validasi internal, tetapi juga terdokumentasi, aman, dan dapat dijelaskan.

### Fase D — Penguatan produk dan keamanan

1. Perluas login bersama yang sudah aktif di Railway menjadi akun individual sesuai peran.
2. Terapkan role dan pembatasan akses untuk unggah, perubahan warehouse, dan ekspor.
3. Tambahkan audit log untuk impor dan perubahan data.
4. Lindungi data individual dan batasi data mentah pada lingkungan berizin.
5. Tambahkan backup dan prosedur restore warehouse.
6. Lengkapi pengujian deployment lokal dan publik.
7. Pastikan domain, HTTPS, secret, dan environment variable tidak tersimpan di Git.

**Target:** aplikasi siap dipakai oleh pengguna berwenang tanpa membuka endpoint sensitif ke publik.

### Fase E — Deployment produksi

1. Pertahankan Railway sebagai layanan utama dan dokumentasikan langkah pemulihan jika deploy gagal.
2. Pastikan sumber produksi tetap MongoDB Atlas setelah restart. Uji akses baca Compass dari jaringan yang dapat terhubung ke Atlas.
3. Dokumentasikan prosedur backup sebelum impor atau migrasi.
4. Jalankan verifikasi setelah deploy:

   - `docker compose ps` atau status Railway.
   - `/health`
   - `/api/dashboard/status`
   - `/api/dashboard/kpi`
   - proses login.

5. Monitor log, penggunaan resource, dan kegagalan pipeline.
6. Tambahkan deployment staging sebelum perubahan data atau model besar.

**Target:** deployment dapat dipulihkan dan diverifikasi tanpa mengubah data secara diam-diam.

### Fase F — Penyelesaian naskah dan presentasi

1. Sinkronkan hasil EDA, model, dan dashboard dengan naskah.
2. Lengkapi tabel, grafik, dan referensi pada paper.
3. Sesuaikan abstrak, metodologi, hasil, pembahasan, dan kesimpulan.
4. Verifikasi format jurnal target dan dokumentasi author guidelines.
5. Lengkapi bukti verifikasi, etika, hak cipta, dan laporan referensi.
6. Siapkan demo dashboard, diagram arsitektur, dan slide presentasi.
7. Catat risiko, keterbatasan, dan sumber data secara transparan.

**Target:** naskah dan hasil implementasi konsisten sebelum pengumpulan akhir.

### Fase G — Rencana tindak lanjut per anggota

Rencana berikut disusun berdasarkan pembagian peran di README dan status pekerjaan yang tercatat. Ini adalah usulan pembagian kerja ke depan, bukan klaim bahwa anggota sudah menyetujui atau menyelesaikannya.

| Anggota | Fokus tindak lanjut | Hasil yang diharapkan |
|---|---|---|
| **Jesica Napitupulu — APP / Deployment Engineer** | Menyelesaikan pemeriksaan seluruh halaman, alur API/model, pengujian antarmuka, serta dokumentasi dan verifikasi deployment setelah tim menyepakati data final. | Dashboard stabil, seluruh halaman dan navigasi tervalidasi, serta checklist deployment yang dapat diulang. |
| **Binsar Siregar — ML Engineer** | Mengonfirmasi dataset yang dipakai untuk model; menyelesaikan feature engineering, tuning dan evaluasi; merekonsiliasi metrik terhadap model card dan naskah; menilai kinerja kelas minoritas. | Model dan metrik final yang reproducible, evaluasi kelas per kelas, serta ringkasan keterbatasan model. |
| **Febri Silaen — Project Manager** | Memperbarui timeline, issue, PIC dan logbook; melengkapi rujukan hingga target; mengonfirmasi jurnal dengan dosen; menyelaraskan naskah dengan hasil data/EDA/model yang telah disetujui tim. | Rencana kerja dan pembagian tugas yang disahkan, naskah dengan hasil final, serta laporan mingguan lengkap. |
| **Paulus Manurung — Data Engineer** | Memfinalisasi data dictionary dan schema canonical, memeriksa alur ETL dan warehouse, memastikan validasi serta versi/hash data tercatat, dan mendukung pemeriksaan angka dashboard. | Dataset dan warehouse tervalidasi, dokumentasi skema dan lineage yang konsisten, serta prosedur pemuatan/backup yang jelas. |
| **Johanna Tampubolon — Data Analyst / Viz Designer** | Melengkapi EDA dan interpretasi; mengonfirmasi PIC analisis; menguji penyebut, nilai hilang, filter, dan angka visualisasi terhadap dataset; menyusun storytelling yang sesuai bukti. | Hasil EDA dan visualisasi yang dapat direproduksi, definisi metrik yang konsisten, serta interpretasi dan keterbatasan yang jelas. |

**Pekerjaan bersama:** seluruh anggota menyetujui dataset final dan sumber kebenaran metrik, meninjau privasi data, serta mengesahkan pembagian analisis dan tenggat sebelum rilis.

## 7. Prioritas Minggu Berikutnya

| Prioritas | Pekerjaan | Output |
|---|---|---|
| 1 | Finalisasi dan verifikasi dataset resmi | Dataset, hash, manifest, dan quality report final |
| 2 | Konfirmasi pembagian tugas dan PIC 25 analisis | Issue/PR resmi serta penanggung jawab yang jelas |
| 3 | Rekonsiliasi angka dashboard, EDA, warehouse, dan model | Laporan validasi angka lintas komponen |
| 4 | Penyelesaian naskah metode dan hasil | Draf naskah versi final |
| 5 | Pemisahan hak akses dan pembatasan endpoint | Matriks izin baca, unggah dan ekspor serta hasil uji akun |
| 6 | Verifikasi deployment dan dokumentasi operasional | Checklist deploy dan bukti endpoint aktif |

## 8. Risiko dan Mitigasi

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Data aktual belum lengkap atau tidak valid | Analisis dan model tidak dapat dipertanggungjawabkan | Freeze versi, quality gate, dan approval data sebelum pemuatan |
| Status data model berbeda antara model card dan laporan mingguan | Hasil yang dimasukkan ke naskah dapat berasal dari dataset yang berbeda | Cocokkan hash dataset, metadata model, laporan anggota, dan tabel naskah; minta persetujuan tim atas satu hasil final |
| Dataset tidak seimbang | Kelas minoritas sulit diprediksi | Threshold tuning, balanced metric, external validation |
| Perubahan sumber warehouse | Dashboard menampilkan data lama atau salah | Dokumentasikan backend aktif, cache refresh, dan health check |
| Kredensial bocor | Data kesehatan dapat diakses pihak tidak berwenang | Gunakan secret manager, akses minimal, rotasi kredensial |
| Kontribusi anggota tidak terdokumentasi | Sulit menyusun laporan individu dan penilaian proyek | Gunakan issue/PR, commit log, dan laporan mingguan terstandar |
| Model dianggap sebagai diagnosis | Risiko penggunaan klinis yang tidak tepat | Label model sebagai skrining dan tampilkan disclaimer |
| Deployment domain/HTTPS gagal | Layanan tidak dapat diakses aman | Checklist DNS/firewall/TLS serta staging sebelum produksi |

## 9. Kesimpulan

Pekerjaan Kelompok 07 mencakup persiapan dan dokumentasi data, validasi, ETL dan warehouse, pemodelan, dashboard, pengujian, penulisan naskah, serta konfigurasi deployment. Lima anggota memiliki tanggung jawab berbeda dan kontribusi yang tercatat dalam laporan mingguan; beberapa aktivitas, khususnya laporan Minggu 14 Binsar dan Johanna, masih harus dikonfirmasi sebelum laporan ini dijadikan laporan final.

Langkah berikutnya adalah menyatukan versi dataset dan hasil model yang menjadi acuan, melengkapi EDA dan visualisasi, memperkuat keamanan aplikasi, memfinalisasi naskah, serta memvalidasi deployment. Pembagian rencana tindak lanjut per anggota di atas perlu disepakati dan dicatat bersama.

## 10. Referensi dalam Repository

- `README.md`
- `data/documentation/deskripsi_dataset_diare_balita.md`
- `app/preprocessing/`
- `etl/`
- `warehouse/`
- `frontend/`
- `backend/`
- `models/model_card/model-card.md`
- `docs/analisis/rencana-analisis-diare-balita.md`
- `docs/analisis/pembagian-tugas-analisis-diare-balita.md`
- `docker-compose.yml`
- `.github/workflows/ci.yml`
- `reports/weekly/`
