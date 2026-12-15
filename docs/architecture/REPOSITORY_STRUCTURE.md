# Struktur repository

Proyek Kelompok 07 menganalisis risiko kejadian diare akut pada balita berdasarkan faktor gizi dan kesehatan keluarga. Dashboard React menggunakan API Go untuk membaca warehouse SQLite dan mengakses layanan FastAPI.

| Lokasi | Isi |
| --- | --- |
| [`app/model/`](../../app/model/) | Layanan FastAPI untuk prediksi, informasi model, dan preprocessing unggahan. |
| [`app/preprocessing/`](../../app/preprocessing/) | Pipeline preprocessing, skema kolom, kamus kategori, dan pengujian Python. |
| [`backend/`](../../backend/) | API Go, konfigurasi, middleware CORS, dan tes backend. |
| [`data/`](../../data/) | Lokasi input mentah lokal, dokumentasi dataset, dan CSV hasil preprocessing. |
| [`docs/`](../) | Arsitektur, diagram, panduan instalasi, kamus data, analisis, proposal, dan laporan kualitas. |
| [`etl/`](../../etl/) | Ekstraksi, transformasi, validasi kualitas, pemuatan SQLite, dan tes loader. |
| [`frontend/`](../../frontend/) | Dashboard React dan Vite. Komponen, halaman, klien API, dan utilitas ada di `src/`. Tes ada di `tests/`. |
| [`models/`](../../models/) | Kode pelatihan dan evaluasi, hasil eksperimen, metrik, model card, dan artefak model. |
| [`notebooks/`](../../notebooks/) | Notebook preprocessing, EDA, baseline, dan evaluasi. |
| [`paper/`](../../paper/) | Draf naskah, gambar, referensi, template, dan bukti verifikasi jurnal. |
| [`reports/`](../../reports/) | Laporan mingguan dan petunjuk penyimpanan bukti audit. |
| [`warehouse/`](../../warehouse/) | ERD, DDL skema bintang, dokumentasi, dan kueri analitik. |

## Alur data

1. Workbook sumber untuk ETL ditempatkan di `data/raw/` sesuai [dokumentasi data](../../data/README.md). CSV hasil preprocessing yang digunakan loader berada di `data/processed/`.
2. Loader ETL mengisi `data/warehouse.db` sesuai [skema bintang](../../warehouse/ERD/erd.md). API Go membuka SQLite dalam mode baca-saja untuk menyediakan status, KPI, dan observasi tanpa ID balita.
3. Dashboard memanggil API Go. Go meneruskan preprocessing unggahan, prediksi, dan informasi model ke FastAPI. Pengguna dapat meninjau dan mengekspor hasil unggahan dari Data Management.

## Instalasi dan file lokal

- [Panduan instalasi Windows](../installation-guide/README.md) menjelaskan penggunaan `start-all.bat` dan pemeriksaan layanan.
- [Diagram arsitektur](../diagrams/README.md) memperlihatkan hubungan antarkomponen.
- SQLite, cache pytest, dan laporan kualitas hasil eksekusi ETL diabaikan Git. Konfigurasi lokal VS Code diabaikan dengan pengecualian `.vscode/settings.json` untuk pengaturan bersama.
- `data/raw/.gitkeep` menyiapkan lokasi input dengan nama path yang digunakan pipeline.
