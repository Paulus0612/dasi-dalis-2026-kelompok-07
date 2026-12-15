# Status M1–M3 dan Panduan Commit

**Tanggal pemeriksaan:** 11 Desember 2026  
**Tujuan:** mencatat kesesuaian implementasi M1–M3 dan langkah Git yang dapat dijalankan setelah perubahan ditinjau.

## Ringkasan status

| Masalah | Status | Bukti dan catatan |
|---|---|---|
| M1 — satu dataset | Sesuai untuk cakupan M1 | Hanya workbook final berada di `data/raw/`; `.gitkeep` dipertahankan di `data/sample/` dan `data/processed/`. `data/README.md` mencatat ukuran 1.030 × 21, sheet, SHA-256, dan aturan satu dataset. |
| M2 — ekspor preprocessing | Implementasi selesai; catatan uji di bawah | Runner mengorkestrasi tahap publik 3.1–3.6 serta mengekspor CSV, XLSX, dan JSON ringkasan. Tes menggunakan DataFrame sintetis. |
| M3 — ETL ke dataset final | Sesuai | ETL memakai sumber dan CSV final, menjalankan quality validation sebelum load SQLite, serta menggunakan strategi replace transaksional. |

M1–M3 kini memakai satu CSV hasil preprocessing sebagai keluaran bersama. Runner ETL memanggil runner preprocessing; transform ETL memeriksa CSV tersebut dan tidak mengulang cleaning.

## Bukti verifikasi

- Workbook final berukuran 1.030 × 21 dan SHA-256 cocok dengan `data/README.md`.
- Runner preprocessing menghasilkan `dataset_diare_balita_final_clean.csv` berukuran 1.030 × 21, file Excel, dan `ringkasan_preprocessing.json` dengan schema `1.2.0`.
- Tes runner sintetis dan tes loader SQLite lulus melalui `unittest` (4 tes).
- Pipeline ETL berhasil memvalidasi 1.030 baris dan memuat 1.030 baris ke tabel `dataset_diare_balita`.
- Quality gate menghasilkan `WARNING` untuk missing `Kabupaten` dan `Kecamatan`; tidak ada kegagalan. Nilai missing dipertahankan.
- `pytest` tidak terpasang di environment saat pemeriksaan, sehingga perintah `python -m pytest app/preprocessing/tests -q` belum dapat dijalankan. Tidak ada dependency baru yang ditambahkan.
- Preprocessing tidak menghapus baris, mengimputasi missing klinis, atau membuang outlier.

## Rujukan lama yang ditangani pada tahap berikutnya

Sebagian rujukan lama masih berada di luar cakupan perubahan M1–M3 dan perlu ditangani sesuai urutan kerja:

- `data/documentation/deskripsi_dataset_diare_balita.md` masih menjelaskan `Data_Diare_500_Balita.xlsx` (M4).
- `frontend/src/App.jsx` dan `frontend/public/diare_balita_toba_raw.csv` masih merujuk dataset dashboard lama (M6). Prompt M1 secara khusus meminta file frontend tersebut tidak dihapus pada M1.

Karena itu, M1–M3 yang selesai tidak berarti seluruh proyek sudah konsisten; tindak lanjut M4 dan M6 tetap diperlukan.

## Kondisi Git saat panduan dibuat

- Branch aktif: `fix/18-etl-dataset-final`, terhubung ke `origin/fix/18-etl-dataset-final`.
- Belum ada perubahan yang di-stage.
- Perubahan kode/dokumentasi dan hasil ekspor terlihat di `git status`. Jangan memakai `git add -A` sebelum memeriksa setiap file.

## Panduan commit manual

Periksa bahwa branch aktif memang branch/Issue yang dituju. Ganti `XX` dengan nomor Issue yang benar-benar ada. Perintah berikut hanya panduan; belum ada commit atau push yang dilakukan.

### 1. Tinjau perubahan kode dan dokumentasi M2

```powershell
git status --short
git diff --check
git add app/preprocessing/run_pipeline.py
git add app/preprocessing/tests/test_run_pipeline.py
git add docs/preprocessing/PROGRESS.md
git add docs/preprocessing/M1_M3_STATUS_AND_COMMIT_GUIDE.md
git add etl/pipelines/pipeline.py
git diff --cached --check
git diff --cached --stat
git diff --cached
```

Jika staged diff sudah benar:

```powershell
git commit -m "feat: tambah runner ekspor preprocessing (#XX)"
```

### 2. Tinjau file ekspor sebelum memutuskan apakah akan di-commit

File XLSX berisi data baris-per-baris. Sesuai catatan M2/M13, **pastikan repository GitHub berstatus private dan aksesnya sesuai sebelum mengunggah file data**. `warehouse/warehouse.db` juga merupakan keluaran lokal dan tidak termasuk commit M2; jangan stage database itu.

Setelah pemeriksaan privasi disetujui, file ekspor M2 dapat ditinjau dan di-commit terpisah:

```powershell
git add data/processed/dataset_diare_balita_final_clean.xlsx
git add data/processed/ringkasan_preprocessing.json
git diff --cached --stat
git diff --cached
```

Commit ekspor hanya setelah yakin file yang di-stage memang boleh disimpan di GitHub:

```powershell
git commit -m "data: tambah hasil ekspor preprocessing (#XX)"
```

CSV final sudah terlacak; jangan menambahkannya ulang jika tidak ada perubahan yang memang dimaksud.

### 3. Push dan buat Pull Request

Sesudah commit yang ditinjau:

```powershell
git status --short
git push
```

Buat PR dari branch aktif, tautkan Issue yang benar, dan sertakan hasil tes. Jangan menandai tes `pytest` lulus sebelum perintah tersebut berhasil dijalankan.
