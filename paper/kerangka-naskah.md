# Kerangka Naskah Jurnal

Judul proyek:

**ANALISIS RISIKO KEJADIAN DIARE AKUT PADA BALITA BERDASARKAN FAKTOR GIZI DAN KESEHATAN KELUARGA**

`NEEDS CONFIRMATION`: definisi operasional diare akut dan cakupan prediksi risiko.

## 1. Judul

- Gunakan judul proyek yang telah disepakati.
- Pastikan istilah “risiko” tidak ditafsirkan sebagai efek kausal.
- Jangan menyatakan prevalensi populasi dari proporsi data.
- Definisi target dan urutan waktu faktor terhadap status diare belum dikonfirmasi.

## 2. Abstrak dan Abstract

Susun hanya setelah semua artefak hasil tervalidasi.

Rencana isi:

- latar belakang singkat tentang diare pada balita;
- tujuan analisis;
- sumber dan karakteristik dataset final;
- 1.030 pencatatan sebagai unit observasi, bukan jumlah balita unik;
- metode preprocessing dan penanganan missing;
- metode exploratory data analysis dan tabulasi deskriptif;
- metode uji asosiasi statistik;
- metode klasifikasi dan validasi;
- hasil yang benar-benar berasal dari tabel/gambar/eksperimen;
- kesimpulan terbatas pada asosiasi dan kinerja prediktif data yang tersedia;
- keterbatasan utama.

Kata kunci rencana: diare akut, balita, faktor gizi, kesehatan keluarga, klasifikasi, machine learning.

Bagian hasil dan angka belum dapat ditulis pada Phase 10.3.

## 3. Pendahuluan

### 3.1 Latar belakang diare pada balita

- Jelaskan beban diare secara global dan nasional berdasarkan rujukan yang tercatat.
- Gunakan definisi diare dan angka kematian dari WHO 2024.
- Jangan mencampurkan prevalensi populasi dengan komposisi dataset.

### 3.2 Faktor gizi dan kesehatan keluarga

Bahas secara terpisah:

- jenis dan frekuensi makanan dalam 24 jam terakhir;
- sumber air;
- pengelolaan air;
- cuci tangan;
- imunisasi rotavirus;
- antropometri sebagai variabel karakteristik jika tersedia bukti dan batas klinis.

### 3.3 Permasalahan penelitian

- Jelaskan kebutuhan analisis terintegrasi dari variabel gizi dan kesehatan keluarga.
- Jelaskan ketidakseimbangan pengetahuan tentang faktor lokal.
- Jelaskan ketidaktersediaan bukti bahwa data mewakili populasi balita secara representatif.

### 3.4 Penelitian terdahulu

Gunakan rujukan yang telah tersedia dan hanya klaim yang didukung sumber:

- Kassaw et al. sebagai contoh pemodelan prediktif diare.
- Saputra dan Wijayanto sebagai contoh ensemble dan pemodelan Indonesia.
- Yehuala et al. sebagai contoh machine learning praktik makan.
- Safaryna et al. untuk kebiasaan cuci tangan.
- Andriani dan Pawenang untuk jamban dan cuci tangan.
- WHO dan BKPK untuk konteks epidemiologi.

### 3.5 Research gap

- Jelaskan kebutuhan analisis pada dataset final kabupaten Toba dan Tapanuli Utara.
- Jelaskan bahwa data rutin, faktor keluarga, dan pencegahan target leakage belum tentu terintegrasi pada dataset lama.
- Jangan menyatakan bahwa gap tersebut sudah teruji sebelum review literatur dilengkapi.

### 3.6 Tujuan dan kontribusi

Rumuskan tujuan sebagai:

1. mendeskripsikan karakteristik dataset final;
2. menganalisis komposisi status diare dan faktor terkait;
3. mengevaluasi model klasifikasi yang tersedia;
4. mendokumentasikan batas interpretasi dan potensi kebocoran target.

Kontribusi empiris dan implementatif ditulis setelah hasil diverifikasi.

## 4. Metode Penelitian

### 4.1 Desain penelitian

- Cantumkan desain kuantitatif observasional berbasis data sekunder.
- Jelaskan bahwa analisis bersifat deskriptif dan prediktif.
- Tentukan status label `Diare` dan `Tidak Diare` sebagai label sumber.
- Jangan menyimpulkan sebab-akibat.

### 4.2 Sumber dataset

- Dataset resmi: `data/raw/dataset_diare_balita_FINAL_ID_ANK.xlsx`.
- Sheet: `Data Gabungan`.
- Dataset preprocessing: `data/processed/dataset_diare_balita_final_clean.csv`.
- Cakupan wilayah: Kabupaten Toba dan Kabupaten Tapanuli Utara.
- Unit observasi: satu baris pencatatan.
- Jangan menyebut 1.030 pencatatan sebagai 1.030 individu balita unik.

Sumber data dan izin penggunaan masih perlu dikonfirmasi dari dokumentasi proyek.

### 4.3 Variabel penelitian

Variabel utama:

- umur dalam bulan;
- jenis kelamin;
- kabupaten dan kecamatan;
- status diare;
- sumber air;
- pengelolaan air/dimasak;
- cuci tangan;
- imunisasi rotavirus;
- jenis dan frekuensi makanan dalam 24 jam terakhir.

Variabel lain yang tersedia dapat dijelaskan apabila terbukti relevan pada keluaran final.

### 4.4 Data preprocessing

- pemetaan nama kolom sesuai schema;
- normalisasi whitespace dan placeholder missing;
- pemeliharaan missing klinis tanpa imputasi dalam data mentah;
- standar tipe dan kategori sesuai dictionary;
- kolom turunan 26-kolom adalah dependensi yang belum sepenuhnya sinkron dengan artefak preprocessing 21-kolom.
- ketidaksesuaian schema harus dikonfirmasi kepada PIC preprocessing.

M6 bukan dependensi wajib untuk tabel karakteristik dan tabel silang deskriptif yang dapat dihitung dari artefak 21-kolom yang tervalidasi.

### 4.5 Missing values

- Laporkan jumlah dan proporsi missing per variabel.
- Jangan mengganti missing dengan nol atau menghapus observasi tanpa dokumentasi.
- Pisahkan missing dan nilai invalid.
- Gunakan imputasi median untuk variabel numerik dan modus untuk variabel kategorikal hanya dalam pipeline model yang tercatat.

### 4.6 Exploratory Data Analysis

- karakteristik dataset;
- distribusi Status Diare;
- distribusi kelompok umur;
- distribusi jenis kelamin dan wilayah;
- faktor gizi;
- faktor kesehatan keluarga;
- missing dan kelengkapan data.

Gunakan penyebut yang eksplisit untuk proporsi.

### 4.7 Analisis statistik

- Gunakan uji Chi-square untuk tabel silang yang memenuhi asumsi expected count.
- Gunakan Fisher exact untuk tabel dengan sel kecil atau asumsi Chi-square tidak terpenuhi.
- Gunakan uji statistik lain hanya bila hasil dan tujuan analisis mendukungnya.
- Tafsirkan hasil sebagai asosiasi.
- Jangan menyatakan prevalensi populasi.
- Koreksi uji berganda perlu ditetapkan sebelum hasil dilaporkan.

### 4.8 Seleksi fitur dan target leakage

Fitur yang dikecualikan dari pemodelan M8:

- `Frekuensi BAB 24 jam`;
- `Bentuk feses`;
- `ID BALITA`;
- `Kabupaten`;
- `Tgl Diagnosa`;
- `Status Diare`.

Fitur lain, termasuk tanda vital, suhu, dan ukuran antropometri, perlu dinilai terhadap ketersediaannya sebelum prediksi dan potensi leakage.

### 4.9 Algoritma klasifikasi

Algoritma yang benar-benar tersedia pada implementasi M8:

- Logistic Regression;
- Random Forest;
- HistGradientBoosting.

XGBoost tidak boleh digunakan dalam naskah bila tidak tersedia sebagai artefak eksperimen aktual.

### 4.10 Validasi model

- RepeatedStratifiedKFold 5 lipatan × 10 ulangan;
- `random_state=42`;
- praproses pipeline berada di dalam proses validasi;
- pemilihan model berdasarkan F1 macro;
- metrik mendukung recall, precision, F1, dan ROC-AUC per kelas.

### 4.11 Etika dan privasi

- Jangan menampilkan ID, nilai individu, tanggal diagnosis individu, atau informasi kesehatan per baris.
- Gunakan agregasi dan lindungi sel kecil yang berpotensi mengidentifikasi.
- Perlakuan izin penggunaan dan sumber data masih NEEDS CONFIRMATION.

## 5. Hasil dan Pembahasan

### 5.1 Karakteristik dataset final

Artefak yang direncanakan:

- `paper/figures/tab-01-karakteristik.csv` — status: **belum tersedia**, dapat disusun dari data tervalidasi.
- `data/documentation/deskripsi_dataset_diare_balita.md` — status: **tersedia**, digunakan sebagai bukti dokumentasi, bukan angka hasil baru.

### 5.2 Distribusi Status Diare

- Gunakan distribusi dua kelas hanya sebagai komposisi pencatatan.
- Jangan menyebut proporsi sebagai prevalensi populasi.

### 5.3 Distribusi kelompok umur

- Gunakan `paper/figures/fig-02-diare-per-kelompok-umur.png` bila dibuat dan divalidasi.
- Status artefak: **belum tersedia**.
- Perlakuan umur 60 bulan: **NEEDS CONFIRMATION**.
- Gambar lama `paper/figures/gambar1_eda_jtiik.png` tidak digunakan sebagai hasil final.

### 5.4 Jenis kelamin dan wilayah

- Deskripsikan jenis kelamin dan kabupaten/kecamatan sebagaimana tercatat.
- Kabupaten/kecamatan yang missing dan yang belum tervalidasi perlu dipisahkan.

### 5.5 Faktor gizi

Rencanakan pembahasan deskriptif untuk:

- jenis makanan dalam 24 jam terakhir;
- frekuensi makan dalam 24 jam terakhir;
- berat dan tinggi badan hanya dengan batas validitas yang dikonfirmasi.

### 5.6 Faktor kesehatan keluarga

Rencanakan pembahasan deskriptif untuk:

- sumber air;
- pengelolaan air;
- cuci tangan;
- imunisasi rotavirus.

Artefak rencana:

- `paper/figures/tab-02-faktor-vs-status.csv` — status: **belum tersedia**, dapat disusun secara agregat.

### 5.7 Hasil uji asosiasi statistik

- Laporkan besaran asosiasi yang ditetapkan dalam desain analisis, nilai uji atau efek, interval jika tersedia, dan penyebut.
- Secara eksplisit nyatakan bahwa hasil adalah asosiasi, bukan sebab-akibat.

Status: **perlu verifikasi melalui implementasi statistik terpisah**.

### 5.8 Perbandingan algoritma klasifikasi

Artefak:

- `models/experiments/eksperimen.csv` — status: **tersedia**.
- `models/model_card/model-card.md` — status: **tersedia**.

Gunakan hasil yang konsisten dengan skrip dan artefak. Nilai di model card dapat menjadi acuan awal, tetapi harus diverifikasi sebelum disisipkan ke naskah.

### 5.9 Evaluasi model terbaik

Artefak:

- `models/evaluation/metrik_oof.csv` — status: **tersedia**;
- `models/evaluation/confusion_matrix.csv` — status: **tersedia**;
- `models/trained/best_model.joblib` — status: **tersedia**.

Status: **perlu verifikasi konsistensi M8** sebelum naskah mengutip hasil.

### 5.10 Confusion matrix

Sajikan sebagai tabel agregat dengan baris aktual dan kolom prediksi. Jangan menampilkan baris rekam individual.

### 5.11 Pembahasan

- Bandingkan kinerja model dengan pembatasan kelas tidak seimbang.
- Jangan menggeneralisasi hasil ke populasi lain.
- Pembahasan target leakage membedakan pencegahan dua fitur gejala dengan pemeriksaan fitur lain.
- Gunakan literatur hanya untuk konteks, bukan klaim hasil yang sama dengan dataset final.

### 5.12 Keterbatasan

Sertakan:

- ketidakpastian representativitas sampel;
- ketidakseimbangan kelas;
- missing klinis;
- istilah/definisi target yang belum dikonfirmasi;
- variabel yang belum didokumentasikan;
- umur 60 bulan;
- batas klinis antropometri;
- ketidakpastian sumber dan izin data;
- optimisme validasi dari pemilihan hyperparameter;
- tidak ada bukti independen pada fasilitas atau periode lain.

## 6. Kesimpulan

Struktur:

1. satu paragraf ringkasan tujuan dan karakteristik data;
2. satu paragraf ringkasan asosiasi deskriptif atau statistik yang tervalidasi;
3. satu paragraf ringkasan kinerja model yang benar-benar diverifikasi;
4. satu paragraf implikasi terbatas untuk pengembangan analitik;
5. satu paragraf keterbatasan ringkas.

Kesimpulan tidak boleh ditulis sebelum hasil final tersedia.

## 7. Daftar Pustaka

- Gunakan 14 rujukan yang tersedia sebagai set awal.
- Minimum proyek: 20 rujukan.
- Target: 25 rujukan.
- Jangan menambahkan rujukan baru tanpa verifikasi pada Issue #42.
- Pastikan kutipan dalam naskah memiliki entri bibliografi dan sebaliknya hanya memasukkan sumber yang benar-benar dirujuk.

## 8. Pemetaan Bukti

| Bagian naskah | Sumber data atau bukti | File acuan | Status kesiapan | Dependensi | Catatan keterbatasan |
|---|---|---|---|---|---|
| Judul dan tujuan | Judul proyek repository | `README.md`; `paper/README.md` | Siap | Konfirmasi istilah “diare akut” | Makna target dan prediksi risiko perlu dikonfirmasi |
| Karakteristik dataset | Workbook dan artefak preprocessing | `data/raw/dataset_diare_balita_FINAL_ID_ANK.xlsx`; `data/documentation/deskripsi_dataset_diare_balita.md` | Siap untuk deskripsi agregat | Rekonsiliasi schema 21/26 oleh PIC M6 | Jangan menyebut baris sebagai individu unik |
| Preprocessing | Data dictionary dan pipeline | `docs/data-dictionary/PREPROCESSING_DATA_DICTIONARY.md`; `data/processed/dataset_diare_balita_final_clean.csv` | Perlu verifikasi | Konfirmasi schema canonical | Missing tidak diimputasi dalam artefak mentah |
| Tabel karakteristik | Dataset final | `paper/figures/tab-01-karakteristik.csv` | Belum tersedia | Dataset terverifikasi | Buat hanya pada Phase implementasi yang disetujui |
| Distribusi umur | Variabel umur dan status | `paper/figures/fig-02-diare-per-kelompok-umur.png` | Belum tersedia | Konfirmasi kelompok umur | Tidak gunakan gambar EDA lama sebagai hasil final |
| Faktor kesehatan keluarga | Tabulasi kelompok × status | `paper/figures/tab-02-faktor-vs-status.csv` | Belum tersedia | Kategori imunisasi dan sumber air | Tafsirkan sebagai asosiasi |
| Uji asosiasi | Dataset dan rencana M5 | `docs/analisis/rencana-analisis-diare-balita.md` | Belum tersedia | Phase statistik terpisah | Jangan klaim sebab-akibat |
| Eksperimen model | Artefak M8 | `models/experiments/eksperimen.csv` | Tersedia; perlu verifikasi | Konsistensi skrip dan model | XGBoost tidak tersedia pada eksperimen aktual |
| Evaluasi model | Validasi M8 | `models/evaluation/metrik_oof.csv`; `models/evaluation/confusion_matrix.csv` | Tersedia; perlu verifikasi | Review M8 | Tidak membuktikan generalisasi eksternal |
| Model card | Dokumentasi M8 | `models/model_card/model-card.md` | Tersedia | Review keterbatasan | Dataset tidak seimbang dan hasil validasi dapat optimistis |
| Kesimpulan | Gabungan hasil tervalidasi | Semua artefak hasil final | Belum tersedia | M8 final; analisis deskriptif/statistik | Jangan menulis kesimpulan asumsi |
| Daftar pustaka | Referensi awal | `paper/referensi/daftar-rujukan.md`; `paper/referensi/referensi.bib` | Tersedia sebagian | Issue #42 | 14 rujukan; minimum proyek 20 |
