# Alur data, pelatihan model, dan backend prediksi diare balita

**Hasil pelatihan utama ada di [`models/trained/best_model.joblib`](../../models/trained/best_model.joblib).** File ini berisi Random Forest yang sudah dilatih beserta langkah pengolahan fitur. Ketika pengguna menekan **Prediksi status**, aplikasi memakai model yang sudah tersimpan. Setiap permintaan hanya menghitung prediksi untuk satu masukan.

## Peta lokasi file dan kode

Di komputer ini, folder utama proyek adalah `D:\Lomba\dasi-dalis-2026-kelompok-07`. Panduan ini ada di `docs\architecture\ALUR_DATA_PELATIHAN_DAN_BACKEND.md`. Dari [README utama](../../README.md#hasil-utama), buka bagian **Hasil utama** untuk menemukannya kembali.

Di VS Code, tekan **Ctrl+P**, tempel lokasi seperti `models/kode/latih_model.py:250`, lalu tekan **Enter**. Angka di belakang nama file menunjukkan nomor baris. Jika kode berubah, cari nama fungsi atau perintah pada tabel dengan **Ctrl+F**.

### Lokasi data dan hasil

Semua lokasi berikut dihitung dari folder utama proyek.

```text
data/
├── raw/dataset_diare_balita_FINAL_ID_ANK.xlsx      Excel sumber jika tersedia
├── processed/
│   ├── dataset_diare_balita_final_clean.csv        Data utama, 1.030 baris
│   ├── train.csv                                  Latihan percobaan, 824 baris
│   ├── test.csv                                   Pengujian percobaan, 206 baris
│   └── warehouse.csv                              Hasil impor dashboard lokal
└── warehouse.db                                   Database SQLite lokal
models/
├── kode/                                          Skrip pelatihan dan evaluasi
├── trained/best_model.joblib                      Model yang dimuat FastAPI
├── experiments/eksperimen.csv                     Perbandingan algoritma dan parameter
├── metrics/
│   ├── metadata_model.json                        Versi data, waktu latih, dan model terpilih
│   ├── metrik_oof.json                            Skor per kelas dan matriks kesalahan
│   └── nested_cv.json                             Hasil lima lipatan luar
├── evaluation/
│   ├── confusion_matrix.csv                       Jumlah prediksi benar dan keliru
│   ├── metrik_oof.csv                             Skor OOF dalam bentuk tabel
│   ├── salah_tebak.csv                            Daftar observasi yang keliru diprediksi
│   └── permutation_importance.csv                 Perubahan skor saat fitur diacak
└── model_card/model-card.md                       Ringkasan dan keterbatasan model
```

### Letak kode dari data sampai model tersimpan

| Tahap | Lokasi file dan baris | Bagian yang dicari |
|---|---|---|
| Membersihkan Excel sumber | [`app/preprocessing/run_pipeline.py:51`](../../app/preprocessing/run_pipeline.py#L51) | `preprocess_dataframe()` membersihkan nilai dan kategori. |
| Menentukan data utama | [`models/kode/umum.py:12`](../../models/kode/umum.py#L12) | `DATA_PATH` menunjuk ke [CSV bersih](../../data/processed/dataset_diare_balita_final_clean.csv). |
| Memisahkan fitur dan label | [`models/kode/umum.py:81`](../../models/kode/umum.py#L81) | `load_dataset()` menyiapkan 15 fitur dan target. |
| Membuat data percobaan | [`models/kode/buat_data_train.py:15`](../../models/kode/buat_data_train.py#L15) | `main()` membagi dan mengekspor [train.csv](../../data/processed/train.csv) serta [test.csv](../../data/processed/test.csv). |
| Menangani nilai kosong dan kategori | [`models/kode/umum.py:101`](../../models/kode/umum.py#L101) | `build_preprocessor()` membuat pengolah fitur. |
| Menentukan algoritma dan parameter | [`models/kode/latih_model.py:88`](../../models/kode/latih_model.py#L88) | `model_grids()` mendefinisikan tiga kandidat. |
| **Melatih model utama** | [`models/kode/latih_model.py:250`](../../models/kode/latih_model.py#L250) | `search.fit(features, target)` menjalankan pelatihan dan validasi. |
| Memilih model dan menulis skor | [`models/kode/latih_model.py:288`](../../models/kode/latih_model.py#L288) | `best_search` menyimpan pencarian terbaik. [Baris 306](../../models/kode/latih_model.py#L306) menulis [eksperimen.csv](../../models/experiments/eksperimen.csv). |
| **Menyimpan model** | [`models/kode/latih_model.py:353`](../../models/kode/latih_model.py#L353) | `joblib.dump()` menulis [best_model.joblib](../../models/trained/best_model.joblib). Baris berikutnya menentukan lokasi [metadata_model.json](../../models/metrics/metadata_model.json). |
| Mengevaluasi prediksi | [`models/kode/evaluasi.py:50`](../../models/kode/evaluasi.py#L50) | `main()` menghasilkan metrik OOF, matriks kesalahan, dan daftar salah prediksi. |
| Menguji pemilihan parameter | [`models/kode/nested_cv.py:94`](../../models/kode/nested_cv.py#L94) | `main()` menjalankan validasi bersarang dan menyimpan [nested_cv.json](../../models/metrics/nested_cv.json). |

### Letak backend dan tampilan hasil

| Yang ingin ditelusuri | Lokasi file dan baris | Fungsi atau tampilan |
|---|---|---|
| Pemuatan data dashboard | [`etl/load/load.py:249`](../../etl/load/load.py#L249) | `load_star_schema()` mengisi satu tabel fakta dan empat dimensi. |
| Impor lewat aplikasi | [`app/preprocessing/uploads.py:172`](../../app/preprocessing/uploads.py#L172) | `load_upload()` menangani **Data Management → Muat ke Dashboard**. |
| Awal backend Go | [`backend/main.go:14`](../../backend/main.go#L14) | `main()` menjalankan server lokal di port 8080. |
| Rute API | [`backend/api/routes.go:15`](../../backend/api/routes.go#L15) | `RegisterRoutes()` menghubungkan dashboard dan FastAPI. |
| Observasi dan grafik | [`backend/api/warehouse.go:123`](../../backend/api/warehouse.go#L123) | `dashboardData()` membaca observasi untuk **Dashboard**. [`dashboardKPI()`](../../backend/api/dashboard_kpi.go#L138) menghitung ringkasan. |
| Membaca model saat layanan dimulai | [`app/model/main.py:59`](../../app/model/main.py#L59) | `load_model_info()` memuat model dan skor eksperimen. |
| Menghitung prediksi | [`app/model/main.py:144`](../../app/model/main.py#L144) | `predict()` menghitung peluang diare dan menentukan kelas. |
| Menampilkan prediksi | [`frontend/src/components/ModelModules.jsx:234`](../../frontend/src/components/ModelModules.jsx#L234) | **Prediction → Modul Klasifikasi → Prediksi status**. Hasil satu masukan hanya tampil di halaman. |
| Menampilkan skor model | [`frontend/src/components/ModelModules.jsx:314`](../../frontend/src/components/ModelModules.jsx#L314) | **Prediction → Evaluasi Model** menampilkan F1 macro dari [`model_info()`](../../app/model/main.py#L167). |

Untuk praktik, pilih [melatih model utama](#4-bagaimana-model-utama-dilatih-dan-dipilih), [mencoba train.csv dan test.csv tanpa mengganti model](#7-percobaan-langsung-dengan-traincsv-dan-testcsv), atau [menjalankan aplikasi](#8-menjalankan-aplikasi-dan-memeriksa-hasil).

## 1. Bagaimana data sampai ke aplikasi?

Ada dua jalur yang perlu dibedakan. Jalur **pelatihan** menghasilkan model dan skor validasi. Jalur **dashboard** menyimpan observasi untuk menghitung grafik dan ringkasan. Keduanya dapat menggunakan versi data yang berbeda.

```mermaid
flowchart TD
    Excel["Excel sumber, 21 kolom"] --> Bersih["Pembersihan dan standardisasi"]
    Bersih --> CSV["CSV bersih, 1.030 baris"]
    CSV --> Latih["latih_model.py"]
    Latih --> Model["best_model.joblib"]
    Latih --> Skor["eksperimen.csv"]
    Latih --> Meta["metadata_model.json"]
    Model --> API["FastAPI, port 8000"]
    Skor --> API
    CSV -->|Pemuatan awal| DB["Warehouse SQLite lokal"]
    Impor["Data Management"] -->|Muat ke Dashboard| DB
    DB -->|Observasi dan KPI| Go["Backend Go, port 8080"]
    API -->|Prediksi dan metrik| Go
    Go --> UI["Dashboard React, port 5173"]
```

Diagram mengikuti arah aliran hasil di lingkungan lokal. Saat pengguna mengirim formulir prediksi, permintaannya bergerak dari React ke Go lalu ke FastAPI.

## 2. Dari Excel ke data siap latih

Jalankan perintah PowerShell dari folder utama proyek yang berisi `README.md` dan `requirements.txt`. Jika CSV bersih dan dependensi sudah tersedia, lanjutkan ke bagian 3. Pelatihan dapat berjalan tanpa Excel, database, atau server yang aktif.

Gunakan versi Python yang tercatat di `python_version` pada metadata model. Pada salinan lokal yang diperiksa, versinya 3.12.10. Aktifkan lingkungan Python lalu pasang dependensi proyek.

```powershell
python -m pip install -r requirements.txt -r requirements-dev.txt
```

Untuk membuat ulang CSV dari sumber awal, [konfigurasi ETL](../../etl/config/config.yaml) menunjuk ke `data/raw/dataset_diare_balita_FINAL_ID_ANK.xlsx`, sheet `Data Gabungan`. Workbook perlu tersedia secara lokal. [Skrip preprocessing](../../app/preprocessing/run_pipeline.py) memeriksa 21 kolom, membuat profil data, memeriksa integritas ID, merapikan spasi, mengubah tanda titik pada `TD` menjadi nilai kosong, dan menyeragamkan kategori. Nilai kosong tetap dipertahankan sampai tahap pelatihan.

| Perintah opsional | Yang dihasilkan atau diganti |
|---|---|
| `python -m app.preprocessing.run_pipeline` | Menulis ulang `dataset_diare_balita_final_clean.csv`, versi `.xlsx`, dan `ringkasan_preprocessing.json` di `data/processed/`. |
| `python etl/validate.py --input data/processed/dataset_diare_balita_final_clean.csv` | Memeriksa CSV dan menulis `etl/reports/laporan_kualitas.json` serta `etl/reports/laporan_kualitas.csv`. |
| `python -m etl.pipelines.pipeline` | Menjalankan [ETL lengkap](../../etl/pipelines/pipeline.py) dari Excel, termasuk preprocessing dan validasi. Jika lolos, isi lima tabel di `data/warehouse.db` diganti menggunakan CSV bersih tersebut. |

**Pilih perintah sesuai kebutuhan.** ETL lengkap sudah mencakup dua tahap sebelumnya. Simpan salinan data yang perlu dipertahankan sebelum menjalankan proses yang menulis ulang CSV atau warehouse.

## 3. Data mana yang dipelajari model?

Fungsi `load_dataset()` di [`models/kode/umum.py`](../../models/kode/umum.py) membaca CSV bersih melalui `DATA_PATH`. Dari 21 kolom, fungsi ini memisahkan **15 fitur masukan** (`X`) dan **1 label yang ingin diprediksi** (`y`). Lima kolom lain dikeluarkan.

| Kelompok | Kolom | Perlakuan |
|---|---|---|
| 7 fitur numerik | Umur, BB, TB, frekuensi makan, RR, suhu, SpO2 | Isi nilai kosong dengan median data latih, lalu sesuaikan skala dengan `StandardScaler`. |
| 8 fitur kategori | Jenis kelamin, kecamatan, jenis makanan, sumber air, pengelolaan air, cuci tangan, imunisasi rotavirus, TD | Isi nilai kosong dengan kategori paling sering muncul, lalu buat kolom indikator dengan `OneHotEncoder`. |
| Target | `Status Diare` | `Diare` menjadi 1 dan `Tidak Diare` menjadi 0. |
| 5 kolom yang dikeluarkan | `ID BALITA`, `Kabupaten`, `Tgl Diagnosa`, `Frekuensi BAB 24 jam`, `Bentuk feses` | ID hanya menandai catatan. Kabupaten dan tanggal dikecualikan oleh rancangan model. Dua kolom terakhir ikut menentukan label dan dapat membocorkan jawabannya. |

Contohnya, jika nilai `RR` kosong pada baris validasi, model memakai median `RR` yang dihitung dari baris latih pada putaran itu. Fungsi `build_preprocessor()` berada dalam satu `Pipeline` bersama algoritma supaya data validasi tidak ikut menentukan median, skala, maupun daftar kategori.

### Mengapa ada train.csv dan test.csv?

[`buat_data_train.py`](../../models/kode/buat_data_train.py) mengekspor pembagian pertama dari lima lipatan luar validasi silang bersarang. Jalankan perintah ini bila ingin membuat ulang kedua file untuk percobaan.

```powershell
python -m models.kode.buat_data_train
```

| Data | Baris | Diare | Tidak Diare | Fungsi |
|---|---:|---:|---:|---|
| CSV bersih | 1.030 | 873 | 157 | Sumber pelatihan utama |
| [`train.csv`](../../data/processed/train.csv) | 824 | 698 | 126 | Melatih model percobaan |
| [`test.csv`](../../data/processed/test.csv) | 206 | 175 | 31 | Menguji model percobaan setelah pelatihan |

Kedua hasil ekspor berisi 15 fitur dan label teks. Skrip memeriksa bahwa ID tidak kosong dan tidak muncul di kedua bagian sebelum mengeluarkan kolom ID. **Pelatihan utama tetap membaca CSV bersih 21 kolom secara langsung.** Model yang disimpan sudah mempelajari seluruh 1.030 baris, sehingga `test.csv` tidak dapat dipakai sebagai pengujian independen untuk model itu. Bagian 7 menunjukkan cara menguji model baru dengan kedua file ini.

## 4. Bagaimana model utama dilatih dan dipilih?

**Perintah ini menulis ulang model, metadata, dan tabel eksperimen.** Untuk sekadar membaca hasil yang sudah ada, langsung buka tautan di bagian 5. Untuk melatih ulang sambil mempertahankan versi lama, gunakan salinan proyek terpisah.

```powershell
python -m models.kode.latih_model
```

Di dalam [`latih_model.py`](../../models/kode/latih_model.py), prosesnya berjalan sebagai berikut.

1. **Baca data.** Skrip mengambil fitur dan target, menghitung jumlah tiap kelas, lalu mencatat SHA-256 sebagai penanda versi CSV.
2. **Bagi data untuk validasi.** `RepeatedStratifiedKFold` membentuk 5 bagian dengan proporsi kelas yang mendekati data asal. Empat bagian digunakan untuk belajar dan satu untuk validasi. Bagian validasi bergantian sampai semua mendapat giliran. Proses ini diulang 10 kali dengan `random_state=42`, sehingga setiap konfigurasi mendapat 50 skor.
3. **Latih dan bandingkan.** `GridSearchCV` mencoba 11 kombinasi parameter dari tiga algoritma. Dua `DummyClassifier` menjadi pembanding sederhana. Keduanya dikecualikan dari pemilihan pemenang.
4. **Pilih dengan F1 macro.** F1 menggabungkan precision dan recall. F1 macro merata-ratakan F1 kedua kelas dengan bobot sama. Kelas Tidak Diare yang berisi 157 observasi menyumbang separuh skor, sama seperti kelas Diare yang berisi 873 observasi.
5. **Latih ulang dan simpan.** Dengan `refit="f1_macro"`, pencarian melatih ulang konfigurasi terbaik tiap algoritma menggunakan seluruh 1.030 baris. Skrip menyimpan pipeline dengan rata-rata F1 macro tertinggi sebagai `best_model.joblib`.

| Algoritma | Cara belajar | Rata-rata F1 macro terbaik |
|---|---|---:|
| Logistic Regression | Memberi bobot untuk setiap fitur yang sudah diproses. | 0,8173 |
| **Random Forest** | Menggabungkan probabilitas dari banyak pohon keputusan. | **0,8293** |
| Histogram Gradient Boosting | Menambahkan pohon secara bertahap untuk memperbaiki kesalahan sebelumnya. | 0,7965 |

Random Forest terpilih menggunakan **200 pohon**, minimal **3 sampel per daun**, dan `max_depth=None`. Saat belajar, setiap pohon mencari pemisahan data berdasarkan fitur agar kelompok hasil pemisahan lebih seragam kelasnya. Saat memprediksi, model merata-ratakan probabilitas dari pohon-pohon tersebut.

Untuk melihat hasil pelatihan di PowerShell tanpa membuka file biner, baca metadata dan baris terbaik tiap algoritma.

```powershell
$meta = Get-Content -Raw models/metrics/metadata_model.json | ConvertFrom-Json
$meta | Format-List best_model_name, n_rows, python_version, trained_at_utc
Import-Csv models/experiments/eksperimen.csv |
    Where-Object { $_.is_best_for_model -eq 'True' } |
    Select-Object model, mean_test_f1_macro, std_test_f1_macro, params
```

## 5. Bagaimana membaca hasil evaluasi?

Setelah pelatihan, dua skrip berikut memperbarui hasil evaluasi. Jalankan satu per satu jika perlu menghitung ulang hasilnya.

```powershell
python -m models.kode.evaluasi
python -m models.kode.nested_cv
```

| Hasil | Cara membaca |
|---|---|
| [Seleksi model](../../models/experiments/eksperimen.csv) | **0,8293 ± 0,0253** adalah rata-rata dan simpangan baku F1 macro Random Forest dari 50 lipatan yang juga dipakai untuk memilih parameter. Halaman **Evaluasi Model** menampilkannya sebagai **82,93% ± 2,53%**. Angka ini mengukur F1 macro, berbeda dari persentase prediksi benar. |
| [Prediksi di luar bagian latih atau OOF](../../models/metrics/metrik_oof.json) | [`evaluasi.py`](../../models/kode/evaluasi.py) memeriksa kecocokan SHA-256 CSV dan model. Untuk setiap baris, skrip merata-ratakan 10 probabilitas dari model yang dilatih tanpa baris itu, kemudian menerapkan ambang 0,50. Parameter model sudah dipilih menggunakan keseluruhan dataset. |
| [Validasi silang bersarang atau nested CV](../../models/metrics/nested_cv.json) | [`nested_cv.py`](../../models/kode/nested_cv.py) mengulang pemilihan parameter di 5 lipatan dalam, lalu menguji hasilnya di bagian luar yang disisihkan. Rata-rata F1 macro Random Forest dari 5 lipatan luar adalah **0,8335 ± 0,0251**. |

### Berapa prediksi yang keliru?

Baca [`models/evaluation/confusion_matrix.csv`](../../models/evaluation/confusion_matrix.csv) dari kiri ke kanan. Baris menunjukkan label yang tercatat dan kolom menunjukkan hasil prediksi OOF.

| Label aktual | Diprediksi Diare | Diprediksi Tidak Diare | Total |
|---|---:|---:|---:|
| Diare | 806 | 67 | 873 |
| Tidak Diare | 34 | 123 | 157 |

Ada **101 prediksi keliru** dari 1.030 observasi. Sebanyak 67 catatan Diare diprediksi Tidak Diare dan 34 catatan Tidak Diare diprediksi Diare.

- **Recall** mengukur berapa banyak catatan dari suatu kelas yang berhasil dikenali. Untuk Diare, hasilnya 806 dari 873 atau **92,33%**. Untuk Tidak Diare, hasilnya 123 dari 157 atau **78,34%**.
- **Precision** mengukur berapa banyak prediksi suatu kelas yang sesuai dengan label aktual. Dari 840 prediksi Diare, sebanyak 806 sesuai atau **95,95%**.

| File di `models/evaluation/` | Kegunaan |
|---|---|
| [`metrik_oof.csv`](../../models/evaluation/metrik_oof.csv) | Membandingkan recall, precision, F1, ROC-AUC, dan average precision kedua kelas. |
| [`salah_tebak.csv`](../../models/evaluation/salah_tebak.csv) | Menelusuri 101 kesalahan lewat nomor baris sumber, fitur, label aktual, prediksi, dan probabilitas. Batasi akses karena file memuat data kesehatan. |
| [`permutation_importance.csv`](../../models/evaluation/permutation_importance.csv) | Melihat perubahan F1 macro ketika nilai satu fitur diacak. Hasil ini mengukur ketergantungan model pada fitur dan tidak membuktikan hubungan sebab-akibat. |

Seluruh skor di atas berasal dari evaluasi internal. Untuk membaca keterbatasan model, lihat [model card](../../models/model_card/model-card.md).

## 6. Bagaimana backend memakai hasil pelatihan?

Saat layanan Python dimulai, fungsi `load_model_info()` di [`app/model/main.py`](../../app/model/main.py) memuat dua file ke memori.

- **`best_model.joblib`** menyediakan pipeline terlatih, urutan fitur, pemetaan kelas, parameter, dan ambang prediksi.
- **`eksperimen.csv`** menyediakan metrik dari baris dengan nama model yang sesuai dan `is_best_for_model=True`. Inilah asal skor pada halaman **Evaluasi Model**.

FastAPI memeriksa kecocokan fitur dan memastikan ada tepat satu baris terbaik untuk model terpilih. Setelah melatih ulang, mulai ulang layanan Python agar model dan skor yang baru dimuat bersama. Membuka ulang halaman browser saja tidak memuat ulang file di server.

### Saat pengguna menekan Prediksi status

```mermaid
sequenceDiagram
    participant R as React
    participant G as Go
    participant P as FastAPI
    participant M as Pipeline Random Forest
    R->>G: POST /api/predict
    G->>P: POST /predict
    P->>P: Validasi dan urutkan 15 fitur
    P->>M: predict_proba
    M-->>P: Probabilitas kelas Diare
    P-->>G: peluang_diare, kelas, catatan
    G-->>R: Hasil untuk Modul Klasifikasi
```

1. [Formulir React](../../frontend/src/components/ModelModules.jsx) mengirim data lewat [`api.js`](../../frontend/src/services/api.js). [Go](../../backend/api/routes.go) meneruskannya ke FastAPI.
2. `PredictionInput` memeriksa masukan. Contohnya, `umur_bulan` harus 0–59. Kecamatan, TD, RR, suhu, dan SpO2 boleh kosong. `FEATURE_FIELD_MAP` mengubah nama seperti `bb_kg` menjadi `BB (kg)`.
3. Pipeline menerapkan pengolahan fitur yang dipelajari saat pelatihan. FastAPI mengambil probabilitas kelas 1. Nilai minimal 0,50 menghasilkan **Berisiko diare**. Nilai di bawah 0,50 menghasilkan **Risiko rendah**.
4. React menampilkan hasil di **Prediction → Modul Klasifikasi**. Hasil disimpan sementara di halaman dan dihapus saat masukan diedit. Endpoint prediksi tidak menambahkan catatan ke warehouse atau ke `salah_tebak.csv`.

Contoh respons dari masukan uji `VALID_INPUT` di [`tests/test_api.py`](../../tests/test_api.py) dengan model lokal saat panduan dibuat, dibulatkan ke empat desimal.

```json
{
  "peluang_diare": 0.8561,
  "kelas": "Berisiko diare",
  "catatan": "Alat bantu skrining, bukan diagnosis"
}
```

Angka 85,61% di sini berlaku untuk **satu masukan contoh**. Skor 82,93% di halaman **Evaluasi Model** merangkum kinerja validasi pada banyak observasi.

### Saat pengguna membuka dashboard atau mengunggah data

[Go](../../backend/api/warehouse.go) membaca SQLite lokal `data/warehouse.db` dalam mode baca-saja. Pada [skema bintang](../../warehouse/ddl/schema.sql), satu baris `Fact_ObservasiBalita` mewakili satu observasi. Go menggabungkannya dengan `Dim_Balita`, `Dim_Wilayah`, `Dim_Waktu`, dan `Dim_FaktorKesehatan` untuk mendapatkan konteksnya.

| Rute di backend Go | Sumber atau tujuan | Hasil |
|---|---|---|
| `GET /api/dashboard/status` | SQLite | Status koneksi, jumlah observasi, jumlah ID berulang. |
| `GET /api/dashboard/data` | SQLite | Data observasi tanpa ID balita untuk grafik. |
| `GET /api/dashboard/kpi` | [Kueri KPI Go](../../backend/api/dashboard_kpi.go) | Ringkasan berdasarkan filter yang dipilih. |
| `GET /api/model-info` | FastAPI `/model-info` | Nama model, fitur, dan skor validasi dari eksperimen. |
| `POST /api/predict` | FastAPI `/predict` | Probabilitas dan kelas untuk satu masukan. |
| `POST /api/data-management/preprocess` | [Pemroses unggahan Python](../../app/preprocessing/uploads.py) | Pratinjau hasil pembersihan. Data aktif tetap sama. |
| `POST /api/data-management/load` | Python dan warehouse | **Muat ke Dashboard** mengganti seluruh data aktif. |

Pada instalasi lokal, unggahan yang berhasil dimuat menghasilkan `data/processed/warehouse.csv` dan memperbarui `data/warehouse.db`. Jika dijalankan sendiri, [`python etl/load/load.py`](../../etl/load/load.py) mengutamakan `warehouse.csv` dan memakai CSV bersih jika file unggahan belum ada. Perintah ini mengganti isi tabel. Pada Railway dengan `WAREHOUSE_BACKEND=mongodb`, [Python](../../app/mongo_warehouse.py) menyimpan data di MongoDB Atlas dan membuat salinan SQLite sementara untuk kueri Go.

**Mengapa angka di dashboard bisa berubah sementara F1 macro tetap sama?** Impor memperbarui observasi di warehouse. Model dan tabel eksperimen tetap memakai versi data saat pelatihan. Pada pemeriksaan lokal 16 Desember 2026, kedua versi memiliki 1.030 ID yang sama, tetapi 488 label berbeda.

| Sumber | Diare | Tidak Diare |
|---|---:|---:|
| CSV pelatihan | 873 | 157 |
| Warehouse lokal saat diperiksa | 567 | 463 |

Angka dashboard dapat berubah setelah impor berikutnya. Sebelum memakai versi unggahan untuk pelatihan ulang, telusuri perubahan labelnya. Untuk pengujian independen, gunakan observasi baru yang belum digunakan dalam proses pelatihan atau pemilihan parameter.

## 7. Percobaan langsung dengan train.csv dan test.csv

Contoh ini mengulang **satu lipatan luar** Random Forest. Model percobaan hanya berada di memori. Hasilnya dicetak di terminal tanpa menimpa model utama. Setelah kedua CSV tersedia, jalankan blok PowerShell berikut dari folder utama proyek.

```powershell
@'
import pandas as pd
from sklearn.metrics import f1_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from models.kode.latih_model import model_grids
from models.kode.umum import TARGET_COLUMN, TARGET_MAPPING, build_preprocessor

train = pd.read_csv("data/processed/train.csv")
test = pd.read_csv("data/processed/test.csv")
y_train = train.pop(TARGET_COLUMN).map(TARGET_MAPPING)
y_test = test.pop(TARGET_COLUMN).map(TARGET_MAPPING)

forest, grid = model_grids()["RandomForestClassifier"]
pipeline = Pipeline([("preprocessor", build_preprocessor()), ("classifier", forest)])
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
search = GridSearchCV(pipeline, grid, cv=cv, scoring="f1_macro")
search.fit(train, y_train)
print(search.best_params_)
print(round(f1_score(y_test, search.predict(test), average="macro"), 4))
'@ | python -
```

`pop()` memisahkan label agar model hanya menerima 15 fitur. `fit()` memilih parameter menggunakan 824 baris latih. Setelah pilihan terkunci, `predict()` menghasilkan prediksi untuk 206 baris uji.

Dengan data proyek saat panduan dibuat, terminal mencetak **0,8724**. Nilai ini cocok dengan `metrics_by_model → RandomForestClassifier → outer_folds` untuk `fold = 1` di [`nested_cv.json`](../../models/metrics/nested_cv.json). Untuk melaporkan seluruh evaluasi bersarang, gunakan rata-rata lima lipatan **0,8335**. Skor seleksi **0,8293** yang tampil di aplikasi berasal dari prosedur pada bagian 4.

## 8. Menjalankan aplikasi dan memeriksa hasil

Setelah memasang Python beserta dependensinya, Go, dan Node.js, jalankan `npm.cmd ci --prefix frontend` pada instalasi pertama. Di Windows, gunakan [`start-all.bat`](../../start-all.bat) untuk memulai layanan lokal.

```powershell
.\start-all.bat
```

Skrip menggunakan kembali layanan yang sudah aktif. Pada konfigurasi standar, skrip membuat warehouse jika belum ada. Buka [dashboard lokal](http://localhost:5173) dan gunakan terminal PowerShell lain untuk memeriksa tiap layanan.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8080/api/dashboard/status
$info = Invoke-RestMethod http://127.0.0.1:8080/api/model-info
$info.nama_model
$info.metrik.f1_macro
```

| Jika yang terjadi | Periksa |
|---|---|
| Dashboard muncul, tetapi prediksi gagal | Respons FastAPI di port 8000, alamat `MODEL_URL` di Go, serta keberadaan `best_model.joblib` dan `eksperimen.csv`. |
| Status warehouse mengembalikan 503 | Lokasi `WAREHOUSE_DB`, keberadaan file SQLite, dan kelengkapan lima tabel. |
| Evaluasi berhenti karena SHA-256 berbeda | Cocokkan `Get-FileHash data/processed/dataset_diare_balita_final_clean.csv -Algorithm SHA256` dengan `dataset_sha256` di metadata. Gunakan pasangan CSV dan model dari pelatihan yang sama. |
| Prediksi ditolak dengan 422 | Periksa nama kolom API, tipe data, dan rentang umur. CSV pelatihan memuat tiga observasi umur 60 bulan, sedangkan formulir dan API menerima 0–59 bulan. |

Untuk memeriksa konsistensi fitur, model, metrik, dan respons API tanpa menjalankan pelatihan penuh, gunakan tes berikut.

```powershell
python -m pytest tests/test_model.py tests/test_artefak_model.py tests/test_api.py -q
```
