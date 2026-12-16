# Panduan Dashboard dan Persiapan Tanya Jawab Progres

Dokumen ini merangkum isi dashboard analisis diare balita, data yang digunakan,
penjelasan seluruh visualisasi, dan contoh jawaban untuk pertanyaan dosen saat
pengecekan progres. Jawaban perlu disesuaikan dengan pekerjaan dan hasil uji
terbaru tim.

## 1. Gambaran umum

Dashboard membantu pengguna membaca data observasi balita dari beberapa sisi:
profil dan wilayah, antropometri dan pola makan, kesehatan keluarga, gejala dan
pemeriksaan, serta kualitas pencatatan. Dashboard bersifat analitik deskriptif.
Modul klasifikasi merupakan bagian terpisah yang menggunakan model machine
learning sebagai alat bantu skrining, bukan sebagai diagnosis.

Pada halaman Overview, dashboard menampilkan total catatan, jumlah balita unik,
kelengkapan tanggal diagnosis, rata-rata umur, rata-rata berat badan, tren
catatan diagnosis, dan komposisi status diare. Visualisasi analitik utama
berjumlah 25.

## 2. Sumber dan jenis data

Data bersumber dari warehouse yang dibentuk melalui preprocessing dan ETL.
Warehouse menggunakan skema bintang dengan tabel fakta `Fact_ObservasiBalita`
serta dimensi balita, wilayah, waktu, dan faktor kesehatan. Setiap baris fakta
mewakili satu observasi; satu balita dapat memiliki lebih dari satu catatan.

Workbook sumber memiliki 21 kolom. Endpoint dashboard mengirimkan 20 kolom
analitik berikut ke frontend; `ID BALITA` tidak disertakan.

| Kelompok | Kolom yang dianalisis |
|---|---|
| Profil dan wilayah | Umur (bulan), Jenis Kelamin, Kabupaten, Kecamatan |
| Antropometri | BB (kg), TB (cm) |
| Pola makan | Jenis makanan dalam 24 jam terakhir, Frekuensi makan dalam 24 jam terakhir |
| Kesehatan keluarga | Sumber Air, Pengelolaan Air (Dimasak), Cuci tangan, Imunisasi Rotavirus |
| Gejala | Frekuensi BAB 24 jam, Bentuk feses |
| Waktu dan pemeriksaan | Tgl Diagnosa, TD, RR, Suhu, SpO2 |
| Label | Status Diare |

ID balita hanya digunakan di backend bila diperlukan untuk relasi atau
perhitungan. Pengecualian ID dari respons dashboard membantu mengurangi
paparan identifier. Rincian struktur dan pemetaan kolom tersedia di
[`warehouse/ddl/schema.sql`](../../warehouse/ddl/schema.sql),
[`app/preprocessing/schema.yaml`](../../app/preprocessing/schema.yaml), dan
[`frontend/src/services/api.js`](../../frontend/src/services/api.js).

## 3. Filter, KPI, dan keluaran

Filter analitik meliputi kabupaten, kecamatan, periode diagnosis, kelompok
umur, dan jenis kelamin. Pencarian dapat digunakan untuk menelusuri wilayah.
Periode yang tersedia mencakup semua data, 30 hari, 6 bulan, dan 12 bulan,
dengan acuan tanggal diagnosis lengkap terbaru.

KPI Overview:

- **Total catatan:** jumlah observasi pada cakupan yang dipilih.
- **Balita unik:** jumlah ID balita berbeda yang dihitung backend.
- **Kelengkapan tanggal:** jumlah dan persentase catatan dengan tanggal
  diagnosis lengkap.
- **Rata-rata umur** dan **rata-rata berat badan:** nilai rata-rata dari data
  yang tersedia pada cakupan tersebut.

Bagian laporan menyediakan cetak/simpan PDF yang mengikuti filter aktif serta
ekspor CSV dataset warehouse tanpa ID balita. Data yang diunggah untuk
Data Management dapat dipratinjau; aksi pemuatan mengganti warehouse aktif,
bukan menambahkan baris. Unggahan dataset tidak melatih ulang model.

## 4. Penjelasan setiap visualisasi

### A. Overview

| No. | Visualisasi dan data | Bentuk diagram | Cara membaca |
|---|---|---|---|
| 1 | **Komposisi status diare** — jumlah catatan Diare dan Tidak Diare yang valid. | Batang horizontal. | Panjang batang menunjukkan jumlah catatan; label menampilkan persentase dari status valid. Status kosong/tidak valid dilaporkan terpisah. |
| 22 | **Jumlah catatan menurut waktu diagnosis** — jumlah status Diare dan Tidak Diare per bulan dan tahun dari tanggal lengkap. | Grafik garis dua seri. | Sumbu waktu menunjukkan bulan diagnosis dan sumbu nilai menunjukkan jumlah catatan. Titik/garis terputus untuk periode tanpa data valid atau yang disembunyikan. |

### B. Profil dan wilayah

| No. | Visualisasi dan data | Bentuk diagram | Cara membaca |
|---|---|---|---|
| 2 | **Sebaran umur dan status diare** — jumlah catatan Diare dan Tidak Diare per kelompok umur. | Batang horizontal dua arah. | Dua status ditampilkan berhadapan dengan skala jumlah yang sama agar kelompok umur mudah dibandingkan. |
| 3 | **Komposisi status menurut jenis kelamin** — proporsi kedua status dalam setiap kelompok jenis kelamin. | Batang horizontal bertumpuk 100%. | Setiap batang mewakili satu kelompok jenis kelamin; segmen menunjukkan proporsi Diare dan Tidak Diare dalam kelompok tersebut. |
| 4 | **Sebaran observasi per kabupaten** — jumlah catatan Diare dan Tidak Diare per kabupaten. | Batang horizontal bertumpuk berdasarkan jumlah. | Panjang total menunjukkan jumlah catatan valid per kabupaten; bagian batang membedakan status. |
| 5 | **Peringkat catatan diare per kecamatan** — jumlah catatan Diare per pasangan kabupaten dan kecamatan. | Batang horizontal berperingkat. | Wilayah diurutkan menurut jumlah catatan Diare. Tampilan awal memprioritaskan hingga 10 wilayah dan dapat diperluas. |

### C. Antropometri dan pola makan

| No. | Visualisasi dan data | Bentuk diagram | Cara membaca |
|---|---|---|---|
| 6 | **Berat badan menurut umur** — median serta rentang kuartil BB per umur dan jenis kelamin. | Plot titik median dengan garis rentang Q1–Q3. | Bentuk/warna membedakan jenis kelamin; titik menunjukkan median dan garis menunjukkan kuartil bawah hingga atas. |
| 7 | **Tinggi badan menurut umur** — median serta rentang kuartil TB per umur dan jenis kelamin. | Plot titik median dengan garis rentang Q1–Q3. | Dibaca seperti grafik berat badan, tetapi nilai yang ditampilkan adalah tinggi badan. |
| 8 | **Antropometri menurut umur dan status diare** — distribusi BB atau TB, dapat dipilih, per kelompok umur dan status. | Box plot. | Kotak menunjukkan Q1–Q3, garis di dalam kotak adalah median, dan whisker mengikuti aturan Tukey 1,5 IQR. |
| 9 | **Pola jenis makanan menurut umur** — proporsi jenis makanan yang dicatat dalam 24 jam terakhir pada tiap kelompok umur. | Heatmap berbentuk tabel. | Warna sel menunjukkan proporsi kategori makanan dalam kelompok umur; sel dapat dipilih untuk melihat jumlah dan penyebutnya. |
| 10 | **Komposisi status diare menurut jenis makanan** — proporsi Diare dan Tidak Diare pada tiap kategori makanan. | Batang horizontal bertumpuk 100%. | Setiap batang adalah kategori makanan; segmennya menunjukkan komposisi status di kategori tersebut. |
| 11 | **Frekuensi makan dan status diare** — perbandingan kedua status pada tiap frekuensi makan dalam 24 jam. | Batang horizontal berpasangan. | Setiap kategori frekuensi memiliki batang Diare dan Tidak Diare; tampilan dapat diubah antara jumlah dan proporsi. |

### D. Air, higiene, dan imunisasi

| No. | Visualisasi dan data | Bentuk diagram | Cara membaca |
|---|---|---|---|
| 12 | **Sumber air dan status diare** — komposisi status pada tiap kategori sumber air. | Batang horizontal bertumpuk 100%. | Segmen menunjukkan proporsi Diare dan Tidak Diare dalam tiap kategori sumber air. |
| 13 | **Pengelolaan air minum dan status diare** — status menurut apakah air minum dimasak. | Batang horizontal berpasangan. | Membandingkan jumlah atau proporsi kedua status untuk jawaban Ya dan Tidak. |
| 14 | **Kebiasaan cuci tangan dan status diare** — komposisi status menurut jawaban kebiasaan cuci tangan. | Batang vertikal bertumpuk 100%. | Setiap kolom mewakili kategori jawaban; tinggi segmen menunjukkan proporsi status dalam kelompok itu. |
| 15 | **Kombinasi praktik higiene** — proporsi catatan Diare pada kombinasi air dimasak dan cuci tangan. | Heatmap matriks. | Baris dan kolom membentuk kombinasi praktik; warna menunjukkan proporsi Diare. Sel kecil dapat disembunyikan sesuai aturan privasi. |
| 16 | **Imunisasi rotavirus dan status diare** — komposisi status pada tiap kategori imunisasi. | Batang horizontal bertumpuk 100%. | Pada data aktif, 376 dari 687 catatan Sudah dan 191 dari 343 catatan Belum berlabel Diare. Hasil ini bersifat deskriptif. |
| 17 | **Imunisasi rotavirus menurut umur** — proporsi jawaban dalam setiap kelompok umur. | Kolom vertikal bertumpuk 100%. | Dari 1.030 catatan, 1.027 ditampilkan. Kelompok kecil disembunyikan. Jawaban Sudah, Belum, Ya dan Tidak tetap terpisah jika muncul bersama. |

### E. Gejala dan pemeriksaan

| No. | Visualisasi dan data | Bentuk diagram | Cara membaca |
|---|---|---|---|
| 18 | **Frekuensi BAB dan status diare** — jumlah frekuensi BAB dalam 24 jam, dibandingkan menurut status. | Batang vertikal berkelompok. | Dua batang pada tiap frekuensi mewakili Diare dan Tidak Diare. Pilihan tampilan mengubah nilai antara jumlah dan proporsi. |
| 19 | **Bentuk feses dan status diare** — komposisi status pada kategori bentuk feses. | Batang horizontal bertumpuk 100%. | Setiap batang adalah kategori bentuk feses; segmennya menunjukkan proporsi status. |
| 20 | **Bentuk feses dan frekuensi BAB** — jumlah catatan untuk setiap kombinasi bentuk feses dan frekuensi BAB. | Heatmap matriks. | Baris menunjukkan bentuk feses, kolom menunjukkan frekuensi BAB, dan intensitas warna menunjukkan jumlah catatan. |
| 21 | **Suhu tubuh menurut status diare** — distribusi nilai suhu yang tercatat untuk masing-masing status. | Box plot horizontal. | Kotak menunjukkan Q1–Q3, garis menunjukkan median, dan whisker menunjukkan rentang statistik. Satuan suhu pada sumber belum dikonfirmasi. |

### F. Kualitas pencatatan

| No. | Visualisasi dan data | Bentuk diagram | Cara membaca |
|---|---|---|---|
| 23 | **Kelengkapan tanggal menurut status diare** — komposisi presisi tanggal diagnosis pada tiap status. | Batang horizontal bertumpuk 100%. | Tiap batang mewakili status; segmen membandingkan kelengkapan/presisi tanggal dalam kelompok tersebut. |
| 24 | **Kelengkapan kolom dataset** — persentase nilai kosong untuk setiap kolom sumber. | Batang horizontal nilai kosong. | Kolom diurutkan dari persentase kosong tertinggi; tampilan dapat diperluas untuk melihat semua kolom. |
| 25 | **Perbandingan proporsi diare pada faktor kesehatan keluarga** — proporsi Diare pada kategori faktor keluarga yang dibandingkan. | Diagram titik pada skala 0–100%. | Posisi titik menunjukkan proporsi Diare untuk kategori faktor; jumlah catatan dan penyebut dapat dilihat pada detail. |

## 5. Batasan interpretasi

- Grafik dashboard menggambarkan **catatan dalam dataset**, bukan otomatis jumlah
  kasus baru, prevalensi, atau risiko populasi.
- Perbedaan antar-kategori tidak membuktikan hubungan sebab-akibat.
- Berat/tinggi mentah bukan klasifikasi status gizi. Box plot dan flag IQR
  merupakan ringkasan statistik, bukan batas klinis.
- Data sumber dapat memiliki nilai kosong, kategori tidak dikenal, atau tanggal
  dengan presisi berbeda. Kelompok kecil tertentu dapat disembunyikan untuk
  menjaga privasi.
- Model prediksi adalah alat bantu skrining, bukan diagnosis klinis.
- Dataset training model tidak seimbang; performa perlu dilihat per kelas dan
  tidak hanya berdasarkan akurasi.

## 6. Contoh pertanyaan dosen dan jawaban

### 1. Apa tujuan proyek ini?

“Proyek ini menganalisis data observasi balita untuk melihat pola status diare,
karakteristik balita, dan faktor kesehatan yang tercatat. Sistem juga memiliki
model machine learning sebagai alat bantu skrining risiko.”

### 2. Masalah apa yang ingin diselesaikan?

“Data kesehatan terdiri dari banyak variabel sehingga sulit dibaca secara
bersamaan. Dashboard menyajikan ringkasan dan visualisasi agar pola data lebih
mudah ditelusuri.”

### 3. Apa saja bagian utama dashboard?

“Bagian analitiknya meliputi Overview, Profil dan Wilayah, Antropometri dan
Pola Makan, Air/Higiene/Imunisasi, Gejala dan Pemeriksaan, serta Kualitas
Pencatatan. Tersedia juga laporan, manajemen data, dan modul klasifikasi.”

### 4. Apa progres yang sudah terlihat?

“Di repository sudah tersedia struktur dashboard dan visualisasi, filter,
endpoint pembacaan data, warehouse, preprocessing/ETL, serta modul model.
Kami akan menunjukkan fitur yang sudah diuji dan menyampaikan bagian yang
masih perlu penyempurnaan.”

### 5. Dari mana data dashboard diperoleh?

“Dashboard membaca data dari warehouse. Data sumber diproses melalui
preprocessing dan ETL sebelum digunakan oleh API dashboard.”

### 6. Data apa saja yang dianalisis?

“Data mencakup umur, jenis kelamin, kabupaten/kecamatan, berat dan tinggi
badan, pola makan, air dan higiene, imunisasi, gejala, tanggal diagnosis,
tanda vital, serta status diare.”

### 7. Apakah satu baris data berarti satu balita?

“Tidak selalu. Satu baris mewakili satu observasi. Balita yang sama dapat
memiliki lebih dari satu catatan, jadi jumlah catatan berbeda dari jumlah
balita unik.”

### 8. Mengapa ID balita tidak ditampilkan?

“ID diperlukan di backend untuk relasi atau perhitungan, tetapi tidak dikirim
ke frontend. Tujuannya mengurangi paparan identifier pada dashboard.”

### 9. Bagaimana data diproses sebelum masuk dashboard?

“Data diperiksa, dibersihkan, dan distandardisasi, kemudian dimuat ke
warehouse. Unggahan dapat dipratinjau sebelum dimuat. Proses pemuatan
mengganti data aktif, bukan menambahkan baris.”

### 10. Mengapa menggunakan skema bintang?

“Skema bintang memisahkan observasi pada tabel fakta dari konteks balita,
wilayah, waktu, dan faktor kesehatan pada tabel dimensi. Struktur ini
mendukung kueri analitik dashboard.”

### 11. Diagram apa yang digunakan dan mengapa?

“Kami menggunakan grafik garis untuk tren waktu, batang untuk perbandingan
kategori, box plot untuk distribusi nilai numerik, heatmap untuk kombinasi
kategori, dan diagram titik untuk membandingkan proporsi.”

### 12. Filter apa yang tersedia?

“Filter analitik meliputi kabupaten, kecamatan, periode diagnosis, kelompok
umur, dan jenis kelamin. Pencarian juga dapat membantu menemukan wilayah.”

### 13. Apa arti KPI di Overview?

“KPI merangkum jumlah catatan, balita unik, kelengkapan tanggal diagnosis,
rata-rata umur, dan rata-rata berat badan dalam cakupan yang dipilih.”

### 14. Apakah proporsi diare sama dengan prevalensi?

“Tidak. Proporsi di dashboard menggambarkan komposisi label dalam catatan
dataset. Angka tersebut tidak otomatis mewakili prevalensi atau risiko
seluruh populasi.”

### 15. Apakah dashboard dan model prediksi melakukan hal yang sama?

“Tidak. Dashboard menyajikan analisis deskriptif. Model menghitung prediksi
berdasarkan fitur masukan dan hasilnya hanya alat bantu skrining, bukan
diagnosis.”

### 16. Fitur apa yang digunakan model dan mengapa ada variabel yang dikeluarkan?

“Model menggunakan 15 fitur, termasuk umur, jenis kelamin, antropometri,
pola makan, faktor air/higiene, imunisasi, dan beberapa pengukuran klinis.
Frekuensi BAB dan bentuk feses tidak digunakan sebagai fitur karena berkaitan
langsung dengan penentuan status diare dan berisiko menyebabkan kebocoran
target.”

### 17. Bagaimana model dipilih dan dievaluasi?

“Beberapa kandidat model dibandingkan dengan validasi silang dan F1 macro
sebagai kriteria pemilihan utama. Dokumentasi mencatat Random Forest sebagai
model terpilih. F1 macro pada pencarian model adalah 0,8293 ± 0,0253;
nested cross-validation melaporkan 0,8335 ± 0,0251. Keduanya berasal dari
rancangan evaluasi berbeda.”

### 18. Bagaimana tim menangani data yang tidak seimbang?

“Dataset training yang didokumentasikan memiliki lebih banyak label Diare
daripada Tidak Diare. Karena itu, evaluasi tidak hanya melihat akurasi, tetapi
juga F1 macro dan metrik masing-masing kelas.”

### 19. Apa keterbatasan analisis saat ini?

“Hasil bergantung pada kualitas dan cakupan dataset. Visualisasi bersifat
deskriptif dan tidak membuktikan sebab-akibat. Evaluasi model pada dataset
yang tersedia juga belum menjamin performa yang sama pada populasi atau
periode lain.”

### 20. Apa langkah lanjutan yang perlu dilakukan?

“Kami perlu menguji alur dashboard dengan data terbaru, memastikan hasil
filter dan KPI konsisten, memeriksa kualitas data, serta mengevaluasi
keterbatasan model sebelum menarik kesimpulan.”

## 7. Referensi proyek

- [Dokumentasi backend dan model](./BACKEND_AND_MODEL.md)
- [Definisi KPI dashboard](../data-dictionary/dashboard-kpi-definitions.md)
- [Skema warehouse](../../warehouse/ddl/schema.sql)
- [Skema data preprocessing](../../app/preprocessing/schema.yaml)
- [Pemetaan kolom dan API dashboard](../../frontend/src/services/api.js)
