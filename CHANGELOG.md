# Changelog

Dokumen ini mencatat perubahan penting pada proyek Analisis Risiko Diare Akut pada Balita Kelompok 07. Formatnya mengikuti [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## v1.0-final - 2026-12-13

### Added

- Tambahkan skema bintang SQLite, diagram ERD, dan proses ETL untuk mengisi tabel fakta observasi dan empat tabel dimensi. Tambahkan kueri analitik warehouse serta uji integritas referensial. (#70, #107)
- Tambahkan dashboard Nexa Analytics dengan filter, visualisasi profil balita, pola gizi, kesehatan keluarga, gejala, dan kualitas pencatatan. Tambahkan laporan PDF dan ekspor CSV. (#69, #73)
- Tambahkan pipeline klasifikasi, artefak model, model card, dan API prediksi FastAPI yang diakses melalui backend Go. (#71, #72)
- Tambahkan notebook EDA, baseline pembanding, nested cross-validation, dan permutation importance untuk evaluasi model. (#103, #104)

### Changed

- Tetapkan satu dataset final beserta dokumentasinya. Tambahkan alur preprocessing dan ekspor data bersih yang dapat dijalankan ulang. (#58, #61, #66, #67, #99)
- Hubungkan dashboard ke warehouse melalui backend Go dan tambahkan fitur Data Management untuk impor, preprocessing, ekspor CSV, dan pemuatan ke warehouse. (#75, #80, #86, #87)
- Pindahkan perhitungan KPI Dashboard ke endpoint agregat dan sesuaikan frontend agar memakai kontrak data tanpa ID balita. (#109, #110)
- Perbarui naskah hingga versi v03, daftar referensi, dan dokumen jurnal. Selesaikan dokumentasi repo dan proposal. (#74, #105, #106)

### Fixed

- Selaraskan konfigurasi ETL dengan dataset final dan skema bintang. Seragamkan kategori makanan dan sumber air saat preprocessing dan pemuatan data. (#63, #64, #66, #83, #100, #107)
- Sinkronkan artefak model, model card, dan angka naskah dengan metrik out-of-fold serta metadata dataset. (#101, #102)
- Hapus ID balita dari respons Dashboard dan tambahkan tes regresi untuk respons API serta ekspor CSV. (#108, #111)

### Ringkasan checkpoint

Nama dan rentang checkpoint mengikuti [panduan laporan mingguan](reports/weekly/README.md).

| Checkpoint | Ringkasan |
| --- | --- |
| CP1 – Proposal | Struktur repositori, dokumentasi dasar, dan bahan penyusunan proposal. (#2, #8, #106) |
| CP2 – Data Readiness | Persiapan dan validasi dataset, pipeline preprocessing, serta dokumentasi dataset final. (#9, #15, #61, #66, #67) |
| CP3 – Evaluasi Progres | Rencana analisis, laporan progres, dan persiapan ETL serta warehouse. (#33, #37, #39, #41) |
| CP4 – Prototipe | Dashboard analitik, skema bintang, model klasifikasi, dan API prediksi. (#69, #70, #71, #72, #73) |
| CP5 – Presentasi | EDA, evaluasi model lanjutan, naskah v03, pengujian privasi, dan dokumentasi akhir. (#103, #104, #105, #106, #111) |
