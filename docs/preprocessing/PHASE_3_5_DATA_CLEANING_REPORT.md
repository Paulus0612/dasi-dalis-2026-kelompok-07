# Phase 3.5 — Rule-Based Data Cleaning Report

**Status:** Selesai untuk review  
**Penanggung jawab:** Paulus

## 1. Objective

Membersihkan representasi nilai berdasarkan aturan yang disetujui tanpa mengubah makna klinis, mengimputasi missing, menghapus observasi, atau mengubah identifier.

## 2. Files Created or Modified

**Dibuat:**

- `app/preprocessing/cleaning.py`
- `app/preprocessing/tests/test_cleaning.py`
- `docs/preprocessing/PHASE_3_5_DATA_CLEANING_REPORT.md`

**Diperbaiki untuk minor corrections:**

- `app/preprocessing/integrity.py`
- `app/preprocessing/tests/test_integrity.py`
- `app/preprocessing/understanding.py`
- `app/preprocessing/tests/test_understanding.py`
- `app/preprocessing/profiling.py`
- `app/preprocessing/tests/test_profiling.py`
- `app/preprocessing/__init__.py`
- `docs/preprocessing/PROGRESS.md`
- `docs/preprocessing/CHANGELOG.md`
- `docs/preprocessing/TEST_REPORT.md`

## 3. Minor Corrections

1. Geographic verification membedakan matched/unmatched/missing row count dan distinct pair count.
2. Location reference hanya menerima pasangan text non-empty.
3. Duplicate ID conflict memperlakukan numeric 8 dan 8.0 setara; string "8" tetap berbeda; missing setara tidak menyebabkan conflict.
4. Trim collision membedakan duplicate ID asli dan collision tambahan setelah trimming.
5. RR conditional dtype divalidasi secara eksplisit; fractional fallback tidak boleh diselesaikan dengan rounding.
6. Profil kategori membedakan dictionary unavailable, not catalogued, dan catalogued.

## 4. Function Contract

```python
clean_representations(
    dataframe,
    trim_strings,
    empty_to_missing,
    placeholder_rules,
)
```

Return: `(cleaned_dataframe, cleaning_audit)`.

Input copy tidak dimutasi. Audit berisi rule version, row/column/missing before-after, rule counts, actual changed cells, duplicate unresolved issues, retention, completeness, dan status.

## 5. Algorithm and Cleaning Rules

1. Validasi DataFrame, `ID BALITA`, `TD`, duplicate column names, dan konfigurasi boolean.
2. Placeholder rules hanya menerima TD dan titik `"."`.
3. Salin DataFrame secara mendalam.
4. Untuk string non-ID: trim awal/akhir bila diaktifkan.
5. String kosong/whitespace menjadi `pd.NA` bila `empty_to_missing=True`.
6. String `"."` pada TD menjadi `pd.NA`; titik pada kolom lain tidak berubah.
7. Identifier tidak ditrim atau ditransformasi.
8. Nilai `"nan"` dan `"None"` tetap dipertahankan sebagai literal string bila memang tersimpan sebagai teks.
9. Baris, duplicate, conflict ID, dan missing tidak dihapus.
10. Audit menghitung satu sel aktual sekali meskipun melewati lebih dari satu aturan.

## 6. Mathematical Formulas

- Data retention = `N_after / N_before × 100%`
- Missing change = `M_after - M_before`
- Completeness = `(N × C - M) / (N × C) × 100%`
- Audit actual changed cells dihitung dari posisi sel unik yang nilainya berbeda.

## 7. Before-After Quality Metrics

| Metrik | Sebelum | Sesudah |
|---|---:|---:|
| Rows | 1030 | 1030 |
| Columns | 21 | 21 |
| Total cells | 21630 | 21630 |
| Filled cells | 20986 | 20985 |
| Missing cells | 644 | 645 |
| Complete rows | 762 | 761 |
| Incomplete rows | 268 | 269 |
| TD missing | 121 | 122 |
| TD `"."` placeholder | 1 | 0 |
| Trimmed cells | - | 0 |
| Empty-to-missing | - | 0 |
| Placeholder replacement | - | 1 |
| Actual changed cells | - | 1 |
| Data retention | - | 100% |
| Completeness | 97.0226537217% | 97.01803051317614% |

## 8. Cleaning Audit

Audit mencatat rule identifier `rule_based_data_cleaning`, rule version `1.0.0`, perubahan per kolom, missing per kolom, replacement, retention, unresolved duplicate/conflict, dan jumlah identifier whitespace yang dilaporkan bukan dimodifikasi.

Tidak ada nilai ID atau nilai pasien individual dalam audit.

## 9. Unit Test Results

Command aktual:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s app\preprocessing\tests -p "test_*.py" -v
```

| Modul | Test |
|---|---:|
| Loader | 29 |
| Understanding | 32 |
| Profiling | 33 |
| Integrity | 36 |
| Cleaning | 30 |
| **Total** | **160** |

**160 PASS, 0 FAIL**.

## 10. Regression Assertions

Regression resmi memakai lima tahap:

```text
load_workbook
-> classify_columns
-> profile_dataset
-> verify_integrity
-> clean_representations
```

**30 pemeriksaan PASS, 0 FAIL**.

Pemeriksaan mencakup baseline before/after, unique/duplicate ID, duplicate row/conflict, placeholder TD, actual changes, retention, completeness, idempotence, immutability, dan checksum.

## 11. Input Immutability and Source Checksum

DataFrame input sama sebelum dan sesudah cleaning. Salinan cleaned idempotent pada eksekusi kedua.

SHA-256 sebelum dan sesudah regresi tetap:

```text
e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9
```

## 12. Acceptance Criteria

| Kriteria | Status |
|---|---|
| Minor corrections selesai | PASS |
| Seluruh unit test lulus | PASS — 160/160 |
| Regression baseline lulus | PASS — 30/30 |
| Cleaning hanya aturan disetujui | PASS |
| Tidak ada imputasi | PASS |
| Tidak ada penghapusan observasi | PASS |
| Identifier tidak berubah | PASS |
| Audit reconciliates actual changes | PASS |
| Cleaning idempotent | PASS |
| Dataset asli tidak berubah | PASS |

## 13. Known Limitations and Pending Decisions

- Hanya trimming string non-ID, empty/whitespace, dan placeholder TD yang diterapkan.
- Missing klinis tidak diimputasi.
- Duplicate/conflict tetap unresolved dan tidak dipilih sebagai data benar.
- Mapping sumber air, imunisasi, target, wilayah, dan keputusan klinis belum diterapkan.

## 14. Scope Confirmation

Phase 3.5 selesai untuk review. Tidak ada Data Standardization, Outlier Handling, Transformation, Validation, Export, pipeline, API, dashboard, warehouse, atau commit/push.
