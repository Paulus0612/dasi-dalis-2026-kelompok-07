# Implementation Plan — Data Preprocessing

**Status:** Rencana Phase 2 saja; tidak ada source code atau subfolder yang dibuat.  
**Penanggung jawab:** Paulus

## 1. Struktur File yang Diusulkan

Semua path berikut **belum ada dan merupakan usulan**:

```text
app/preprocessing/
├── __init__.py
├── loader.py
├── understanding.py
├── profiling.py
├── integrity.py
├── cleaning.py
├── standardization.py
├── outlier_handling.py
├── transformation.py
├── validation.py
├── exporter.py
├── pipeline.py
├── schema.yaml
├── category_dictionary.yaml
└── tests/
    └── test_*.py
```

Pembuatan `app/preprocessing/` atau subfolder `tests/` memerlukan persetujuan sesuai kewajiban mempertahankan struktur panduan dosen. Tidak ada perubahan pada folder utama. Jangan membuat/memindahkan file dalam `etl/`, `warehouse/`, `models/`, `app/model/`, atau `paper/`.

## 2. Sepuluh Tahap Berurutan

### Tahap 1 — Data Loading

- **Modul/fungsi:** `loader.py:load_workbook`
- **Input:** `data/raw/dataset_diare_balita_FINAL_ID_ANK.xlsx`; konfigurasi schema.
- **Dependensi:** openpyxl, pandas.
- **Algoritma:** `.xlsx` saja; periksa sheet/header mentah sebelum Pandas; cek tepat satu sheet `Data Gabungan`; cek 21 header, duplicate/blank header, schema; explicit missing policy; ID string; file/row existence; SHA-256.
- **Test:** file hilang, ekstensi invalid, workbook rusak, sheet hilang/lebih, duplicate header, kolom hilang/ekstra, kosong, ID text, blank vs literal `"nan"`.
- **Acceptance:** fail-fast pada kesalahan wajib; schema tepat; jumlah baris tidak hard-coded; raw unchanged.

### Tahap 2 — Data Understanding

- **Modul/fungsi:** `understanding.py:classify_columns`
- **Input:** DataFrame hasil loader dan `schema.yaml`.
- **Dependensi:** Tahap 1.
- **Algoritma:** map 21 nama asli ke canonical snake_case, klasifikasi tipe, satuan, nullable, kategori/domain, rule, dan status keputusan.
- **Test:** schema lengkap, kolom tidak dikenal, tipe tidak sesuai, domain pending.
- **Acceptance:** semua kolom tercakup; aturan klinis tidak ditebak.

### Tahap 3 — Data Profiling

- **Modul/fungsi:** `profiling.py:profile_dataset`
- **Input:** DataFrame sumber dan schema.
- **Dependensi:** Tahap 1–2.
- **Algoritma:** profil read-only; representasi numerik sementara tervalidasi; conversion errors tercatat; SD `ddof=1`; quartile interpolation linear; metrik tanpa cukup n diberi status unavailable.
- **Test:** N/C/M baseline, completeness/missing rate, conversion errors, data kosong, n=1, no mutation.
- **Acceptance:** baseline regression N=1030, C=21, M=644; baseline bukan batas tetap.

### Tahap 4 — Data Integration Verification

- **Modul/fungsi:** `integrity.py:verify_integrity`
- **Input:** DataFrame, schema.
- **Dependensi:** Tahap 1–3.
- **Algoritma:** cek ID completeness/uniqueness, duplicate ID/rows, wilayah dan schema; tanpa join/merge/concat/asal_data.
- **Test:** missing/duplicate ID, conflict ID, duplicate rows, missing location.
- **Acceptance:** integritas teknis dilaporkan; tidak diklaim bukti integrasi sumber asli atau asal rumah sakit.

### Tahap 5 — Data Cleaning

- **Modul/fungsi:** `cleaning.py:clean_representations`
- **Input:** DataFrame salinan, rules.
- **Dependensi:** Tahap 2–4.
- **Algoritma:** trim whitespace; empty string -> missing; `TD='.'` -> NULL; pertahankan clinical missing; audit agregat tiap aturan.
- **Test:** whitespace, blank, TD placeholder, missing, duplicate conflict, no row deletion.
- **Acceptance:** tak ada imputasi; raw untouched; hanya perubahan representasi yang disetujui.

### Tahap 6 — Data Standardization

- **Modul/fungsi:** `standardization.py:standardize_categories`
- **Input:** DataFrame hasil cleaning dan `category_dictionary.yaml`.
- **Dependensi:** Tahap 5.
- **Algoritma:** exact mapping; unknown values menjadi issue; preserve source trace; tidak ada fuzzy location matching.
- **Test:** `Sumur`, `PDAM`, air sumur terlindungi, imunisasi mapping pending, unknown category.
- **Acceptance:** Sumur/PDAM dinormalisasi sesuai keputusan; air sumur terlindungi terpisah; mapping imunisasi dan lokasi menunggu konfirmasi.

### Tahap 7 — Outlier & Invalid Value Handling

- **Modul/fungsi:** `outlier_handling.py:flag_outliers_and_invalid_values`
- **Input:** numeric view tervalidasi, domain rules.
- **Dependensi:** Tahap 2–6.
- **Algoritma:** IQR dengan quartile linear; missing dikecualikan; IQR=0 homogen tidak outlier, IQR=0 bervariasi khusus review, tidak ada data numerik -> not computable; domain flags terpisah.
- **Test:** statistical outlier, domain invalid, IQR=0 homogen/bervariasi, empty numeric, missing.
- **Acceptance:** tidak ada penghapusan/penggantian; flags terpisah dari dataset utama; laporan agregat tanpa ID.

### Tahap 8 — Data Transformation

- **Modul/fungsi:** `transformation.py:transform_to_canonical_schema`
- **Input:** DataFrame kandidat, canonical mapping, rules.
- **Dependensi:** Tahap 1–7.
- **Algoritma:** cast sesuai schema; tanggal lengkap/bulan saja/null; target label asli `status_diare_label`; target numeric `status_diare`; unknown conversion/label jadi issue.
- **Test:** casts valid/error, date precision cases, target mapping, unknown target, output schema.
- **Acceptance:** canonical 21 kolom + 5 tambahan = 26; label asli terpelihara; no invented date; conversion error wajib tidak diubah diam-diam.

### Tahap 9 — Data Validation

- **Modul/fungsi:** `validation.py:validate_output`
- **Input:** 26 kolom, reports/issues dari tahapan sebelumnya.
- **Dependensi:** Tahap 1–8.
- **Algoritma:** schema/type/ID/target/domain/missing checks; before/after pada 21 kolom utama; hitung validity, retention, completeness dengan denominator eksplisit.
- **Test:** setiap severity, missing klinis diperbolehkan, target invalid, ID duplicate, schema mismatch, before-after.
- **Acceptance:** FAIL memblokir ekspor; WARNING perlu review; tidak ada klaim validitas klinis.

### Tahap 10 — Data Export

- **Modul/fungsi:** `exporter.py:export_versioned_dataset`
- **Input:** data lolos gate, metadata source/config/code.
- **Dependensi:** Tahap 9.
- **Algoritma:** gate FAIL menghentikan ekspor final. Gate WARNING boleh menghasilkan candidate lokal untuk review, tetapi candidate tidak dinyatakan/publikasikan sebagai dataset final sebelum warning ditinjau. Tulis versi CSV dan Excel tanpa overwrite; baca ulang dengan dtype schema; cek schema/N/kolom/ID/value/type/missing; round-trip mismatch memblokir publikasi final.
- **Test:** CSV/Excel, write failure, name collision, mismatch schema/value/type/missing/ID.
- **Acceptance:** manifest berisi source checksum, config/code version, timestamp dan quality summary; no DB/warehouse.

## 3. Pipeline Contract

- **Modul/fungsi:** `pipeline.py:run_preprocessing`
- **Urutan:** loader -> understanding -> profiling -> integrity -> cleaning -> standardization -> outlier handling -> transformation -> validation -> exporter.
- **Fail-fast:** load/schema wajib gagal menghentikan proses. Quality gate FAIL atau round-trip failure melarang ekspor final.
- **Reuse:** Notebook di `notebooks/data_cleaning/` memanggil modul yang sama; tidak ada duplikasi algoritma.
- **Integrasi:** React -> Go -> FastAPI -> preprocessing engine hanya rancangan konseptual di fase setelahnya; bukan bagian implementasi ini.

## 4. File Pendukung dan Lokasi Hasil

| Jenis | Lokasi usulan |
|---|---|
| Schema | `app/preprocessing/schema.yaml` |
| Category dictionary | `app/preprocessing/category_dictionary.yaml` |
| Unit tests (unittest) | `app/preprocessing/tests/` |
| Notebook dokumentasi | `notebooks/data_cleaning/` |
| Input read-only | `data/raw/` |
| CSV/XLSX hasil bersih berversi | `data/processed/` |
| Manifest/log agregat, contoh `preprocessing_manifest_v<versi>.json` | `data/metadata/` |
| Laporan kualitas agregat | `docs/laporan-kualitas-data/` |
| Spec, plan, progress, changelog, test report | `docs/preprocessing/` |
| Kamus data | `docs/data-dictionary/` |

Semua lokasi baru adalah usulan. `app/preprocessing/` adalah subfolder baru dan memerlukan persetujuan eksplisit sebelum dibuat. Lokasi test juga belum tersedia; gunakan `unittest` bawaan, tanpa menambah dependency.
