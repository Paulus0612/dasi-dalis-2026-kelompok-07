# Phase 3.6 — Data Standardization Report

**Status:** Selesai untuk review  
**Penanggung jawab:** Paulus

## 1. Objective

Menyeragamkan kategori Sumber Air menggunakan exact approved mapping tanpa mengubah makna data, target, immunisasi pending, lokasi, ID, atau nilai klinis.

## 2. Files Created or Modified

**Dibuat:**

- `app/preprocessing/standardization.py`
- `app/preprocessing/tests/test_standardization.py`
- `docs/preprocessing/PHASE_3_6_DATA_STANDARDIZATION_REPORT.md`

**Diperbaiki untuk minor correction:**

- `app/preprocessing/cleaning.py`
- `app/preprocessing/tests/test_cleaning.py`
- `app/preprocessing/profiling.py`
- `app/preprocessing/tests/test_profiling.py`
- `app/preprocessing/understanding.py`
- `app/preprocessing/tests/test_understanding.py`
- `app/preprocessing/__init__.py`
- `docs/preprocessing/PROGRESS.md`
- `docs/preprocessing/CHANGELOG.md`
- `docs/preprocessing/TEST_REPORT.md`

## 3. Minor Corrections

- Empty/whitespace-only string menjadi missing terpisah dari trimming.
- Audit trimming nol bila trim_strings=False.
- Cleaning dapat menerima schema untuk melaporkan missing required/target dan ID.
- Profil kategori membedakan dictionary unavailable, catalogued, dan not_catalogued.
- Target mapping menolak float, boolean, mapping terbalik, dan mapping tidak lengkap.

## 4. Function Contract

```python
standardize_categories(
    dataframe,
    category_dictionary,
    location_reference=None,
)
```

Return: `(standardized_dataframe, standardization_audit)`.

Audit JSON-safe berisi dictionary version, row/column count, missing, mapping applications, changed cells, category frequencies, distinct counts, pending count, unknown count, coverage, location status, target protection, retention, unresolved issues, dan execution status.

## 5. Approved Mapping Rules

- `Sumur -> Air sumur`: 52 observasi.
- `PDAM -> Air PDAM`: 21 observasi.
- Total actual changed cells: 73.
- Air kemasan, Air sumur, Air sumur terlindungi, Air PDAM, dan Sumber air lainnya dipertahankan.
- Air sumur terlindungi tidak menjadi Air sumur.

## 6. Pending and Unknown Categories

Mapping `Ya -> Sudah` dan `Tidak -> Belum` pada Imunisasi Rotavirus tetap pending. 121 observasi dicatat dan tidak diubah.

Unknown categories dipertahankan. Kecamatan tetap not_catalogued meskipun entri dictionary tersedia tanpa kategori; nilai kecamatan tidak dianggap invalid atau diganti.

## 7. Algorithm and Mathematical Formulas

1. Validasi DataFrame, 21 struktur kolom utama, duplicate columns, dictionary version, dan mapping.
2. Tolak mapping sendiri, chain/cycle, mapping target tidak approved, dan mapping di luar whitelist V1.
3. Salin DataFrame.
4. Terapkan exact matching pada Sumber Air.
5. Hitung category frequencies sebelum/sesudah.
6. Hitung changed positions unik dan pending/unknown observasi.
7. Jalankan second-pass untuk idempotence.

Mapping rate:

`changed non-missing cells / non-missing source values × 100%`

Category reduction:

`(distinct_before - distinct_after) / distinct_before × 100%`

Data retention:

`N_after / N_before × 100%`

## 8. Before-After Category Distribution

| Kategori | Sebelum | Sesudah |
|---|---:|---:|
| Air sumur | 238 | 290 |
| Air kemasan | 262 | 262 |
| Air PDAM | 218 | 239 |
| Air sumur terlindungi | 219 | 219 |
| Sumber air lainnya | 20 | 20 |
| Sumur | 52 | 0 |
| PDAM | 21 | 0 |

Distinct Sumber Air:

- Sebelum: 7
- Sesudah: 5

## 9. Standardization Audit

Audit mencatat 73 mapping applications dan 73 actual changed cells. Tidak ada nilai ID, lokasi bebas, atau baris individual yang dicetak.

## 10. Unit Test Results

Command:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s app\preprocessing\tests -p "test_*.py" -v
```

| Modul | Test |
|---|---:|
| Loader | 29 |
| Understanding | 35 |
| Profiling | 33 |
| Integrity | 36 |
| Cleaning | 33 |
| Standardization | 32 |
| **Total** | **198** |

**198 PASS, 0 FAIL**.

## 11. Regression Results

Regresi resmi menggunakan alur:

```text
load_workbook
-> classify_columns
-> profile_dataset
-> verify_integrity
-> clean_representations
-> standardize_categories
```

**31 pemeriksaan PASS, 0 FAIL**.

Verifikasi:

- Shape: 1030 × 21
- Missing: 645
- Complete/incomplete: 761/269
- Unique IDs: 1030
- Duplicate IDs/rows/conflicts: 0
- Actual changed: 73
- Imunisasi pending: 121 observasi
- Imunisasi, lokasi, ID, dan target tetap identik
- Data retention: 100%
- Completeness: 97.01803051317614%
- Second pass: 0 new change

## 12. Immutability and Source Checksum

DataFrame input dan dictionary tidak dimutasi. Standardisasi kedua kali menghasilkan DataFrame identik.

SHA-256 workbook:

```text
e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9
```

Checksum sebelum dan sesudah seluruh regresi sama.

## 13. Acceptance Criteria

| Kriteria | Status |
|---|---|
| Minor corrections selesai | PASS |
| Semua unit test lulus | PASS — 198/198 |
| Regression baseline lulus | PASS — 31/31 |
| Exact approved mapping lulus | PASS |
| Sumber Air 7 -> 5 kategori | PASS |
| Pending mapping tidak diterapkan | PASS |
| Unknown dipertahankan | PASS |
| Missing tidak bertambah | PASS |
| Data retention 100% | PASS |
| Idempotence lulus | PASS |
| Workbook/DataFrame tidak berubah | PASS |

## 14. Known Limitations

- Tidak ada mapping wilayah resmi yang disetujui.
- Location reference hanya diverifikasi jika tersedia dan tidak melakukan replacement.
- Mapping imunisasi tetap pending.
- Target encoding belum dilakukan.

## 15. Scope Confirmation

Phase 3.6 selesai untuk review. Tidak ada Outlier Handling, Transformation, Validation, Export, pipeline, API, dashboard, warehouse, atau commit/push.
