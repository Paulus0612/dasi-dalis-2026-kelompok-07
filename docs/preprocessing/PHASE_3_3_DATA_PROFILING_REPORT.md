# Phase 3.3 — Data Profiling Report

**Status:** Selesai untuk review  
**Penanggung jawab:** Paulus

## 1. Objective

Mengimplementasikan profiling deskriptif read-only untuk mengukur struktur, kelengkapan, duplikasi, keunikan, distribusi kategori, dan statistik numerik sebelum tahap cleaning.

## 2. Files Created or Modified

**Dibuat:**

- `app/preprocessing/profiling.py`
- `app/preprocessing/tests/test_profiling.py`
- `docs/preprocessing/PHASE_3_3_DATA_PROFILING_REPORT.md`

**Diperbarui:**

- `app/preprocessing/understanding.py`
- `app/preprocessing/tests/test_understanding.py`
- `app/preprocessing/schema.yaml`
- `app/preprocessing/category_dictionary.yaml`
- `app/preprocessing/loader.py`
- `docs/preprocessing/PROGRESS.md`
- `docs/preprocessing/CHANGELOG.md`
- `docs/preprocessing/TEST_REPORT.md`

Tidak ada file pada folder protected atau dataset sumber yang diubah.

## 3. Minor Correction Phase 3.2

Schema diperbarui ke `1.2.0` dan category dictionary ke `1.1.0`. Validasi sekarang memeriksa versi tersedia, dtype tujuan didukung, RR conditional dtype machine-readable, kelima reserved derived columns, mapping original/canonical unik, allowed values vs observed categories, approved mapping target, description, dan pemisahan target mapping Step 08. Pendekatan klinis tidak diselesaikan dengan asumsi.

## 4. Function Contract

```python
profile_dataset(
    dataframe,
    schema,
    numeric_columns,
    ddof=1,
    quartile_interpolation="linear",
)
```

Return adalah dictionary JSON-safe berisi overview, missing summary, per-column profile, duplicate summary, identifier summary, numeric statistics, category frequencies, numeric conversion issues, dan quality metrics.

## 5. Algorithm Explanation

1. Validasi DataFrame, schema, ddof, interpolation, ukuran, nama kolom, dan numeric columns.
2. Hitung overview dan missing secara agregat menggunakan `isna()`.
3. Hitung complete/incomplete rows tanpa menghapus atau mengubah baris.
4. Hitung duplicate rows, duplicate/missing/unique IDs, dan unique non-missing value count.
5. Buat numeric view sementara untuk delapan atribut numerik; boolean, tanggal, infinity, dan string non-numeric tidak dihitung sebagai nilai valid.
6. Hitung mean, median, sample SD, kuartil, dan conversion errors pada representasi numerik sementara.
7. Hitung frekuensi kategori pada nilai sumber tanpa mapping atau cleaning.
8. Konversi statistik ke representasi JSON-safe; NaN/Infinity tidak disertakan.

## 6. Mathematical Formulas

- Total cells = `N * C`
- Filled cells = `N * C - M`
- Overall missing rate = `M / (N * C) * 100`
- Completeness = `(N * C - M) / (N * C) * 100`
- Missing rate per column = missing column / N * 100
- Duplicate row/ID rate = duplicate count / N * 100
- Mean = `sum(xi) / n`
- Sample SD = `sqrt(sum((xi - mean)^2) / (n - 1))`
- Q1/Q3 = kuartil linear pada nilai numerik valid
- Category percentage = count category / non-missing denominator * 100

Pembagian dengan nol dicegah; statistik tanpa nilai valid berstatus `not computable`.

## 7. Dataset Overview

Workbook resmi menghasilkan:

- 1.030 observations
- 21 columns
- 21.630 total cells
- 20.986 filled cells
- 644 missing cells
- Completeness 97.0226537217%
- Overall missing 2.9773462783%
- 762 complete rows
- 268 rows with missing values

## 8. Missing and Completeness Analysis

Missing per kolom pada baseline:

- Kabupaten: 26
- Kecamatan: 13
- Tgl Diagnosa: 121
- TD: 121
- RR: 121
- Suhu: 121
- SpO2: 121
- Semua atribut lain: 0

Literal `nan` tetap teks menurut loading. Placeholder TD `.` tetap dipertahankan sampai cleaning.

## 9. Duplicate and Uniqueness Analysis

- Duplicate rows: 0
- Duplicate non-missing IDs: 0
- Unique non-missing IDs: 1030
- Missing IDs: 0

## 10. Numeric Descriptive Statistics

Delapan atribut numerik diprofilkan berdasarkan semantic type:

- Umur (bulan): Q1=9, Q3=30
- BB (kg): Q1=7.2, Q3=11.9
- TB (cm): Q1=68, Q3=85
- Frekuensi makan: Q1=3, Q3=5
- Frekuensi BAB: Q1=4, Q3=9
- RR: Q1=22, Q3=30
- Suhu: Q1=36.8, Q3=37.2
- SpO2: Q1=98, Q3=99

Tidak ada outlier flag pada Phase 3.3. Nilai klinis tidak dianggap invalid hanya karena berbeda dari nilai umum.

## 11. Category Frequency Summary

Frekuensi dihitung pada nilai sumber sebelum mapping. Denominator adalah nilai non-missing; missing dihitung terpisah. Nilai yang tidak terdaftar digabungkan sebagai `__UNLISTED_CATEGORY__` agar nilai bebas teks atau potensi identitas tidak dicetak sebagai kategori individual.

## 12. Unit Test Results

Command:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s app\preprocessing\tests -p "test_*.py" -v
```

Hasil aktual:

- Loader: 29 PASS
- Understanding: 30 PASS
- Profiling: 27 PASS
- Total: 86 PASS, 0 FAIL

Pylance diagnostic akan dicatat bila tersedia pada pemeriksaan final.

## 13. Regression Test Results

Regression resmi menggunakan:

```text
load_workbook -> classify_columns -> profile_dataset
```

Hasil: **62 PASS, 0 FAIL**. Pemeriksaan mencakup struktur, missing, complete rows, duplicate/ID, missing distribution, delapan Q1/Q3, mapping canonical, immutability, dan checksum.

## 14. DataFrame Immutability Verification

Test sintetis dan regression workbook membuktikan DataFrame identik sebelum dan sesudah profiling. Semua konversi numerik dilakukan pada Series/view sementara.

## 15. Source Checksum Verification

SHA-256 sebelum dan sesudah seluruh proses:

```text
e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9
```

Hash loader dan regresi workbook sama dengan referensi; sumber tidak berubah.

## 16. Acceptance Criteria

| Kriteria | Status |
|---|---|
| Minor correction Phase 3.2 selesai | PASS |
| Unit tests lama dan baru lulus | PASS — 86/86 |
| Regression workbook resmi lulus | PASS — 62/62 |
| Semua 21 atribut terprofil | PASS |
| Delapan atribut numerik dihitung | PASS |
| Rumus/denominator konsisten | PASS |
| Profiling tidak mengubah data | PASS |
| Tidak ada ID/nilai pasien pada report | PASS |
| Protected/anggota lain tidak berubah | PASS |

## 17. Limitations and Blockers

- Profiling belum memvalidasi domain klinis atau menghitung outlier.
- Category unknown/free text hanya diringkas secara agregat.
- Nilai klinis tidak diselesaikan sebagai valid/invalid tanpa keputusan domain resmi.
- Tidak ada blocker teknis untuk review Phase 3.3.

## 18. Scope Confirmation

Phase 3.3 selesai untuk review. Tidak ada implementasi Data Integration Verification, cleaning, standardization, outlier, transformation, validation, export, pipeline lengkap, API, database, warehouse, atau modeling. Tidak ada dependency yang ditambahkan.
