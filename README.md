# DA DS 2026 - Kelompok 07

[![CI](https://github.com/bnsrsrg03/da-ds-2026-kelompok-07/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/bnsrsrg03/da-ds-2026-kelompok-07/actions/workflows/ci.yml)

## Analisis Risiko Kejadian Diare Akut pada Balita Berdasarkan Faktor Gizi dan Kesehatan Keluarga

## Deskripsi Proyek

Proyek ini membahas analisis risiko kejadian diare akut pada balita berdasarkan faktor gizi dan kesehatan keluarga. Penelitian ini dilakukan untuk mengetahui hubungan antara faktor-faktor yang berkaitan dengan kondisi gizi balita dan kesehatan keluarga terhadap kejadian diare akut.

Dalam pengembangannya, proyek ini menerapkan pendekatan Data Analytics dan Data Science yang mencakup pengumpulan dan pengolahan data, proses ETL, penyimpanan data pada data warehouse, analisis data, serta pengembangan model untuk membantu mengidentifikasi risiko kejadian diare akut pada balita.

Hasil pengolahan dan analisis data akan disajikan melalui dashboard agar informasi yang diperoleh dapat lebih mudah dipahami.

## Tujuan Proyek

- Mengidentifikasi faktor gizi dan kesehatan keluarga yang berkaitan dengan kejadian diare akut pada balita.
- Melakukan pengolahan dan analisis data berdasarkan variabel penelitian.
- Menganalisis pola dan hubungan antarvariabel terhadap kejadian diare akut.
- Mengembangkan model analisis risiko berdasarkan data yang tersedia.
- Menyajikan hasil analisis melalui dashboard.

## Anggota Kelompok dan Peran

| No | Nama | NIM | Peran | Tanggung jawab utama |
|---|---|---|---|---|
| 1 | Jesica Napitupulu | 41424007 | APP / Deployment Engineer | Aplikasi web/mobile, API model, deployment, pengujian |
| 2 | Binsar Siregar | 41424038 | ML Engineer | Feature engineering, modelling, tuning, evaluasi, pemilihan model terbaik |
| 3 | Febri Silaen | 41424040 | Project Manager | Timeline, logbook mingguan, komunikasi dengan dosen, pembagian tugas |
| 4 | Paulus Manurung | 41424047 | Data Engineer | Akuisisi data, ETL, data warehouse/skema bintang, kualitas data |
| 5 | Johanna Tampubolon | 41424049 | Data Analyst / Viz Designer | EDA, desain dashboard, visualisasi advance, storytelling |

## Struktur Repository

Repository ini memiliki beberapa direktori utama dengan fungsi sebagai berikut:

- `data/` - Menyimpan sampel data dan tautan ke data lengkap.
- `etl/` - Menyimpan skrip Extract, Transform, Load (ETL).
- `warehouse/` - Menyimpan DDL skema bintang dan ERD.
- `notebooks/` - Menyimpan notebook untuk EDA, baseline, dan eksperimen model.
- `models/` - Menyimpan model terlatih dan model card.
- `app/` - Menyimpan service model berbasis Python.
- `frontend/` - Menyimpan kode dashboard menggunakan React.
- `backend/` - Menyimpan API Go untuk membaca warehouse SQLite dan menghubungi layanan model.
- `paper/` - Menyimpan naskah jurnal dan informasi target jurnal.
- `reports/weekly/` - Menyimpan laporan perkembangan proyek setiap minggu.
- `docs/` - Menyimpan proposal, data dictionary, dan laporan kualitas data.

## Teknologi yang Digunakan

| Teknologi | Versi |
|---|---|
| Python | 3.14.7 (metadata pelatihan model) |
| Go | 1.26.0 (dideklarasikan di `backend/go.mod`) |
| Node.js | 22.23.2 |
| React | 19.3.1 |
| scikit-learn | 1.10.0 (metadata pelatihan model) |
| SQLite | 3.54.1 (dibawa oleh `modernc.org/sqlite` v1.64.0) |

## Menjalankan Aplikasi

Pada instalasi lokal standar, dashboard membaca `data/warehouse.db` melalui API Go. Untuk melihat analitik lokal, cukup jalankan Go dan React. Layanan Python diperlukan untuk preprocessing unggahan, prediksi, dan evaluasi model. Deployment Railway menggunakan [MongoDB Atlas](#warehouse-mongodb-atlas-di-railway) dengan bantuan layanan Python.

### Instalasi Python

Untuk mereproduksi pelatihan model, gunakan Python **3.14.7** sesuai metadata artefak. Di Windows, buat virtual environment dari root proyek dan pasang dependensi runtime.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
python -m pip install -r requirements.txt
```

Untuk pengujian, pelatihan ulang, atau mengerjakan notebook dan naskah, pasang juga dependensi pengembangan.

```powershell
python -m pip install -r requirements.txt -r requirements-dev.txt
```

### Mulai cepat di Windows

Setelah dependensi frontend dan Python terpasang, jalankan satu perintah dari folder utama proyek.

```powershell
.\start-all.bat
```

Buka [dashboard](http://localhost:5173) dan biarkan terminal layanan tetap terbuka. Skrip memeriksa backend Go di port 8080, Vite di 5173, serta model Python di 8000. Layanan yang sudah aktif digunakan kembali. Jika skrip melaporkan port sedang dipakai, periksa alamat yang ditampilkan sebelum menutup proses apa pun.

Skrip menggunakan Python dari `.venv` jika tersedia. Warehouse bawaan dibuat dari CSV hanya jika file belum ada dan `WAREHOUSE_DB` belum ditentukan. Jika model belum tersedia, halaman analitik tetap dapat digunakan.

### Hosting di Railway

Satu layanan `dashboard` menjalankan React dan API Go di port publik yang sama. Model Python hanya mendengarkan di `127.0.0.1:8000`. Jalankan satu replika. [Volume persisten Railway](https://docs.railway.com/volumes/reference) pada `/app/data` mempertahankan salinan SQLite sebelum migrasi.

#### Warehouse MongoDB Atlas di Railway

Sumber data produksi adalah database `dasi_dalis_07` di Atlas. Di MongoDB Compass, buka koneksi tersimpan **Atlas - Kelompok 07** dengan hak baca, kemudian pilih database tersebut. Untuk komputer lain, gunakan [panduan koneksi Compass](https://www.mongodb.com/docs/compass/connect/) dan akun baca yang diizinkan. Jangan menyalin kredensial layanan ke frontend atau menyimpan URI di Git.

Kelima koleksi bernama `Fact_ObservasiBalita`, `Dim_Balita`, `Dim_Wilayah`, `Dim_Waktu`, dan `Dim_FaktorKesehatan`. Setiap `_id` sama dengan primary key pada [skema warehouse](warehouse/documentation/README.md). Go menggunakan kueri SQL yang sama untuk membaca snapshot lokal sementara dari Atlas. Saat ada permintaan dashboard, Python memperbarui snapshot yang sudah berumur 10 detik atau lebih. Unggahan lewat Data Management mengganti kelima koleksi dalam satu transaksi dan membatalkan cache. File SQLite lama tidak mengikuti perubahan di Atlas.

| Variabel layanan | Fungsi |
|---|---|
| `MONGODB_URI` | URI SRV Atlas dengan hak baca-tulis khusus database ini. Simpan sebagai rahasia di Railway. |
| `WAREHOUSE_BACKEND` | `mongodb` untuk produksi Atlas. Default instalasi baru adalah `sqlite`. |
| `MONGODB_BOOTSTRAP` | `0` untuk operasi normal. Hanya setel `1` saat migrasi awal dari volume yang sudah berisi data. |

Untuk migrasi pertama, jalankan dengan backend `sqlite`, URI yang benar, dan `MONGODB_BOOTSTRAP=1`. Proses ini menolak menimpa koleksi yang berisi data, memeriksa hasil impor terhadap sumber, dan mengaktifkan Atlas untuk proses tersebut jika berhasil. Setelah memeriksa log migrasi, tetapkan `WAREHOUSE_BACKEND=mongodb` dan `MONGODB_BOOTSTRAP=0` bersamaan. Sesudah deploy, jalankan `python deploy/railway/publish.py --verify-only` dan periksa nama warehouse serta jumlah observasi. Cadangkan Atlas sebelum mengganti dataset. Mengembalikan backend ke SQLite akan menampilkan data lama.

#### Membuat atau memperbarui deployment

Untuk proyek Railway **baru**, jalankan perintah berikut dari root repository dengan Python 3.12+ dan Node.js 22+ beserta npm. Skrip memakai Railway CLI melalui `npx`, membuka [login Railway](https://docs.railway.com/cli/login) bila diperlukan, membuat proyek dan volume sesuai [konfigurasi infrastruktur](.railway/railway.ts) di region Amsterdam, lalu memasang domain HTTPS dan memeriksa akses. Penggunaan layanan dan volume mengikuti paket akun Railway.

```powershell
python deploy/railway/publish.py --import-csv
```

Gunakan `--import-csv` hanya dengan izin pemilik data. Tanpa opsi ini, skema dibuat kosong. Jika ada beberapa workspace, tambahkan `--workspace ID` sesuai daftar yang ditampilkan. Folder `data/` tidak ikut dikirim saat build. Skrip memeriksa autentikasi sebelum mengunggah CSV melalui HTTPS dan melewati impor jika sudah ada observasi.

Buka `/login` di domain HTTPS dashboard. Nama pengguna `team` sudah terisi. Salin nilai **Railway → dashboard → Variables → DASHBOARD_PASSWORD** dan tempel di kolom kata sandi. Izinkan cookie situs ini. Sesi berlaku selama 8 jam atau sampai layanan dimulai ulang. Gunakan **Keluar** di sidebar untuk mengakhiri sesi. Login ini juga memberi akses untuk mengganti data. Batasi pembagiannya kepada anggota yang berwenang.

Untuk memperbarui deployment yang sudah tertaut ke folder ini, periksa tujuan dengan `npx.cmd -y @railway/cli@5.84.0 status`. Jika proyek dan lingkungan tujuan sesuai, jalankan kedua perintah berikut.

```powershell
npx.cmd -y @railway/cli@5.84.0 up --service dashboard
python deploy/railway/publish.py --verify-only
```

Jika unggahan awal terputus, gunakan `python deploy/railway/publish.py --verify-only --import-csv`. Deployment dengan CLI memakai berkas lokal dan tidak mengatur deploy otomatis dari GitHub.

Jika mengubah konfigurasi infrastruktur, jalankan `npm.cmd ci --prefix .railway --ignore-scripts` dan `npx.cmd -y @railway/cli@5.84.0 config plan`. Periksa rencana sebelum menjalankan `npx.cmd -y @railway/cli@5.84.0 config apply`. Variabel layanan dikelola terpisah di Railway.

### Deployment dengan Docker Compose

Docker menjalankan frontend Nginx, API Go, dan service model Python sebagai container terpisah. Ketiganya tetap dapat dikelola bersama dengan Compose. Database SQLite tetap berada di host dan tidak disalin ke image.

Pastikan Docker Engine dan Compose tersedia, serta `data/warehouse.db` sudah ada dan berisi skema warehouse yang benar. Jika perlu, buat database menggunakan langkah [Menyiapkan warehouse](#menyiapkan-warehouse). Kemudian dari root repository:

```powershell
docker compose config
docker compose up --build -d
docker compose ps
Invoke-RestMethod http://localhost:8080/api/dashboard/status
```

Dashboard tersedia di [http://localhost:8080](http://localhost:8080). Lihat log dengan `docker compose logs -f`; hentikan layanan dengan `docker compose down`. Data yang dimuat melalui fitur Data Management disimpan ke direktori host yang sama.

Untuk memakai direktori data lain, atur `DATA_DIR` ke direktori yang berisi `warehouse.db` sebelum menjalankan Compose. Untuk mengganti port lokal, atur `WEB_PORT`. Kedua nilai ini hanya mengubah lokasi data dan port web; backend dan model tidak dipublikasikan sebagai port host.

Secara default, port web hanya terikat ke `127.0.0.1`. **Jangan membuka aplikasi langsung ke internet tanpa autentikasi dan pembatasan akses**: API saat ini tidak memiliki autentikasi, termasuk endpoint Data Management yang dapat mengganti isi warehouse. Untuk deployment publik, taruh reverse proxy ber-TLS dan kontrol akses di depan frontend. Data proyek berisi informasi kesehatan; simpan warehouse dan backup di lokasi yang aksesnya dibatasi.

#### Akses publik melalui domain

Untuk server Ubuntu yang memiliki IP publik, Docker, dan domain, Compose menyediakan Caddy sebagai reverse proxy opsional dengan HTTPS otomatis dan Basic Auth. Backend dan model tetap berada di jaringan Docker internal. Pastikan DNS `A` (dan `AAAA` jika digunakan) domain mengarah ke server serta port masuk `80/tcp`, `443/tcp`, dan `443/udp` diizinkan oleh firewall server dan provider. Jika server berada di belakang router, teruskan port `80` dan `443` ke server tersebut.

Di server, pastikan `data/warehouse.db` tersedia. File ini diabaikan Git dan tidak ikut terunggah saat clone; salin dari sumber yang berizin melalui kanal aman atau buat ulang warehouse di server. Jangan commit database ke repository.

Salin `.env.example` menjadi `.env`, lalu isi `DOMAIN` dan `AUTH_USER`:

```sh
cp .env.example .env
nano .env
```

Buat hash kata sandi secara interaktif agar kata sandi asli tidak masuk ke command history:

```sh
docker run --rm -it caddy:2-alpine caddy hash-password
```

Masukkan hash yang dihasilkan ke `AUTH_HASH` di `.env` dengan tanda petik tunggal, lalu jalankan dari root repository:

```sh
docker compose --profile public up --build -d
docker compose --profile public ps
docker compose --profile public logs -f caddy
```

Buka `https://<DOMAIN>` dan masuk dengan kredensial yang sudah ditetapkan. Jangan commit `.env` atau membagikan hash/kata sandi. Basic Auth adalah satu gerbang login bersama, bukan pengganti kebijakan perlindungan data atau audit akses. Untuk data kesehatan nyata, batasi pengguna yang diberi kredensial; pertimbangkan VPN atau SSO organisasi jika tersedia.

### Menyiapkan warehouse

Jika `data/warehouse.db` sudah ada, langsung jalankan backend. Untuk membuat ulang warehouse lokal, loader membaca `data/processed/warehouse.csv` dari unggahan terakhir. Jika file itu belum ada, loader menggunakan CSV bawaan dari konfigurasi ETL. Periksa sumber yang aktif sebelum menjalankan perintah berikut dari root proyek.

```powershell
python -m pip install -r requirements.txt
python etl/load/load.py
```

Menjalankan loader kembali akan **mengganti isi tabel fakta dan empat dimensi** dari CSV tersebut. Perubahan Excel mentah tidak otomatis masuk ke dashboard. Setelah pemuatan selesai, klik **Muat ulang data** untuk membaca ulang SQLite dengan filter aktif.

### Menjalankan dashboard

Untuk menjalankan layanan secara manual, mulai backend dari root proyek di terminal pertama.

```powershell
cd backend
go run .
```

Di terminal kedua, mulai frontend dari root proyek.

```powershell
cd frontend
npm ci
npm run dev
```

Buka alamat yang dicetak Vite, biasanya [http://localhost:5173](http://localhost:5173). Indikator **Warehouse terhubung** menampilkan jumlah observasi sesuai filter dan total observasi. Jika koneksi gagal, periksa backend lalu klik **Coba lagi**.

### Upload dan ekspor Data Management

Di **Data Management**, klik **Data Import** untuk membuka pemilih file. Pilih file `.csv` berformat UTF-8 atau workbook `.xlsx`, `.xls`, `.xlsm`, atau `.xlsb` dengan 21 kolom dataset proyek. Klik **Jalankan preprocessing** untuk menampilkan tabel hasil. Tombol **Ekspor CSV** muncul setelah preprocessing berhasil dan mengunduh seluruh hasil. Untuk workbook, sistem memilih sheet `Data Gabungan` jika tersedia, atau sheet pertama jika tidak tersedia.

Pratinjau dan ekspor tidak mengubah warehouse. Klik **Muat ke Dashboard** untuk mengganti seluruh data aktif. Pada Railway dengan MongoDB Atlas, kelima koleksi diperbarui dalam satu transaksi. Pada SQLite lokal, aplikasi menyimpan hasil impor di `data/processed/warehouse.csv`. Impor tidak melatih ulang model. Metrik di halaman model tetap merujuk pada data latih sebelumnya.

### Memeriksa koneksi

```powershell
Invoke-RestMethod http://127.0.0.1:8080/api/dashboard/status
```

- `GET /api/dashboard/status` memeriksa skema dan mengembalikan `status`, `recordCount`, serta `duplicateIdCount` untuk seluruh dataset. `duplicateIdCount` menghitung ID berbeda yang muncul lebih dari sekali.
- `GET /api/dashboard/kpi` mengembalikan ringkasan agregat untuk jumlah observasi, balita unik, ID berulang, tanggal diagnosis lengkap, rata-rata usia dan berat, serta status diare. Filter opsional menggunakan parameter `county`, `district`, `period`, `ageGroup`, `sex`, dan `search` dengan nilai filter Dashboard. `search` memeriksa kabupaten dan kecamatan. Rata-rata dan proporsi bernilai `null` jika penyebutnya kosong.
- `GET /api/dashboard/data` mengembalikan array `records` dengan 20 kolom per observasi tanpa ID balita. Gunakan hanya di lingkungan internal yang berizin.
- Ketiga endpoint mengembalikan HTTP 503 saat warehouse tidak tersedia atau skemanya belum sesuai. Backend membuka file dalam mode baca-saja.

Secara bawaan, Go mendengarkan di `127.0.0.1:8080`. Untuk memakai file lain, atur `$env:WAREHOUSE_DB` ke path absolut sebelum menjalankan Go. Konfigurasi ini hanya mengubah file yang dibaca backend. Lokasi penulisan ETL mengikuti `etl/config/config.yaml`. Pengaturan alamat API tersedia di [panduan frontend](frontend/README.md).

### Service Model Python

Aktifkan virtual environment dan pasang dependensi dari root proyek.

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Kemudian jalankan service model:

```powershell
uvicorn app.model.main:app --reload --port 8000
```

Pastikan seluruh dependency yang dibutuhkan sudah terinstal sebelum menjalankan masing-masing komponen.

### Validasi Kualitas Data

Pasang dependency Python:

```powershell
python -m pip install -r requirements.txt
```

Jalankan laporan validasi untuk dataset mentah CSV atau Excel:

```powershell
python etl/validate.py --input data/processed/dataset_diare_balita_final_clean.csv
```

Laporan hasil validasi disimpan di `etl/reports/laporan_kualitas.json` dan `etl/reports/laporan_kualitas.csv`.

## Hasil utama

- [Alur data, pelatihan model, backend, dan lokasi hasil](docs/architecture/ALUR_DATA_PELATIHAN_DAN_BACKEND.md)
- [Model card](models/model_card/model-card.md)
- [Metrik nested cross-validation](models/metrics/nested_cv.json)
- [Metrik OOF](models/metrics/metrik_oof.json)
- [Metadata model](models/metrics/metadata_model.json)

## Menjalankan tes

Pasang dependensi pengembangan sesuai petunjuk instalasi, lalu jalankan perintah berikut dari root repository.

```powershell
python -m pytest -q
cd backend
go test ./...
cd ../frontend
npm test
```

## Reproduksi pelatihan model

Dengan Python 3.14.7 dan dependensi pengembangan terpasang, jalankan perintah berikut dari root repository. Jalankan di salinan kerja terpisah jika artefak asli perlu disimpan karena pelatihan menulis ulang model, metadata, dan tabel eksperimen.

```powershell
python -m models.kode.latih_model
```

Bandingkan SHA-256 dataset, model terpilih, dan rerata F1 macro dari pelatihan dengan [metadata model](models/metrics/metadata_model.json). Metadata artefak saat ini mencatat F1 macro **0,8293** untuk Random Forest pada seleksi model.

## Arsitektur

```mermaid
flowchart LR
    CSV["data/processed CSV"]
    LOAD["etl/load/load.py"]
    DB["data/warehouse.db<br/>Fact_ObservasiBalita + Dim_Balita, Dim_Wilayah, Dim_Waktu, Dim_FaktorKesehatan"]
    DASHBOARD_API["backend Go<br/>/api/dashboard/*"]
    REACT["frontend React"]
    PREDICT_API["backend Go<br/>/api/predict, /api/model-info"]
    FASTAPI["FastAPI<br/>app/model/main.py"]

    CSV --> LOAD --> DB --> DASHBOARD_API --> REACT
    REACT --> PREDICT_API --> FASTAPI
```

## Privasi data

Data dalam repository berisi data kesehatan anak. Repository bersifat privat, dan endpoint data hanya digunakan untuk lingkungan internal.

## Status Proyek

Proyek saat ini berada dalam tahap pengembangan. Pengolahan data, analisis, pengembangan model, dokumentasi, dan implementasi aplikasi dilakukan secara bertahap sesuai dengan pembagian tugas kelompok.
