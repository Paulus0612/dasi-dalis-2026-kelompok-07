# Repository Audit — Fitur Data Preprocessing

**Tanggal audit:** 9 Desember 2026  
**Ruang lingkup:** Pemeriksaan repository secara read-only untuk persiapan fitur preprocessing.  
**Status:** Audit selesai; implementasi fitur belum dimulai.

> Audit ini tidak mengubah source code atau dataset, tidak menjalankan preprocessing/EDA, dan tidak membuka isi baris pasien. Informasi baseline dataset yang tidak ditemukan dalam repository ditandai sebagai informasi dari konteks permintaan, bukan hasil verifikasi langsung.

## 1. Repository Overview

Repository memiliki komponen frontend React, backend Go, service Python/FastAPI, ETL Python, data, notebook, dokumentasi, laporan, dan warehouse. Struktur utama yang diperiksa:

- `app/`: service Python; saat ini berisi service model minimal.
- `backend/`: backend Go; subfolder API, service, middleware, dan config masih berupa placeholder.
- `etl/`: satu skrip validasi kualitas data, konfigurasi, dan subfolder ETL yang sebagian besar masih placeholder.
- `frontend/`: aplikasi React + Vite dan dashboard awal.
- `data/`: sampel, CSV mentah, serta beberapa file hasil pemrosesan terdahulu.
- `notebooks/`: subfolder EDA, cleaning, baseline, dan eksperimen masih berupa placeholder.
- `docs/`: dokumentasi proyek dan definisi KPI; direktori preprocessing yang diminta belum ditemukan.
- `reports/`: laporan mingguan dan placeholder laporan lainnya.
- `warehouse/`: subfolder ERD, DDL, dimensi, fakta, skema, query, dan dokumentasi masih berupa placeholder.

**Diperiksa:** Entry point aplikasi yang ditemukan:

- React: [`frontend/src/main.jsx`](../../frontend/src/main.jsx), yang merender [`frontend/src/App.jsx`](../../frontend/src/App.jsx).
- Go: [`backend/main.go`](../../backend/main.go).
- FastAPI: [`app/model/main.py`](../../app/model/main.py).
- ETL/validasi: [`etl/validate.py`](../../etl/validate.py).

## 2. Existing Architecture

- **Frontend:** React dengan Vite. Dashboard utama berada dalam satu file `App.jsx` yang besar. Direktori `frontend/src/components`, `pages`, `services`, dan `config` tersedia, tetapi belum berisi modul aplikasi yang terlihat.
- **Backend API:** Go menggunakan `net/http`. Direktori `backend/api`, `services`, `middleware`, dan `config` belum berisi implementasi.
- **Python service:** FastAPI minimal berada di `app/model/main.py`. Skrip ETL berada terpisah di `etl/validate.py`.
- [`start-all.bat`](../../start-all.bat) membuka proses Vite, Go, dan Uvicorn secara terpisah.

## 3. Existing Preprocessing Components

Satu-satunya komponen ETL Python substantif yang ditemukan adalah [`etl/validate.py`](../../etl/validate.py). Skrip ini:

- Membaca berkas CSV atau Excel.
- Menormalkan nama kolom menjadi snake_case dan memiliki beberapa alias kolom.
- Menghitung missing value dan duplikasi.
- Memeriksa sejumlah nilai numerik, domain kategori, format kategori, dan konsistensi sederhana.
- Menghitung batas dan jumlah outlier menggunakan IQR.
- Menghitung distribusi target jika kolom target yang dikenali tersedia.
- Menulis laporan JSON dan CSV ke `etl/reports/`.

Skrip tersebut merupakan **validator/pembuat laporan kualitas**, bukan pipeline preprocessing lengkap berdasarkan metodologi yang disetujui. Belum ditemukan:

- Pemeriksaan schema yang fail-fast dengan kontrak schema dataset final.
- Dictionary mapping yang dikelola terpisah.
- Transformasi parsing tanggal, type casting, atau binary mapping sebagai pipeline.
- Validasi constraint menyeluruh terhadap schema output.
- Versioning data output dan round-trip validation.
- Mekanisme API untuk menjalankan preprocessing.

Skrip tidak mengimputasi missing value dan tidak menghapus outlier. Fungsi outlier hanya melaporkan temuan. Konfigurasi saat ini di [`etl/config/config.yaml`](../../etl/config/config.yaml) menunjuk ke CSV lama `data/raw/diare_balita_toba_raw.csv`, bukan workbook final pada konteks permintaan.

## 4. API Communication Flow

### Alur yang ditemukan

1. Frontend memuat `/diare_balita_toba_raw.csv` dari aset statis `frontend/public/`.
2. Backend Go menyediakan endpoint `GET /health` pada port default `8080`.
3. FastAPI menyediakan endpoint `GET /health`; perintah startup di `start-all.bat` memakai port `8000`.

Frontend tidak terlihat memanggil backend Go atau FastAPI. Backend Go tidak meneruskan permintaan ke FastAPI. [`frontend/vite.config.js`](../../frontend/vite.config.js) tidak mengatur proxy API.

### Kesimpulan alur

Dokumentasi menyebut alur `Frontend → Backend → App/Model`, tetapi alur itu belum terimplementasi untuk fitur data. Ketiga proses hanya dijalankan bersama oleh startup script; belum ditemukan endpoint upload, endpoint preprocessing, atau kontrak request/response di antara service.

## 5. Dataset Location and Schema

### Dataset final

Pencarian repository tidak menemukan berkas bernama `dataset_diare_balita_FINAL_ID_ANK(2).xlsx`. Panduan metodologi `docs/preprocessing/Panduan_Logika_Data_Preprocessing_Diare_Balita.pdf` dan direktori `docs/preprocessing/` juga tidak ditemukan sebelum laporan ini dibuat.

### Dataset lain yang ditemukan

- [`data/sample/Data_Diare_500_Balita.xlsx`](../../data/sample/Data_Diare_500_Balita.xlsx)
- [`data/raw/diare_balita_toba_raw.csv`](../../data/raw/diare_balita_toba_raw.csv)
- [`data/processed/dataset_diare_balita_cleaned_current.xlsx`](../../data/processed/dataset_diare_balita_cleaned_current.xlsx)
- [`data/processed/dataset_diare_balita_cleaned_current.csv`](../../data/processed/dataset_diare_balita_cleaned_current.csv)
- [`data/processed/dataset_diare_balita_incomplete.xlsx`](../../data/processed/dataset_diare_balita_incomplete.xlsx)
- [`frontend/public/diare_balita_toba_raw.csv`](../../frontend/public/diare_balita_toba_raw.csv)

Ada dua CSV bernama sama di lokasi berbeda; kesamaan isinya belum diperiksa. Isi file dataset tidak diperiksa dalam audit ini.

### Status schema

Informasi berikut berasal dari konteks permintaan, **belum diverifikasi langsung terhadap workbook**: 1.030 observasi, 21 atribut, satu sheet bernama `Data Gabungan`, data sudah tergabung, dan tidak ada sheet `Peta ID`.

Karena workbook final tidak ditemukan, jumlah baris/kolom, nama serta tipe kolom, sheet, dan domain nilai belum dapat dikonfirmasi. Tidak ada dasar untuk melakukan atau merekomendasikan Left Join.

Dokumentasi yang ada mengacu pada sumber dan schema lain:

- [`data/documentation/deskripsi_dataset_diare_balita.md`](../../data/documentation/deskripsi_dataset_diare_balita.md) mendeskripsikan dataset sampel 500 balita.
- [`docs/data-dictionary/dashboard-kpi-definitions.md`](../../docs/data-dictionary/dashboard-kpi-definitions.md) menyebut workbook dan header yang berbeda dari konteks dataset final.

Nama kolom atau domain dari dokumen lama tidak boleh diasumsikan berlaku pada dataset final.

## 6. Dependencies

### Python

[`requirements.txt`](../../requirements.txt) mendeklarasikan FastAPI, Uvicorn, joblib, pandas, scikit-learn, openpyxl, dan PyYAML.

Virtual environment `.venv` ditemukan dengan Python 3.12.6. Metadata paket yang ditemukan di environment tersebut:

- FastAPI 0.163.1
- Uvicorn 0.54.0
- pandas 2.3.3
- scikit-learn 1.9.1
- joblib 1.6.0
- NumPy 2.5.5

Pencarian metadata pada `.venv` tidak menemukan paket/distribution `openpyxl` maupun PyYAML. Keduanya dinyatakan di requirements, tetapi ketersediaan aktualnya perlu dikonfirmasi sebelum menjalankan skrip yang memerlukan Excel/YAML. Tidak ada dependency yang diinstal selama audit.

### Frontend dan Go

- [`frontend/package.json`](../../frontend/package.json) mendeklarasikan React, Vite, plugin React, dan oxlint. `package-lock.json`, `node_modules`, serta hasil build `dist` ditemukan.
- [`backend/go.mod`](../../backend/go.mod) menyatakan Go 1.24 dan tidak mendeklarasikan dependency eksternal.

## 7. Potential Integration Issues

1. **Dataset final dan PDF metodologi tidak ditemukan.** Schema serta aturan preprocessing spesifik belum dapat dicocokkan terhadap sumber acuan.
2. **Rujukan dataset tidak konsisten.** Frontend membaca CSV di `frontend/public/`, konfigurasi ETL menunjuk ke CSV di `data/raw/`, dan dokumentasi KPI menyebut workbook lain.
3. **Nama kolom berbeda antara validator dan dashboard.** Validator mengenali `status_diare`; dashboard menggunakan `gejala_diare_14_hari_terakhir`. Pemetaan schema harus ditetapkan berdasarkan workbook final dan data dictionary yang disetujui.
4. **Menu Data Cleaning belum menjalankan fitur cleaning.** Item navigasi tersebut belum terhubung ke section preprocessing; klik menu yang tidak memiliki section mengembalikan tampilan ke Overview. Menu Data Import juga menuju halaman Tentang Data, bukan upload.
5. **Tidak ada alur komunikasi API data.** Belum ada endpoint upload/preprocessing, proxy, atau kontrak antara React, Go, dan FastAPI.
6. **Risiko paparan data:** CSV dalam `frontend/public/` disajikan sebagai aset statis yang dapat diambil browser. Jika file tersebut memuat data individual, penyajian publik berisiko mengekspos data.
7. **Risiko laporan:** validator menyimpan temuan validasi dan beberapa nilai kategori tidak valid dalam JSON/CSV. Output perlu dibatasi aksesnya dan diperiksa sebelum dipublikasikan atau di-commit.
8. File di `data/processed/` memiliki nama “cleaned” dan “incomplete”, tetapi hubungan dan lineage-nya dengan workbook final serta aturan baru belum diverifikasi.

## 8. Recommended Folder Structure

Gunakan struktur ETL yang sudah tersedia, tanpa membangun ulang proyek:

```text
etl/
  transform/
    preprocessing.py          # fungsi transformasi yang reusable
  pipelines/
    preprocessing_pipeline.py # orkestrasi tahap preprocessing
  config/
    preprocessing_schema.yaml
    category_dictionary.yaml
  reports/                    # ringkasan agregat yang disanitasi
```

Simpan hasil sementara dan hasil final berversi di `data/interim/` dan/atau `data/processed/` sesuai kebijakan penyimpanan. Pisahkan logika preprocessing dari API: bila dashboard perlu menjalankannya, API Python sebaiknya menjadi adapter yang memanggil fungsi ETL, bukan menggandakan logika.

## 9. Recommended Implementation Plan

Rencana ini hanya untuk fase berikutnya; implementasi belum dimulai:

1. Sediakan workbook final dan PDF metodologi pada lokasi akses yang disetujui. Konfirmasikan schema tanpa menampilkan baris pasien.
2. Tetapkan kontrak input/output, expected columns, tipe, aturan domain, mapping kategori, dan kebijakan versi dengan pemilik data.
3. Implementasikan pipeline secara bertahap mengikuti 10 langkah metodologi dan gunakan fail-fast untuk file/schema input yang tidak sesuai.
4. Pertahankan missing klinis; outlier hanya ditandai untuk pemeriksaan dan tidak dihapus otomatis.
5. Tambahkan validasi output serta round-trip check pada file lokal berversi. Batasi laporan API/UI pada metadata dan agregat yang aman.
6. Setelah kontrak backend diputuskan, sambungkan UI ke endpoint terkontrol melalui Go dan FastAPI. Jangan menyajikan file pasien mentah sebagai aset statis.
7. Tambahkan pengujian memakai fixture sintetis/nonpasien untuk schema, nilai kosong, mapping, validasi, dan export. Jangan jalankan pipeline terhadap dataset asli sebelum review Phase 2.

## 10. Files to Create or Modify

**Tidak ada source code atau dataset yang diubah dalam audit ini.** File berikut merupakan kandidat untuk fase implementasi mendatang:

| Aksi fase berikutnya | File | Tujuan |
|---|---|---|
| Buat | `etl/transform/preprocessing.py` | Logika preprocessing reusable |
| Buat | `etl/pipelines/preprocessing_pipeline.py` | Orkestrasi urutan tahap preprocessing |
| Buat | `etl/config/preprocessing_schema.yaml` dan `category_dictionary.yaml` | Schema dan mapping yang disetujui |
| Buat | Modul test ETL | Pengujian fixture sintetis dan round-trip |
| Buat | Modul UI baru di `frontend/src/pages/` dan service API di `frontend/src/services/` | Halaman preprocessing dan komunikasi API |
| Modifikasi bila integrasi disetujui | `app/model/main.py` atau router FastAPI baru | Mendaftarkan endpoint preprocessing |
| Modifikasi bila integrasi disetujui | `backend/api/` dan `backend/main.go` | Endpoint/proxy backend yang tervalidasi |
| Modifikasi bila diperlukan | `frontend/src/App.jsx` dan `frontend/vite.config.js` | Navigasi halaman dan proxy development API |

Perubahan integrasi API sebaiknya dilakukan setelah kontrak dan batas akses file disepakati.

## 11. Risks and Recommendations

- Jangan menebak schema, asal rumah sakit, rentang klinis, atau arti kategori. File final dan PDF metodologi tidak tersedia untuk diverifikasi.
- Perlakukan file sumber sebagai read-only; tulis hasil ke file baru yang berversi dan memiliki metadata proses.
- Pertahankan missing klinis; jangan melakukan imputasi atau penghapusan outlier otomatis.
- Jangan log atau sajikan baris pasien, ID, atau nilai individual. Batasi laporan pada metrik agregat yang telah ditinjau.
- Tetapkan satu sumber data resmi melalui konfigurasi dan verifikasi perbedaan antara dua CSV yang ditemukan pada tahap yang disetujui.
- Konfirmasikan ketersediaan openpyxl dan PyYAML sebelum menjalankan pembacaan Excel/konfigurasi. Jangan menginstal dependency tanpa persetujuan.
- Jangan melakukan join dengan Peta ID; konteks dataset menyatakan dataset sudah tergabung dan workbook Peta ID tidak tersedia.

## 12. Conclusion

Repository memiliki fondasi React, Go, FastAPI, dan ETL, tetapi preprocessing saat ini terbatas pada skrip pelaporan kualitas dan belum membentuk pipeline terintegrasi. Workbook final serta PDF metodologi tidak ditemukan pada jalur repository yang diperiksa, sehingga schema dan metode belum bisa diverifikasi terhadap file sumber.

Lokasi yang paling sesuai untuk logika inti adalah ETL yang sudah tersedia, yaitu `etl/transform/` dan `etl/pipelines/`. Integrasi dashboard perlu menunggu definisi kontrak API dan persetujuan akses data. Audit berhenti pada tahap ini; Phase 2 belum dimulai.
