# Rencana Analisis Dataset Diare Balita — 25 Visualisasi

**Kelompok:** 07 — Data Analitik & Data Science
**Issue:** #25 (M5)
**Status:** Rencana M5 berdasarkan dataset final repository; keputusan dataset dikonfirmasi kelompok; keputusan klinis dan implementasi tertentu masih pending
**Judul proyek:** Analisis Risiko Kejadian Diare Akut pada Balita Berdasarkan Faktor Gizi dan Kesehatan Keluarga
**Dataset resmi:** `data/raw/dataset_diare_balita_FINAL_ID_ANK.xlsx`
**Sheet utama:** `Data Gabungan`
**Sheet pendukung sumber pengumpulan:** Tidak tersedia; tidak digunakan dalam rencana ini.
**Acuan penyusunan:** Dataset final repository, schema preprocessing, data dictionary, serta keputusan kelompok M5.

## 1. Tujuan dan ruang lingkup

Dokumen ini menyelaraskan pertanyaan analitik, variabel, metode perhitungan, dan jenis grafik dengan dataset final resmi. Tepat 25 analisis dipertahankan. M5 mendokumentasikan rencana; pelaksanaan EDA dan dashboard dilakukan pada tahap berikutnya. Dokumen ini tidak menetapkan hasil penelitian, hubungan sebab-akibat, prevalensi populasi, atau fitur model.

## 2. Dataset dan hasil pemeriksaan awal

Dataset sumber yang digunakan adalah workbook resmi di repository. Dataset ini memiliki satu sheet `Data Gabungan`, 1.030 baris dan 21 kolom. SHA-256 sumber resmi: `e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9`. Workbook versi sebelumnya dan sheet/pemetaan sumber pengumpulan yang tidak ada pada dataset resmi tidak digunakan.

| Pemeriksaan | Hasil awal |
|---|---:|
| Observasi / kolom utama | 1.030 / 21 |
| ID non-missing unik / duplikasi ID | 1.030 / 0 |
| Status Diare / Tidak Diare | 873 / 157 |
| Kabupaten belum tercatat | 26 |
| Kecamatan kosong | 13 |
| Tanggal lengkap / hanya bulan / kosong | 788 / 121 / 121 |
| Sel kosong pada masing-masing TD, RR, Suhu, SpO2 | 121 |
| TD berupa titik yang dinormalisasi sebagai missing saat cleaning | 1 |
| Observasi umur 60 bulan (cakupan masih perlu konfirmasi) | 3 |
| Sumber pengumpulan | Tidak tersedia; tidak dihitung atau diturunkan |

Angka missing di atas merujuk pada pembacaan sumber mentah: 644 sel. Cleaning menormalisasi satu placeholder TD menjadi missing, sehingga berkas CSV yang terlacak memiliki 645 missing (TD 122). Perbedaan ini bukan perubahan jumlah baris. Audit bersifat agregat dan tidak menampilkan nilai ID, tanggal, atau rekam individual.

### Dependensi preprocessing untuk M6

Schema/data dictionary terbaru menetapkan keluaran canonical 26 kolom, sedangkan CSV dan XLSX preprocessing yang saat ini terlacak masih memiliki 21 kolom sumber. Laporan Phase 3.10 mencatat kandidat canonical dibuat sementara untuk verifikasi dan dibersihkan sesudahnya. Ketidaksesuaian artefak ini **bukan perubahan dataset mentah dan bukan alasan untuk menambah kolom sumber pada M5**. Sebelum implementasi M6, kelompok perlu menetapkan artefak canonical 26 kolom yang dipakai atau menjalankan pipeline resmi dan merekonsiliasinya dengan schema. Rencana M5 tetap menyebut kolom sumber asli dan definisi turunan yang disetujui.

### 2.1 Kolom sumber (nama persis)

1. `ID BALITA`
2. `Umur (bulan)`
3. `Jenis Kelamin`
4. `Kabupaten`
5. `Kecamatan`
6. `BB (kg)`
7. `TB (cm)`
8. `Jenis makanan dalam 24 jam terakhir`
9. `Frekuensi makan dalam 24 jam terakhir`
10. `Sumber Air`
11. `Pengelolaan Air (Dimasak)`
12. `Cuci tangan`
13. `Imunisasi Rotavirus`
14. `Frekuensi BAB 24 jam`
15. `Bentuk feses`
16. `Tgl Diagnosa`
17. `TD`
18. `RR`
19. `Suhu`
20. `SpO2`
21. `Status Diare`

### 2.2 Kontrak variabel turunan dan prasyarat

Nama berikut adalah konsep, bukan klaim bahwa kolom tersebut sudah tersedia pada CSV hasil preprocessing. Cocokkan nama aktual dengan schema dan data dictionary repository. Variabel turunan hanya dibuat di lapisan pengolahan yang disepakati, tidak dengan mengedit raw Excel.

| Konsep | Sumber dan definisi |
|---|---|
| Sumber pengumpulan | Tidak tersedia pada dataset final. Tidak dibuat melalui join, ID, wilayah, atau asumsi lain dan tidak digunakan untuk analisis. |
| Kelompok umur | 0–5, 6–11, 12–23, 24–35, 36–47, 48–59 bulan. Umur 60 bulan dipisahkan dengan status NEEDS CONFIRMATION tentang cakupan populasi; umur kosong/tidak valid terpisah. Tidak menghapus observasi otomatis. |
| Kategori makanan | Pertahankan kategori asli atau pemetaan yang terdokumentasi; satu kategori per catatan sesuai definisi yang disepakati. Tidak mengubah catatan konsumsi 24 jam menjadi riwayat ASI eksklusif. |
| Sumber air harmonis | Terapkan mapping yang disetujui dalam data dictionary: `PDAM` → `Air PDAM`, `Sumur` → `Air sumur`; `Air sumur terlindungi` tetap terpisah. `Sumber Air` adalah jenis sumber air rumah tangga, bukan sumber pengumpulan data. |
| Status imunisasi harmonis | Mapping `Ya/Tidak` menjadi `Sudah/Belum` berstatus NEEDS CONFIRMATION. Jangan menggabungkan kategori sebelum arti pertanyaan sumber disetujui. |
| Presisi tanggal | Lengkap (tanggal/bulan/tahun valid), hanya bulan, kosong, tidak valid. Parse tanggal lengkap menggunakan format DD/MM/YYYY dengan validasi kalender; untuk tipe tanggal asli Excel, pertahankan tanggal yang valid. Jangan imputasi tahun atau tanggal. |
| Bulan-tahun diagnosis | YYYY-MM hanya dari tanggal lengkap yang valid; tidak mewakili bulan pengukuran atau pengumpulan data. |
| Validitas antropometri | Terapkan aturan teknis schema yang tersedia; tampilkan missing dan flag IQR secara terpisah. Batas klinis/standar antropometri berstatus NEEDS CONFIRMATION. Jangan menyimpulkan z-score atau status gizi dan jangan menghapus nilai hanya karena flag statistik. |
| Wilayah | Gunakan nilai kabupaten/kecamatan sebagaimana tercatat dan kategori missing terpisah. Validasi nama terhadap referensi wilayah resmi berstatus NEEDS CONFIRMATION; jangan menyatakan wilayah telah tervalidasi. |

### 2.3 Aturan perhitungan dan interpretasi bersama

- Satu baris = satu observasi pencatatan. `ID BALITA` adalah kode baris incremental; unik sebagai kode pencatatan tidak membuktikan anak unik. Jangan menghitung prevalensi atau jumlah balita unik; jangan menyebut seluruh baris sebagai kunjungan tanpa konfirmasi.
- D = jumlah observasi berstatus Diare; T = jumlah Tidak Diare; n = D + T pada kelompok yang dibandingkan. Proporsi Diare = 100 × D/n; jika n = 0, tampilkan N/A, bukan 0%. Tampilkan n, D dan T untuk grafik proporsi; kategori/status tidak valid atau kosong dilaporkan terpisah.
- Untuk persentase kategori selain status diare, gunakan penyebut catatan variabel yang valid dalam kelompok; laporkan jumlah tidak valid/kosong. Filter dan penyebut harus dijelaskan.
- Filter hanya menggunakan kolom yang tersedia pada dataset final, seperti wilayah, umur, jenis kelamin, atau `Sumber Air` bila relevan. `Sumber Air` berarti jenis air yang digunakan, bukan sumber pengumpulan. Jangan biarkan filter status mengubah penyebut pada grafik perbandingan dua status tanpa label dan penjelasan; tampilkan kedua status pada grafik proporsi.
- Data ekstrem/tidak valid dipisahkan sesuai aturan preprocessing. Jangan mengganti nilai kosong dengan nol, menebak lokasi, atau menghapus nilai hanya karena terlihat ekstrem.
- `Frekuensi BAB 24 jam` dan `Bentuk feses` hanya untuk EDA/dashboard gejala dan audit label. Keduanya dikecualikan dari fitur model risiko karena berpotensi menyebabkan target leakage; definisi label tetap perlu dikonfirmasi. Tanda vital juga bukan otomatis fitur risiko sebelum kejadian.
- Proporsi dalam dataset adalah komposisi catatan, bukan prevalensi populasi. Status Diare adalah label sumber; definisinya sebagai diare akut dan urutan waktunya terhadap faktor yang dicatat berstatus NEEDS CONFIRMATION.
- Dashboard data kesehatan anak menggunakan agregasi yang aman; jangan menaruh CSV individual di folder publik, jangan menampilkan ID, dan sepakati ambang penyembunyian sel kecil serta aturan filter untuk mencegah identifikasi kembali. Grafik titik mentah hanya untuk EDA internal yang berizin. Sel yang disembunyikan berbeda dari data kosong.
- Angka di bagian 2 merupakan audit agregat dataset resmi, bukan hasil analisis. Seluruh hasil grafik harus dihitung dari versi data yang disepakati untuk M6 dan direkonsiliasi dengan schema canonical. Tidak ada kesimpulan hasil yang dibuat sebelum perhitungan.

## 3. Spesifikasi 25 analisis

### A. Ringkasan dan karakteristik observasi (5)

#### Analisis 01 — Distribusi status diare pada dataset final

- **Kolom asli:** `ID BALITA`, `Status Diare`.
- **Pertanyaan analitik:**
  - Berapa catatan valid pada masing-masing label status?
  - Berapa proporsi setiap label dari seluruh catatan dengan status valid?
- **Metode perhitungan:** Hitung catatan per label status. Persentase status = 100 × jumlah catatan pada status / jumlah seluruh catatan dengan status valid. Laporkan n dan penyebut.
- **Jenis visualisasi:** Bar chart horizontal; satu batang per status, panjang = jumlah catatan, label menampilkan n dan persentase dari seluruh status valid.
- **Alasan pemilihan grafik:** Bar chart membandingkan frekuensi kategori secara langsung dan memperlihatkan ukuran kelas tanpa mengandaikan kelompok atau sumber yang tidak tersedia.
- **Batasan interpretasi:** Menunjukkan komposisi label dalam dataset, bukan prevalensi populasi atau risiko.

#### Analisis 02 — Distribusi kelompok umur dan status diare

- **Kolom asli:** `Umur (bulan)`, `Status Diare`.
- **Prasyarat/variabel turunan:** Kelompok umur; umur 60 bulan dipisahkan sampai cakupan populasi dikonfirmasi.
- **Pertanyaan analitik:**
  - Kelompok umur mana yang paling banyak tercatat?
  - Bagaimana distribusi kedua status pada kelompok umur?
- **Metode perhitungan:** Hitung jumlah setiap kombinasi kelompok umur dan status; gunakan tanda negatif hanya untuk posisi batang Tidak Diare, label tetap positif.
- **Jenis visualisasi:** Diverging horizontal bar (mirip piramida); umur berurutan pada Y, jumlah Diare di kanan dan Tidak Diare di kiri; label absolut positif.
- **Alasan pemilihan grafik:** Batang berlawanan memperlihatkan distribusi umur pada dua kelompok status secara serentak.
- **Batasan interpretasi:** Jumlah tidak sama dengan risiko menurut umur. Tiga catatan berumur 60 bulan ditampilkan terpisah; perlakuan cakupan tetap NEEDS CONFIRMATION.

#### Analisis 03 — Distribusi jenis kelamin menurut status diare

- **Kolom asli:** `Jenis Kelamin`, `Status Diare`, `ID BALITA`.
- **Prasyarat/variabel turunan:** Tidak ada; gunakan kategori jenis kelamin yang tercatat.
- **Pertanyaan analitik:**
  - Bagaimana komposisi status pada laki-laki dan perempuan?
  - Bagaimana komposisi status pada setiap kategori jenis kelamin?
- **Metode perhitungan:** Tabulasi jenis kelamin × status; untuk setiap jenis kelamin, proporsi Diare = 100 × D / (D + T) dari status valid pada kelompok tersebut.
- **Jenis visualisasi:** 100% stacked bar per jenis kelamin; tampilkan n dan jumlah, bukan persentase saja.
- **Alasan pemilihan grafik:** Batang 100% mengendalikan perbedaan ukuran kelompok saat membandingkan komposisi.
- **Batasan interpretasi:** Perbedaan proporsi bersifat deskriptif dan dapat dipengaruhi umur serta faktor lain yang tidak dikendalikan.

#### Analisis 04 — Komposisi status diare berdasarkan kabupaten

- **Kolom asli:** `Kabupaten`, `Status Diare`.
- **Prasyarat/variabel turunan:** Gunakan nilai kabupaten sebagaimana tercatat; missing ditampilkan sebagai Belum diketahui. Validasi nama wilayah masih NEEDS CONFIRMATION.
- **Pertanyaan analitik:**
  - Bagaimana keterwakilan observasi dari setiap kabupaten?
  - Apakah kedua kelas tersedia di masing-masing wilayah?
- **Metode perhitungan:** Hitung jumlah tiap status pada setiap nilai kabupaten tercatat, termasuk kelompok Belum diketahui. Proporsi = jumlah status / seluruh status valid dalam kabupaten; tampilkan penyebutnya.
- **Jenis visualisasi:** Stacked horizontal bar jumlah observasi, dengan label n serta proporsi sampel di tooltip. Tampilkan kategori Belum diketahui.
- **Alasan pemilihan grafik:** Batang bertumpuk menunjukkan jumlah dan kontribusi status pada setiap wilayah.
- **Batasan interpretasi:** Nama/wilayah belum diverifikasi dengan referensi resmi. Komposisi sampel bukan risiko atau prevalensi wilayah.

#### Analisis 05 — Peringkat jumlah observasi diare berdasarkan kecamatan

- **Kolom asli:** `Kabupaten`, `Kecamatan`, `Status Diare`.
- **Prasyarat/variabel turunan:** Gunakan pasangan kabupaten–kecamatan tercatat; pasangan belum diverifikasi dengan referensi wilayah resmi (NEEDS CONFIRMATION).
- **Pertanyaan analitik:**
  - Kecamatan mana menyumbang observasi diare terbanyak dalam data?
  - Berapa observasi yang belum memiliki wilayah pasti?
- **Metode perhitungan:** Filter status Diare dan hitung observasi per pasangan kabupaten–kecamatan; urutkan menurun. Catat wilayah belum pasti terpisah; jangan gabungkan kecamatan senama.
- **Jenis visualisasi:** Lollipop horizontal, diurutkan jumlah observasi Diare; tampilkan semua kecamatan via scroll atau top 10 dengan opsi semua dan keterangan sisa.
- **Alasan pemilihan grafik:** Lollipop mengutamakan peringkat jumlah untuk banyak kategori dengan ruang yang efisien.
- **Batasan interpretasi:** Peringkat hanya menggambarkan volume catatan dengan label Diare pada data, bukan insiden wilayah. Lokasi belum tervalidasi; lindungi sel kecil.

### B. Antropometri dan pola makan (6)

#### Analisis 06 — Pola berat badan berdasarkan umur dan jenis kelamin

- **Kolom asli:** `Umur (bulan)`, `Jenis Kelamin`, `BB (kg)`, `ID BALITA`.
- **Prasyarat/variabel turunan:** Umur dan BB sesuai tipe teknis schema. Batas klinis antropometri berstatus NEEDS CONFIRMATION; flag IQR hanya penanda statistik.
- **Pertanyaan analitik:**
  - Bagaimana distribusi BB lintas kelompok usia dan jenis kelamin?
  - Apakah pola median dan rentang antarkuartil menunjukkan kelompok umur yang perlu ditinjau lebih lanjut?
- **Metode perhitungan:** Untuk nilai BB positif dan valid secara teknis, hitung median, Q1, Q3 dan n per umur bulan × jenis kelamin. Laporkan missing; tampilkan flag IQR secara terpisah dan jangan menghapusnya otomatis.
- **Jenis visualisasi:** Scatter agregat; X = umur bulan, Y = median BB per umur/jenis kelamin; warna jenis kelamin, interval Q1–Q3 dan n pada tooltip. Titik individual hanya untuk EDA internal berizin.
- **Alasan pemilihan grafik:** Scatter agregat sesuai untuk pola dua variabel numerik dan menunjukkan sebaran lewat interval Q1–Q3.
- **Batasan interpretasi:** BB mentah bukan status gizi; interval kuartil bukan confidence interval. Nilai ekstrem statistik bukan otomatis invalid atau klinis. Batas klinis memerlukan keputusan/rujukan yang disetujui (NEEDS CONFIRMATION).

#### Analisis 07 — Pola tinggi badan berdasarkan umur dan jenis kelamin

- **Kolom asli:** `Umur (bulan)`, `TB (cm)`, `Jenis Kelamin`, `ID BALITA`.
- **Prasyarat/variabel turunan:** Umur dan TB sesuai tipe teknis schema. Batas klinis antropometri berstatus NEEDS CONFIRMATION; flag IQR hanya penanda statistik.
- **Pertanyaan analitik:**
  - Bagaimana pola median TB menurut umur dan jenis kelamin?
  - Pada kelompok umur mana rentang antarkuartil TB perlu ditinjau lebih lanjut?
- **Metode perhitungan:** Untuk nilai TB positif dan valid secara teknis, hitung median, Q1, Q3 dan n per umur bulan × jenis kelamin. Laporkan missing; tampilkan flag IQR secara terpisah dan jangan menghapusnya otomatis.
- **Jenis visualisasi:** Scatter agregat; X = umur bulan, Y = median TB; warna = jenis kelamin; interval Q1–Q3 dan n pada tooltip.
- **Alasan pemilihan grafik:** Scatter agregat memperlihatkan pola dua variabel numerik dan membedakan kategori jenis kelamin tanpa data individual.
- **Batasan interpretasi:** TB/panjang badan perlu verifikasi cara ukur; tidak otomatis menentukan stunting. Nilai ekstrem statistik bukan otomatis invalid atau klinis. Batas klinis memerlukan keputusan/rujukan yang disetujui (NEEDS CONFIRMATION).

#### Analisis 08 — Perbandingan distribusi antropometri menurut status diare dan kelompok umur

- **Kolom asli:** `BB (kg)`, `TB (cm)`, `Umur (bulan)`, `Jenis Kelamin`, `Status Diare`, `ID BALITA`.
- **Prasyarat/variabel turunan:** Kelompok umur; aturan teknis antropometri. Batas klinis berstatus NEEDS CONFIRMATION.
- **Pertanyaan analitik:**
  - Apakah perbedaan distribusi antropometri terlihat dalam kelompok usia yang sebanding?
  - Bagaimana distribusi menurut jenis kelamin dalam kelompok umur yang sama?
- **Metode perhitungan:** Untuk indikator BB atau TB yang dipilih, hitung median, kuartil, whisker Tukey 1,5 IQR dan n per kelompok umur × status; sediakan filter jenis kelamin. Jangan hapus nilai hanya karena melampaui whisker.
- **Jenis visualisasi:** Grouped box plot per kelompok umur dan status diare; satu selector indikator BB atau TB (satu panel). Gunakan Q1, median, Q3, whisker yang konsisten; tampilkan n.
- **Alasan pemilihan grafik:** Box plot cocok membandingkan lokasi dan variasi distribusi numerik antarstatus, bukan hanya rata-rata.
- **Batasan interpretasi:** Perbandingan dalam kelompok umur masih dapat dipengaruhi faktor perancu; BB/TB bukan klasifikasi gizi WHO; tidak menghapus outlier hanya karena melampaui whisker.

#### Analisis 09 — Pola jenis makanan berdasarkan kelompok umur

- **Kolom asli:** `Jenis makanan dalam 24 jam terakhir`, `Umur (bulan)`, `ID BALITA`.
- **Prasyarat/variabel turunan:** Kelompok umur; kategori makanan.
- **Pertanyaan analitik:**
  - Jenis makanan apa yang dominan pada masing-masing umur?
  - Adakah catatan konsumsi yang perlu dikonfirmasi?
- **Metode perhitungan:** Hitung jumlah kategori makanan pada setiap kelompok umur; bagi dengan jumlah catatan makanan valid di kelompok tersebut.
- **Jenis visualisasi:** Heatmap; Y = kelompok umur, X = kategori makanan; nilai = persentase observasi per kelompok umur, tooltip jumlah dan total valid.
- **Alasan pemilihan grafik:** Heatmap memudahkan melihat pola kategori yang dominan pada banyak kombinasi umur dan makanan.
- **Batasan interpretasi:** Makanan 24 jam terakhir tidak membuktikan riwayat ASI eksklusif; jangan menilai kecukupan gizi tanpa data asupan yang sesuai.

#### Analisis 10 — Distribusi status diare menurut jenis makanan

- **Kolom asli:** `Jenis makanan dalam 24 jam terakhir`, `Status Diare`, `Umur (bulan)`, `ID BALITA`.
- **Prasyarat/variabel turunan:** Kategori makanan; kelompok umur.
- **Pertanyaan analitik:**
  - Bagaimana komposisi status diare pada kategori makanan?
  - Apakah komposisi tersebut berbeda secara deskriptif antar kelompok umur?
- **Metode perhitungan:** Tabulasi kategori makanan × status; untuk setiap kategori, persentase status = jumlah status / seluruh status valid pada kategori. Tampilkan jumlah dan penyebut; umur dapat digunakan sebagai filter/strata.
- **Jenis visualisasi:** 100% stacked horizontal bar kategori makanan, n dan jumlah status pada tooltip; mode kategori asli/terharmonisasi di panel yang sama.
- **Alasan pemilihan grafik:** Batang 100% memperlihatkan perbedaan komposisi antarjenis makanan meskipun n bervariasi.
- **Batasan interpretasi:** Konsumsi dapat berubah akibat diare; asosiasi tidak membuktikan sebab atau faktor risiko sebelum kejadian.

#### Analisis 11 — Frekuensi makan dan status diare

- **Kolom asli:** `Frekuensi makan dalam 24 jam terakhir`, `Status Diare`, `Umur (bulan)`, `ID BALITA`.
- **Prasyarat/variabel turunan:** Kelompok umur.
- **Pertanyaan analitik:**
  - Berapa jumlah catatan Diare dan Tidak Diare pada setiap frekuensi makan?
  - Berapa proporsi kedua status dalam setiap nilai frekuensi?
- **Metode perhitungan:** Tabulasi setiap frekuensi makan valid × status. Proporsi status pada setiap nilai frekuensi = jumlah pada status / seluruh status valid pada nilai frekuensi tersebut. Tampilkan n, D, T dan penyebut; kelompok umur dapat digunakan sebagai filter.
- **Jenis visualisasi:** Grouped bar per nilai frekuensi makan valid; mode proporsi menggunakan penyebut yang dinyatakan di atas.
- **Alasan pemilihan grafik:** Grouped bar cocok untuk frekuensi diskret dan perbandingan jumlah dua status pada frekuensi yang sama.
- **Batasan interpretasi:** Jangan mengasumsikan frekuensi ideal tanpa umur, porsi, dan definisi makan yang jelas. Perbedaan distribusi tidak membuktikan pengaruh frekuensi makan.

### C. Air, higiene dan imunisasi (6)

#### Analisis 12 — Sumber air dan status diare

- **Kolom asli:** `Sumber Air`, `Status Diare`, `ID BALITA`.
- **Prasyarat/variabel turunan:** Terapkan mapping kategori sumber air yang disetujui di data dictionary; pertahankan `Air sumur terlindungi` sebagai kategori berbeda.
- **Pertanyaan analitik:**
  - Sumber air apa yang tercatat dan bagaimana komposisi status pada masing-masing kategori?
- **Metode perhitungan:** Tabulasi kategori air × status; pada setiap kategori air, proporsi status = jumlah status / seluruh status valid pada kategori. Tampilkan n, D, T dan penyebut.
- **Jenis visualisasi:** 100% stacked horizontal bar, satu batang per kategori sumber air, label n dan tooltip jumlah status.
- **Alasan pemilihan grafik:** Batang 100% membandingkan komposisi status pada kategori air dengan jumlah catatan yang mungkin berbeda.
- **Batasan interpretasi:** Air dari kategori tertentu tidak otomatis aman atau tercemar. `Sumber Air` adalah jenis air yang dicatat, bukan sumber pengumpulan; hasil bukan estimasi efek kausal.

#### Analisis 13 — Pengelolaan air minum dan status diare

- **Kolom asli:** `Pengelolaan Air (Dimasak)`, `Status Diare`, `ID BALITA`.
- **Prasyarat/variabel turunan:** Kategori Ya/Tidak yang tervalidasi.
- **Pertanyaan analitik:**
  - Berapa jumlah catatan Diare dan Tidak Diare pada kategori air dimasak dan tidak dimasak?
  - Berapa proporsi setiap status dalam masing-masing kategori?
- **Metode perhitungan:** Hitung jumlah status pada tiap kategori pemasakan air. Proporsi per kategori = jumlah status / seluruh status valid pada kategori; tampilkan n, D, T dan penyebut.
- **Jenis visualisasi:** Grouped bar jumlah; toggle proporsi.
- **Alasan pemilihan grafik:** Grouped bar memudahkan membandingkan dua status dan ukuran kelompok berdampingan.
- **Batasan interpretasi:** Tidak ada informasi konsistensi atau teknik pemasakan; bukan estimasi efek kausal.

#### Analisis 14 — Kebiasaan cuci tangan dan status diare

- **Kolom asli:** `Cuci tangan`, `Status Diare`, `ID BALITA`.
- **Prasyarat/variabel turunan:** Kategori Ya/Tidak yang tercatat.
- **Pertanyaan analitik:**
  - Berapa jumlah catatan Diare dan Tidak Diare pada kategori cuci tangan?
  - Berapa proporsi Diare pada masing-masing kategori?
- **Metode perhitungan:** Tabulasi cuci tangan × status; proporsi Diare per kategori = 100 × D / (D + T) dari status valid pada kategori tersebut. Tampilkan jumlah dan penyebut.
- **Jenis visualisasi:** 100% stacked bar untuk Ya/Tidak.
- **Alasan pemilihan grafik:** Batang 100% mengurangi distorsi ukuran kelompok saat membandingkan komposisi.
- **Batasan interpretasi:** Definisi cuci tangan belum mencakup waktu, sabun, atau kualitas praktik kecuali dikonfirmasi.

#### Analisis 15 — Kombinasi pengelolaan air dan kebiasaan cuci tangan

- **Kolom asli:** `Pengelolaan Air (Dimasak)`, `Cuci tangan`, `Status Diare`, `ID BALITA`.
- **Prasyarat/variabel turunan:** Kategori Ya/Tidak yang tercatat.
- **Pertanyaan analitik:**
  - Bagaimana komposisi status pada empat kombinasi praktik tersebut?
  - Berapa proporsi status Diare pada masing-masing kombinasi?
- **Metode perhitungan:** Hitung n status valid, jumlah Diare dan proporsi pada masing-masing dari empat kombinasi; sel tanpa observasi ditampilkan N/A.
- **Jenis visualisasi:** Heatmap 2×2, pengelolaan air pada Y, cuci tangan pada X, warna = proporsi Diare; label n, D, T; N/A jika n=0.
- **Alasan pemilihan grafik:** Heatmap 2×2 menunjukkan variasi proporsi pada kombinasi dua variabel kategorikal.
- **Batasan interpretasi:** Sel kecil atau tanpa kelas pembanding tidak cukup untuk kesimpulan; pola bukan interaksi kausal. Terapkan aturan penyembunyian sel kecil sebelum dashboard dipublikasikan.

#### Analisis 16 — Status imunisasi rotavirus dan status diare

- **Kolom asli:** `Imunisasi Rotavirus`, `Status Diare`, `Umur (bulan)`, `ID BALITA`.
- **Prasyarat/variabel turunan:** Pertahankan kategori imunisasi sumber. Mapping `Ya/Tidak` menjadi `Sudah/Belum` NEEDS CONFIRMATION; jangan gabungkan sebelum disetujui.
- **Pertanyaan analitik:**
  - Berapa jumlah catatan Diare dan Tidak Diare pada setiap kategori imunisasi?
  - Bagaimana proporsi status diare dalam setiap kategori imunisasi yang tercatat?
- **Metode perhitungan:** Tabulasi kategori imunisasi asli × status diare; proporsi status per kategori menggunakan seluruh status valid pada kategori sebagai penyebut. Jangan menyatukan kategori sampai mapping dikonfirmasi.
- **Jenis visualisasi:** 100% stacked bar per kategori imunisasi sumber; tampilkan n dan jumlah tiap status.
- **Alasan pemilihan grafik:** Batang 100% membandingkan komposisi status di antara kategori imunisasi dengan ukuran kelompok berbeda.
- **Batasan interpretasi:** Tidak menunjukkan efektivitas vaksin; jumlah dosis, kelayakan umur, waktu dan etiologi rotavirus tidak tersedia.

#### Analisis 17 — Distribusi status imunisasi berdasarkan kelompok umur

- **Kolom asli:** `Imunisasi Rotavirus`, `Umur (bulan)`, `ID BALITA`.
- **Prasyarat/variabel turunan:** Kategori imunisasi sumber dan kelompok umur; mapping kategori tetap NEEDS CONFIRMATION.
- **Pertanyaan analitik:**
  - Bagaimana jumlah catatan pada setiap kategori imunisasi menurut kelompok umur?
  - Bagaimana distribusi kategori imunisasi yang tercatat pada setiap kelompok umur?
- **Metode perhitungan:** Hitung jumlah dan persentase kategori imunisasi sumber pada setiap kelompok umur; penyebut = seluruh catatan imunisasi non-missing dalam kelompok umur tersebut. Tampilkan n dan penyebut.
- **Jenis visualisasi:** 100% stacked bar menurut kelompok umur; gunakan kategori sumber tanpa harmonisasi yang belum disetujui.
- **Alasan pemilihan grafik:** Batang 100% memperlihatkan komposisi imunisasi pada kelompok umur yang berukuran berbeda.
- **Batasan interpretasi:** Bukan cakupan imunisasi populasi; umur dapat memengaruhi kelayakan dan jadwal vaksin. Perlakuan umur 60 bulan dan mapping imunisasi tetap NEEDS CONFIRMATION.

### D. Gejala dan pemeriksaan klinis (4)

#### Analisis 18 — Distribusi frekuensi BAB berdasarkan status diare

- **Kolom asli:** `Frekuensi BAB 24 jam`, `Status Diare`.
- **Prasyarat/variabel turunan:** Frekuensi BAB numerik tervalidasi.
- **Pertanyaan analitik:**
  - Bagaimana frekuensi BAB pada observasi diare dan tidak diare?
  - Apakah ada tumpang tindih?
- **Metode perhitungan:** Hitung frekuensi observasi per nilai integer BAB × status. Proporsi frekuensi dalam masing-masing status = jumlah pada nilai BAB / seluruh catatan BAB valid pada status tersebut; tampilkan n dan penyebut.
- **Jenis visualisasi:** Histogram diskret/grouped frequency bar; X = seluruh nilai frekuensi BAB valid yang ditemukan pada data, Y = jumlah observasi, warna status. Mode proporsi menggunakan penyebut dalam kelompok status.
- **Alasan pemilihan grafik:** Histogram diskret/grouped frequency bar menunjukkan pola dan tumpang tindih jumlah BAB tanpa bin arbitrer.
- **Batasan interpretasi:** Variabel gejala saat pencatatan dan berpotensi menentukan label; hanya EDA, dilarang sebagai fitur model risiko.

#### Analisis 19 — Distribusi status diare berdasarkan bentuk feses

- **Kolom asli:** `Bentuk feses`, `Status Diare`.
- **Prasyarat/variabel turunan:** Kategori feses tervalidasi.
- **Pertanyaan analitik:**
  - Bagaimana status diare pada masing-masing bentuk feses?
  - Apakah label konsisten dengan karakteristik feses?
- **Metode perhitungan:** Tabulasi bentuk feses × status; persentase dari total status valid pada tiap bentuk feses.
- **Jenis visualisasi:** 100% stacked bar untuk kategori bentuk feses valid yang ditemukan pada data; tampilkan jumlah asli dan penyebut.
- **Alasan pemilihan grafik:** Batang 100% menunjukkan komposisi label pada setiap kategori gejala.
- **Batasan interpretasi:** Hubungan dapat mencerminkan definisi label, bukan penyebab; hanya EDA, dilarang sebagai fitur model risiko.

#### Analisis 20 — Hubungan bentuk feses dengan frekuensi BAB

- **Kolom asli:** `Bentuk feses`, `Frekuensi BAB 24 jam`, `Status Diare`.
- **Prasyarat/variabel turunan:** Kategori feses dan frekuensi BAB valid.
- **Pertanyaan analitik:**
  - Kombinasi frekuensi dan bentuk feses apa yang paling sering tercatat?
  - Apakah terdapat kombinasi yang perlu ditinjau terkait pembentukan label?
- **Metode perhitungan:** Hitung jumlah pada setiap kombinasi bentuk × frekuensi; simpan jumlah per status untuk tooltip.
- **Jenis visualisasi:** Heatmap diskret; Y bentuk feses, X frekuensi BAB; warna = jumlah observasi, tooltip dua status dan n.
- **Alasan pemilihan grafik:** Heatmap memperlihatkan pola kombinasi gejala dengan banyak pasangan kategori/nilai diskret.
- **Batasan interpretasi:** Tidak memvalidasi diagnosis klinis; kedua variabel gejala dilarang sebagai fitur model risiko.

#### Analisis 21 — Perbandingan suhu tubuh menurut status diare

- **Kolom asli:** `Suhu`, `Status Diare`, `Umur (bulan)`, `ID BALITA`.
- **Prasyarat/variabel turunan:** Validasi nilai numerik; satuan suhu berstatus NEEDS CONFIRMATION.
- **Pertanyaan analitik:**
  - Bagaimana distribusi suhu dari pemeriksaan yang tersedia?
  - Apakah ada nilai ekstrem yang perlu diperiksa?
- **Metode perhitungan:** Pada catatan suhu non-missing dan valid menurut aturan teknis, hitung n, median, Q1, Q3 dan whisker Tukey per status. Tampilkan jumlah missing; jangan menyatukan missing dengan invalid.
- **Jenis visualisasi:** Box plot suhu menurut status; n, median, Q1/Q3 dan whisker; flag nilai ekstrem terpisah jika tersedia.
- **Alasan pemilihan grafik:** Box plot cocok membandingkan distribusi ukuran kontinu pada dua status.
- **Batasan interpretasi:** Terdapat 121 nilai suhu missing pada baseline. Satuan dan batas klinis belum dikonfirmasi; suhu dapat merupakan gejala setelah kejadian, bukan faktor risiko.

### E. Waktu, kualitas dan validitas analisis (4)

#### Analisis 22 — Jumlah observasi bertanggal diagnosis lengkap menurut bulan dan tahun

- **Kolom asli:** `Tgl Diagnosa`, `Status Diare`, `ID BALITA`.
- **Prasyarat/variabel turunan:** `tanggal_lengkap`, `tahun`, `bulan`, dan `presisi_waktu` sesuai definisi schema.
- **Pertanyaan analitik:**
  - Pada bulan/tahun mana jumlah catatan bertanggal lengkap terbanyak?
  - Berapa data yang tidak tercakup?
- **Metode perhitungan:** Parse tanggal lengkap; hitung jumlah observasi per YYYY-MM × status; tampilkan jumlah yang dikecualikan. Bulan tanpa catatan tampil N/A bila cakupan tidak terverifikasi.
- **Jenis visualisasi:** Line chart jumlah observasi dengan tanggal lengkap per YYYY-MM dan status; tampilkan batas periode dan informasi cakupan.
- **Alasan pemilihan grafik:** Line chart cocok untuk urutan waktu kalender yang benar dengan jarak yang konsisten.
- **Batasan interpretasi:** Baseline memiliki 788 tanggal lengkap, 121 nilai bulan saja, dan 121 missing. Nilai bulan saja/missing tidak masuk seri YYYY-MM; grafik bukan tren insiden atau bulan pengukuran.

#### Analisis 23 — Kelengkapan informasi tanggal menurut status diare

- **Kolom asli:** `Tgl Diagnosa`, `Status Diare`, `ID BALITA`.
- **Prasyarat/variabel turunan:** Presisi tanggal; definisi kategori status valid.
- **Pertanyaan analitik:**
  - Berapa banyak observasi yang dapat dan tidak dapat digunakan dalam analisis waktu berdasarkan bulan dan tahun diagnosis?
  - Bagaimana komposisi presisi tanggal pada setiap status?
- **Metode perhitungan:** Kelompokkan tanggal sebagai lengkap, hanya bulan, kosong, atau tidak valid. Untuk setiap status, persentase kategori presisi = jumlah catatan dalam kategori / seluruh catatan dengan status valid tersebut. Tampilkan n dan penyebut.
- **Jenis visualisasi:** 100% stacked bar per status; warna = kategori presisi tanggal; tooltip menampilkan jumlah dan penyebut.
- **Alasan pemilihan grafik:** Batang 100% membandingkan kelengkapan tanggal antarstatus meskipun jumlah catatan berbeda.
- **Batasan interpretasi:** Grafik menjawab pola ketersediaan tanggal, bukan alasan pasti pencatatan hilang.

#### Analisis 24 — Kelengkapan kolom pada dataset final

- **Kolom asli:** Seluruh 21 kolom pada sheet `Data Gabungan`, termasuk `ID BALITA`.
- **Prasyarat/variabel turunan:** Aturan missing dan validitas per kolom dari schema/data dictionary. Keluaran M6 canonical 26 kolom merupakan dependensi terpisah.
- **Pertanyaan analitik:**
  - Kolom mana yang kosong secara sistematis?
- **Metode perhitungan:** Untuk masing-masing dari 21 kolom sumber, hitung missing/jumlah seluruh observasi (1.030). Hitung invalid terpisah hanya bila aturan validitas kolom sudah ditetapkan; jangan mencampurkan definisi missing dengan invalid. Tampilkan pembilang dan penyebut.
- **Jenis visualisasi:** Bar chart horizontal tingkat missing per kolom; label/tooltip = jumlah missing, penyebut, dan persentase. Invalid ditampilkan sebagai ukuran terpisah hanya untuk aturan yang telah disetujui.
- **Alasan pemilihan grafik:** Bar chart memudahkan membandingkan besarnya missing antar kolom dan menunjukkan nilai pembilang/penyebut tanpa dimensi sumber yang tidak tersedia.
- **Batasan interpretasi:** Tidak menampilkan rekam individual. TD berupa titik adalah invalid, bukan sel kosong. Nilai yang belum diukur tidak dianggap nol.

#### Analisis 25 — Perbandingan proporsi status diare pada faktor kesehatan keluarga

- **Kolom asli:** `Pengelolaan Air (Dimasak)`, `Cuci tangan`, `Imunisasi Rotavirus`, `Status Diare`, `ID BALITA`.
- **Prasyarat/variabel turunan:** Kategori tercatat pada setiap faktor. Mapping imunisasi `Ya/Tidak` menjadi `Sudah/Belum` berstatus NEEDS CONFIRMATION dan tidak diterapkan tanpa persetujuan.
- **Pertanyaan analitik:**
  - Berapa proporsi catatan berstatus Diare pada setiap kategori dari ketiga faktor?
  - Bagaimana komposisi status bervariasi di antara kategori yang tercatat?
- **Metode perhitungan:** Untuk setiap faktor × kategori tercatat, hitung D, T, n = D + T dan proporsi Diare = 100 × D/n. Penyebut mencakup hanya catatan kategori tersebut dengan status valid; n=0 ditampilkan N/A. Pertahankan kategori imunisasi sumber dan jangan hitung selisih Ya–Tidak lintas kategori sampai mapping disetujui.
- **Jenis visualisasi:** Dot plot small multiples: satu panel untuk setiap faktor, kategori faktor pada Y, proporsi Diare (%) pada X dengan skala 0–100% yang sama. Tooltip menampilkan D, T, n dan persentase; sel n=0 menjadi N/A.
- **Alasan pemilihan grafik:** Dot plot membandingkan proporsi kategori dengan jelas dan dapat menampilkan jumlah kategori yang berbeda tanpa mengasumsikan semua faktor memiliki pasangan Ya/Tidak yang setara.
- **Batasan interpretasi:** Perbedaan bersifat deskriptif, bukan efek kausal atau efektivitas intervensi. Perhatikan n kecil, umur, definisi kategori, bias seleksi dan mapping imunisasi yang masih pending.

## 4. Ringkasan perubahan M5

Keputusan kelompok menetapkan workbook resmi repository sebagai satu-satunya sumber rencana. Rencana tetap berisi tepat 25 analisis dan mempertahankan pembagian PIC. Perubahan berikut menghapus ketergantungan sumber pengumpulan yang tidak tersedia, bukan mengganti dataset atau menambahkan variabel ke workbook.

| Penyesuaian | Hasil |
|---|---|
| Dataset acuan dan judul proyek | Dataset resmi `data/raw/dataset_diare_balita_FINAL_ID_ANK.xlsx`; judul diselaraskan dengan README proyek. |
| Analisis yang sebelumnya bergantung pada sumber pengumpulan | Analisis 01, 07, 23, 24 dan 25 dirancang ulang agar hanya memakai kolom yang tersedia. |
| Referensi sumber pengumpulan pada analisis lain | Filter, stratifikasi dan pertanyaan per sumber dihapus. `Sumber Air` tetap dipakai sebagai jenis air yang dicatat. |
| Kolom/aturan yang belum disahkan | Mapping imunisasi, batas klinis, definisi target akut, batas umur, referensi wilayah dan ambang privasi ditandai NEEDS CONFIRMATION. |
| Artefak preprocessing | Ketidaksesuaian berkas terlacak 21 kolom terhadap schema canonical 26 kolom dicatat sebagai dependensi M6, terpisah dari rencana M5. |
| Metode dan visualisasi | Penyebut proporsi diperjelas; visualisasi Analisis 01, 07, 24 dan 25 disesuaikan dengan pertanyaan dan kategori yang tersedia. |

## 5. Checklist review sebelum merge

- [x] Gunakan dataset resmi repository sebagai satu-satunya sumber; hapus ketergantungan pada sheet/pemetaan sumber yang tidak tersedia.
- [x] Pertahankan 25 analisis dan selaraskan judul/nomor dengan `pembagian-tugas-analisis-diare-balita.md`.
- [x] Gunakan judul proyek yang tercantum pada README.
- [ ] Konfirmasi perlakuan umur 60 bulan, mapping imunisasi, batas klinis antropometri, satuan suhu, dan definisi target akut.
- [ ] Konfirmasi referensi resmi nama kabupaten/kecamatan dan ambang penyembunyian sel kecil dashboard.
- [ ] Tetapkan artefak preprocessing canonical 26 kolom untuk M6; jangan menganggap berkas terlacak 21 kolom sebagai keluaran schema terbaru.
- [ ] Setujui PIC dan aturan privasi sebelum implementasi dashboard.
- [ ] Pastikan rencana ini menjadi acuan EDA; hasil implementasi dan uji aktual dikerjakan pada issue terkait.

### Keputusan dan informasi NEEDS CONFIRMATION

| Topik | Status dan tindakan |
|---|---|
| Sumber pengumpulan | Diputuskan tidak tersedia dan tidak digunakan. Tidak ada pemetaan dari ID atau wilayah. |
| Umur 60 bulan | NEEDS CONFIRMATION: tiga catatan dipisahkan; kelompok menetapkan apakah masih masuk cakupan balita. |
| Target `Status Diare` | NEEDS CONFIRMATION: definisi sebagai diare akut, kelengkapan makna label, dan urutan waktunya terhadap faktor belum dibuktikan. |
| Imunisasi rotavirus | NEEDS CONFIRMATION: jangan satukan kategori `Ya/Tidak` dengan `Sudah/Belum` sebelum arti pertanyaan disetujui. |
| Antropometri dan suhu | NEEDS CONFIRMATION: batas klinis BB/TB, cara ukur TB, satuan/rentang suhu, dan referensi yang akan dipakai. Flag IQR tetap statistik, bukan label klinis. |
| Wilayah | NEEDS CONFIRMATION: nama kabupaten/kecamatan belum diverifikasi dengan referensi resmi; analisis menggunakan nilai tercatat dan kategori missing terpisah. |
| Privasi dashboard | NEEDS CONFIRMATION: kelompok menyepakati ambang sel kecil dan aturan filter sebelum publikasi. |
| Artefak preprocessing M6 | Dependensi M6: artefak yang terlacak 21 kolom berbeda dari schema canonical 26 kolom. Tetapkan artefak/versi canonical dan rekonsiliasi sebelum implementasi; jangan mengubah raw dataset pada M5. |

**Total: 25 analisis (5 + 6 + 6 + 4 + 4).** Analisis rencana bersifat deskriptif; bukan klaim prevalensi populasi, sebab-akibat, efektivitas vaksin, atau hasil model.
