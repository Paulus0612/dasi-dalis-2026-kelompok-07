# Penjelasan Backend dan Model

Dokumen ini menjelaskan bagaimana backend, warehouse, dan model klasifikasi
bekerja di proyek analisis risiko diare balita. Istilah "model" di sini
mencakup dua hal: **model data** untuk menyimpan observasi dan **model machine
learning** untuk memperkirakan status diare.

## 1. Gambaran umum

Aplikasi memiliki dua layanan backend:

1. **Backend Go** menjadi pintu masuk dashboard. Ia menyediakan API dashboard,
   membaca data warehouse, dan meneruskan permintaan prediksi atau pengolahan
   unggahan ke layanan Python.
2. **Layanan Python FastAPI** menjalankan model machine learning, memvalidasi
   masukan prediksi, dan memproses file data yang diunggah.

Data analitik disimpan dalam warehouse berbentuk skema bintang. Pada
pengembangan lokal, sumber utamanya SQLite (`data/warehouse.db`). Pada
deployment Railway, data dapat disimpan di MongoDB Atlas; layanan Python
menyediakan snapshot SQLite sementara agar API Go tetap dapat membaca kueri
dashboard.

```text
Browser (React)
      |
      v
Backend Go :8080
  |                 \
  | kueri dashboard  \ proxy prediksi, model-info, unggahan
  v                    v
SQLite warehouse    FastAPI :8000
  (lokal)               |             \
                        v              v
                  model joblib    preprocessing / ETL
                                      |
                                      v
                               SQLite atau MongoDB
```

## 2. Struktur direktori terkait

```text
backend/
├── main.go                 # Entry point backend Go untuk lokal/Docker
├── config/config.go        # Pembacaan konfigurasi dan nilai default
├── middleware/cors.go      # Kebijakan CORS untuk frontend
├── api/
│   ├── routes.go           # Registrasi endpoint dan reverse proxy ke Python
│   ├── warehouse.go        # Kueri observasi dan status warehouse
│   └── dashboard_kpi.go    # Filter dan perhitungan ringkasan dashboard
├── cmd/railway/
│   ├── main.go             # Entry point deployment Railway
│   ├── auth.go             # Login, sesi, dan proteksi halaman/API
│   └── login.html          # Halaman login yang di-embed
└── tests/                  # Tes API, warehouse, KPI, konfigurasi, dan CORS

app/
├── model/
│   ├── main.py             # FastAPI, validasi prediksi, pemuatan model
│   └── Dockerfile          # Image layanan Python
├── mongo_warehouse.py      # Akses dan snapshot MongoDB untuk Railway
└── preprocessing/
    ├── uploads.py          # Endpoint unggah, preprocessing, dan pemuatan data
    ├── schema.yaml         # Skema dan aturan kolom sumber
    ├── category_dictionary.yaml
    └── *.py                # Pembersihan, standardisasi, validasi, dan audit

etl/
├── extract/                # Membaca sumber data
├── transform/              # Menjalankan transformasi dataset
├── load/                   # Membentuk dan memuat skema bintang
└── pipelines/pipeline.py   # Mengorkestrasi preprocessing dan ETL

models/
├── kode/
│   ├── umum.py             # Definisi fitur, target, pemroses, dan loader data
│   ├── latih_model.py      # Pencarian model, validasi, dan penyimpanan model
│   ├── evaluasi.py         # Evaluasi OOF, importance, dan salah tebak
│   └── nested_cv.py        # Evaluasi nested cross-validation
├── trained/best_model.joblib
├── experiments/eksperimen.csv
├── metrics/                # Metadata dan hasil evaluasi
└── model_card/model-card.md

warehouse/
└── ddl/schema.sql          # Definisi tabel fakta dan dimensi
```

## 3. Backend Go: API untuk dashboard

Backend Go dibuat menggunakan `net/http`. Saat mulai berjalan, ia membaca
konfigurasi, mendaftarkan rute, menyiapkan listener, lalu membungkus handler
dengan middleware CORS. Konfigurasi utamanya:

| Variabel | Kegunaan | Default lokal |
|---|---|---|
| `HOST` | Alamat listener Go | `127.0.0.1` |
| `PORT` | Port listener Go | `8080` |
| `MODEL_URL` | Alamat layanan FastAPI untuk reverse proxy | `http://localhost:8000` |
| `FRONTEND_URL` | Origin frontend yang diizinkan oleh CORS | `http://localhost:5173` |
| `WAREHOUSE_DB` | Path file SQLite warehouse | `data/warehouse.db` |

### Endpoint Go

| Endpoint | Fungsi |
|---|---|
| `GET /health` | Pemeriksaan kesehatan proses Go. Pada Railway, pemeriksaan ini juga memastikan layanan model merespons. |
| `GET /api/dashboard/data` | Membaca seluruh observasi untuk dashboard dan mengembalikan kolom yang diperlukan frontend. ID balita tidak disertakan. |
| `GET /api/dashboard/status` | Status warehouse, jumlah observasi, dan jumlah ID berulang. |
| `GET /api/dashboard/kpi` | Ringkasan KPI dengan filter kabupaten, kecamatan, kelompok umur, jenis kelamin, pencarian, dan periode. |
| `POST /api/predict` | Meneruskan permintaan ke endpoint `/predict` milik FastAPI. |
| `GET /api/model-info` | Meneruskan permintaan ke endpoint `/model-info` milik FastAPI. |
| `POST /api/data-management/preprocess` | Meneruskan unggahan untuk diproses dan dipratinjau tanpa mengganti warehouse. |
| `POST /api/data-management/load` | Meneruskan unggahan untuk diproses lalu dimuat sebagai data warehouse aktif. |

Go membaca SQLite dalam mode baca-saja untuk endpoint dashboard. Dengan begitu,
permintaan baca tidak membuat database baru bila file warehouse belum tersedia.
Kesalahan koneksi atau skema dikembalikan sebagai respons layanan tidak
tersedia, bukan sebagai data kosong.

KPI dihitung di sisi Go melalui kueri warehouse. Filter yang tidak dikenali
ditolak dengan status `400`. Kueri juga menjaga agar nilai kosong dan tanggal
yang hanya memiliki informasi bulan tidak diperlakukan sebagai tanggal lengkap.

### Perbedaan proses lokal dan Railway

- **Lokal/Docker Compose:** proses Go memakai `backend/main.go`. Data dashboard
  dibaca dari SQLite lokal.
- **Railway:** proses dimulai dari `backend/cmd/railway/main.go`. Handler login
  melindungi dashboard dan API. Bila backend warehouse adalah MongoDB, Go
  meminta layanan Python menyegarkan snapshot sebelum meneruskan permintaan
  dashboard. Kredensial Atlas tetap berada di layanan Python, bukan di Go atau
  frontend.

## 4. Model data warehouse

Warehouse menggunakan pola **skema bintang**: satu tabel fakta menyimpan
observasi balita dan empat tabel dimensi menyimpan konteksnya.

```text
Dim_Balita ─────────┐
Dim_Wilayah ────────┤
Dim_Waktu ──────────┼── Fact_ObservasiBalita
Dim_FaktorKesehatan ┘
```

### Tabel fakta

`Fact_ObservasiBalita` menyimpan satu baris per observasi. Kolom utamanya
meliputi:

- `observasi_key`: kunci unik observasi.
- `balita_key`, `wilayah_key`, `waktu_key`, `faktor_key`: foreign key ke tabel
  dimensi.
- Umur, berat badan, tinggi badan, frekuensi makan, frekuensi BAB, bentuk feses,
  tekanan darah (`td`), laju napas (`rr`), suhu, dan SpO2.
- `status_diare`: label biner, `1` untuk Diare dan `0` untuk Tidak Diare.

### Tabel dimensi

| Tabel | Informasi |
|---|---|
| `Dim_Balita` | `balita_key`, ID balita, dan jenis kelamin. ID balita hanya digunakan untuk relasi dan pemeriksaan kualitas; endpoint dashboard tidak mengirimkan ID tersebut ke frontend. |
| `Dim_Wilayah` | Kabupaten dan kecamatan. |
| `Dim_Waktu` | Tanggal, bulan, dan tahun. |
| `Dim_FaktorKesehatan` | Sumber air, pengelolaan air, kebiasaan cuci tangan, imunisasi rotavirus, dan jenis makanan. |

Kunci utama dan relasi antar tabel didefinisikan di
[`warehouse/ddl/schema.sql`](../../warehouse/ddl/schema.sql). Kolom observasi
yang tidak menjadi atribut dimensi tetap disimpan langsung pada tabel fakta.

## 5. Layanan Python dan API model

FastAPI memuat artefak model dan hasil eksperimen pada saat startup. Startup
gagal secara eksplisit bila file model/eksperimen tidak ada, fitur pada artefak
tidak sama dengan fitur API, atau hasil eksperimen tidak memiliki tepat satu
baris model terbaik. Hal ini mencegah service berjalan dengan definisi fitur
yang tidak cocok.

### Endpoint Python

| Endpoint | Fungsi |
|---|---|
| `GET /health` | Memeriksa layanan model. |
| `POST /predict` | Memvalidasi fitur satu balita dan mengembalikan probabilitas serta kelas risiko. |
| `GET /model-info` | Mengembalikan nama model, daftar fitur, dan metrik validasi. |
| `POST /api/data-management/preprocess?format=...` | Membaca dan menstandardisasi unggahan untuk pratinjau. |
| `POST /api/data-management/load?format=...` | Memproses unggahan dan mengganti data warehouse aktif. |
| `POST /internal/warehouse/refresh` | Endpoint internal untuk menyegarkan snapshot MongoDB yang dipakai Railway. |

### Bentuk masukan prediksi

`PredictionInput` adalah model validasi Pydantic. Field tambahan yang tidak
dikenal ditolak (`extra="forbid"`), spasi di awal/akhir string dibuang, dan
field numerik memiliki batas nilai. Masukan terdiri dari:

| Field API | Makna / aturan |
|---|---|
| `umur_bulan` | Umur, bilangan bulat 0 sampai 59. |
| `jenis_kelamin` | Jenis kelamin. |
| `kecamatan` | Kecamatan; boleh kosong/tidak diberikan. |
| `bb_kg`, `tb_cm` | Berat dan tinggi, harus lebih besar dari 0. |
| `jenis_makanan_dalam_24_jam_terakhir` | Jenis makanan. |
| `frekuensi_makan_dalam_24_jam_terakhir` | Frekuensi makan, bilangan bulat minimal 0. |
| `sumber_air`, `pengelolaan_air_dimasak` | Informasi sumber dan pengolahan air. |
| `cuci_tangan`, `imunisasi_rotavirus` | Informasi kesehatan keluarga. |
| `td` | Tekanan darah; opsional. |
| `rr`, `suhu`, `spo2` | Pengukuran klinis; opsional. |

Sebelum inferensi, nama field API diterjemahkan menjadi nama kolom training,
kemudian disusun dalam urutan fitur model. Endpoint memanggil `predict_proba`
untuk kelas `1` (Diare). Jika probabilitas sama dengan atau lebih besar dari
ambang yang tersimpan di artefak, hasilnya `Berisiko diare`; jika tidak,
`Risiko rendah`. Respons juga menyertakan catatan bahwa hasil ini alat bantu
skrining, bukan diagnosis.

## 6. Model machine learning

### Target dan fitur

Target adalah `Status Diare`, dengan pemetaan `Tidak Diare = 0` dan
`Diare = 1`. Model memakai 15 fitur berikut:

1. Umur (bulan)
2. Jenis Kelamin
3. Kecamatan
4. BB (kg)
5. TB (cm)
6. Jenis makanan dalam 24 jam terakhir
7. Frekuensi makan dalam 24 jam terakhir
8. Sumber Air
9. Pengelolaan Air (Dimasak)
10. Cuci tangan
11. Imunisasi Rotavirus
12. TD
13. RR
14. Suhu
15. SpO2

`Frekuensi BAB 24 jam` dan `Bentuk feses` dikeluarkan karena keduanya menjadi
dasar penentuan status diare dan berisiko menyebabkan **kebocoran target**.
`ID BALITA` bukan fitur prediksi; `Kabupaten` dan `Tgl Diagnosa` juga tidak
digunakan dalam daftar fitur yang ditetapkan.

### Preprocessing dan pemilihan model

Preprocessing dibuat sebagai bagian dari pipeline scikit-learn agar setiap
fold validasi mempelajari transformasinya hanya dari data latih:

- Fitur numerik: nilai kosong diisi median, lalu distandardisasi dengan
  `StandardScaler`.
- Fitur kategorikal: nilai kosong diisi kategori yang paling sering muncul,
  lalu diubah dengan one-hot encoding. Kategori baru saat inferensi diabaikan
  oleh encoder (`handle_unknown="ignore"`).

Skrip pelatihan membandingkan Logistic Regression, Random Forest, dan Histogram
Gradient Boosting. Grid search memilih parameter menggunakan
`RepeatedStratifiedKFold` 5 fold × 10 ulangan (seed 42). Kriteria pemilihan
utama adalah F1 macro. Dua `DummyClassifier` juga dihitung sebagai baseline,
tetapi tidak masuk kandidat model terbaik.

Artefak `models/trained/best_model.joblib` menyimpan pipeline terpilih,
urutan fitur, ambang 0,50, pemetaan kelas, parameter terbaik, hash dataset,
jumlah data, dan metadata versi/runtime. Hasil percobaan per konfigurasi
disimpan di `models/experiments/eksperimen.csv`.

Dokumentasi model melaporkan Random Forest sebagai model terpilih. F1 macro
validasi berulang pada pencarian model adalah `0.8293 ± 0.0253`, sedangkan
nested cross-validation melaporkan `0.8335 ± 0.0251`. Keduanya berasal dari
rancangan evaluasi berbeda dan tidak boleh dianggap sebagai angka yang saling
bertentangan atau sebagai jaminan kinerja di luar dataset. Data latih berisi 1.030
baris dengan distribusi tidak seimbang (873 Diare, 157 Tidak Diare), sehingga
metrik kelas minoritas perlu diperhatikan secara khusus.

Dashboard per 16 Desember 2026 menggunakan `dataset_diare_balita_v.xlsx` dengan 567 label Diare dan 463 Tidak Diare. Semua ID juga muncul di data latih dan 488 label berubah. Impor tidak melatih ulang model. Hasil validasi di atas hanya berlaku untuk versi pelatihan. Untuk validasi independen, tim perlu menyiapkan observasi yang tidak digunakan dalam pelatihan.

Skrip evaluasi tambahan membuat metrik out-of-fold, confusion matrix,
permutation importance, dan daftar salah prediksi. Hasil-hasil tersebut
tersimpan di `models/evaluation/` dan `models/metrics/`. Permutation importance
bersifat eksploratif, bukan bukti sebab-akibat.

## 7. Alur pemrosesan data dan model

### Data warehouse/dashboard

1. Sumber data mengikuti skema 21 kolom pada
   `app/preprocessing/schema.yaml`.
2. Pipeline preprocessing membaca sumber, memeriksa integritas, membersihkan
   representasi nilai, dan menstandardisasi kategori.
3. Pipeline ETL memvalidasi CSV hasilnya lalu memuat dimensi dan fakta ke
   warehouse.
4. Go membaca warehouse untuk mengirim observasi/status/KPI ke dashboard.

Untuk Data Management, unggahan CSV atau Excel diproses terlebih dahulu untuk
pratinjau. Aksi **Muat ke Dashboard** kemudian mengganti seluruh data aktif di
warehouse. Ini bukan proses penambahan baris.

### Prediksi

1. Frontend mengirim data ke `POST /api/predict` pada Go.
2. Go meneruskan request ke FastAPI `/predict`.
3. Pydantic memvalidasi tipe dan batas nilai.
4. FastAPI memetakan field ke kolom model dan pipeline memproses fitur.
5. Model menghitung probabilitas Diare, lalu ambang artefak menentukan label
   risiko.
6. Go meneruskan hasil ke frontend.

**Mengunggah dataset tidak melatih ulang model.** Unggahan dapat mengganti data
warehouse, sementara model dan metriknya tetap merujuk ke artefak training yang
telah dibuat sebelumnya. Pelatihan ulang dijalankan terpisah menggunakan
`python -m models.kode.latih_model`, kemudian hasil evaluasi diperbarui melalui
skrip evaluasi terkait.

## 8. Menjalankan dan menguji komponen

- Pengembangan lokal: `go run .` dari folder `backend`, dan layanan Python
  dijalankan dengan Uvicorn sesuai konfigurasi proyek.
- Docker Compose menjalankan container frontend, backend, dan model secara
  terpisah; Go berkomunikasi dengan model melalui jaringan internal Compose.
- Deployment Railway menggabungkan dashboard dan Go dalam layanan publik,
  sedangkan Python berjalan di `127.0.0.1:8000` sebagai layanan internal.

Tes backend dapat dijalankan dari folder `backend` dengan `go test ./...`.
Tes Python yang mencakup model/API dapat dijalankan dari root proyek dengan
`python -m pytest tests -q`.

## 9. Batasan dan interpretasi

- Prediksi hanya alat bantu skrining; bukan diagnosis dan bukan satu-satunya
  dasar keputusan klinis.
- Data latih tidak seimbang. Sensitivitas/recall untuk Diare dan Tidak Diare
  sebaiknya dinilai terpisah, bukan hanya dari akurasi atau satu skor gabungan.
- Evaluasi dilakukan pada dataset yang tersedia dan belum membuktikan
  generalisasi ke fasilitas, periode, atau populasi lain.
- Data warehouse proyek berisi informasi kesehatan. Batasi akses terhadap
  dashboard, unggahan, database, kredensial, dan backup.
