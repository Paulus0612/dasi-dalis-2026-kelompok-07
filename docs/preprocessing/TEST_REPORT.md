# Test Report — Data Preprocessing

**Penanggung jawab:** Paulus

**Update:** 10 Desember 2026

## Phase 2 — Environment/Reference Verification

| Pemeriksaan | Hasil |
|---|---|
| Repository Structure | Ditemukan |
| Repository Audit | Ditemukan |
| Panduan metodologi PDF | Ditemukan dan dibaca |
| Path dengan akhiran `(2)` | Tidak ditemukan |
| Workbook aktual `data/raw/dataset_diare_balita_FINAL_ID_ANK.xlsx` | Ditemukan |
| Python `.venv` | 3.12.6 |
| pandas / NumPy / openpyxl / PyYAML | 2.3.3 / 2.5.5 / 3.1.5 / 6.0.3; import tersedia |

## Phase 3.1 — Unit Tests

**Command yang dijalankan dari root repository di PowerShell:**

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s app\preprocessing\tests -p "test_*.py" -v
```

**Hasil setelah koreksi minor:** 29 tests, 29 PASS, 0 FAIL. Delapan test tambahan mencakup formula/error pada sel, formula ID, literal `#N/A`, header tidak berurutan/non-text, ID kosong, dan `SourceChangedDuringLoadError`.

Test juga mencakup valid XLSX, file hilang, path directory, ekstensi salah, workbook rusak, sheet hilang/ekstra, required column hilang, extra column, dataset kosong, ID string/leading zero, numeric ID ambigu, blank/missing, literal `"nan"`, whitespace-only, placeholder TD, jumlah baris non-baseline, dan checksum sumber tidak berubah.

## Phase 3.1 — Regression Test Workbook Resmi

Regression dijalankan read-only dengan `.venv` terhadap workbook resmi. Tidak ada DataFrame, ID, atau nilai individual yang dicetak.

| Pemeriksaan metadata | Hasil aktual |
|---|---|
| SHA-256 sama dengan referensi | PASS |
| Hash file sebelum/sesudah load sama | PASS |
| SHA-256 return loader sama dengan hash sesudah load | PASS |
| Sheet `Data Gabungan` | PASS |
| Jumlah sheet = 1 | PASS |
| Jumlah observasi = 1.030 | PASS |
| Jumlah atribut = 21 | PASS |
| Header sama dengan schema | PASS |
| Missing sesuai baseline = 644 | PASS |
| Semua nilai ID non-missing bertipe string | PASS |
| Status load `success` | PASS |

**Jumlah pemeriksaan regression:** 11 PASS, 0 FAIL.

SHA-256 aktual:

```text
e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9
```

Loader menghitung hash sebelum dan sesudah baca. Regression mengonfirmasi file sumber tidak berubah. Metadata missing normalization: 644 blank cells menjadi missing, 0 whitespace-only strings, total 644. Titik pada TD tidak diubah oleh loader.

## Acceptance Criteria Phase 3.1

| Kriteria | Status |
|---|---|
| Loader membaca workbook resmi | PASS |
| Validasi schema sebelum Pandas | PASS |
| Input invalid menghasilkan exception spesifik | PASS |
| Semua unit tests berhasil | PASS |
| Regression baseline sesuai | PASS |
| Missing tidak menjadi `"nan"`/`"None"` | PASS |
| Jumlah baris tidak di-hardcode | PASS |
| Dataset asli tidak berubah | PASS |
| Protected source/folder lain tidak dimodifikasi | PASS |

## Batas Pengujian

- Test menggunakan workbook sintetis pada `tempfile`; fixture tidak berisi data pasien.
- Regression hanya memverifikasi loader dan metadata struktur, bukan kualitas klinis.
- Phase 3.1 regression hanya menguji loader dan metadata; hasil Data Understanding dilaporkan terpisah di bawah ini.
- Tidak ada dependency yang diinstal.

## Phase 3.2 — Data Understanding

Perintah yang dijalankan dari root repository:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s app\preprocessing\tests -p "test_*.py" -v
```

**Hasil aktual:** 49 tests, 49 PASS, 0 FAIL (29 loader + 20 Data Understanding).
Pylance diagnostics untuk loader, understanding, dan kedua file test: 0 diagnostic.

Regression workbook resmi dijalankan read-only dengan **14 PASS, 0 FAIL**:

| Pemeriksaan | Hasil |
|---|---|
| Loader status `success` | PASS |
| Observasi = 1.030 | PASS |
| Atribut sumber = 21 | PASS |
| Missing = 644 | PASS |
| ID non-missing bertipe string | PASS |
| Seluruh definisi schema terklasifikasi | PASS |
| Mapping original-to-canonical = 21 entri unik | PASS |
| Canonical name unik | PASS |
| Jumlah kelompok sesuai kontrak | PASS |
| Persentase kelompok berjumlah 100% | PASS |
| DataFrame tidak berubah oleh classification | PASS |
| SHA-256 sesuai referensi | PASS |
| SHA-256 sumber tidak berubah selama proses | PASS |
| Schema version loader sesuai konfigurasi | PASS |

Tidak ada DataFrame, ID, atau nilai individual yang dicetak.

## Phase 3.2 — Minor Correction

Versi schema diperbarui menjadi `1.2.0` dan dictionary kategori menjadi `1.1.0`. Penambahan validasi mencakup:

- schema/dictionary version;
- daftar dtype tujuan yang didukung;
- aturan conditional dtype RR tanpa pembulatan;
- kelima reserved derived columns;
- uniqueness original/canonical mapping;
- konsistensi allowed values dengan observed categories;
- approved mapping menuju kategori canonical yang sah;
- pemisahan target mapping Status Diare untuk Step 08;
- description pada schema report.

**Hasil minor correction:** unit test Phase 3.1 dan 3.2 digabungkan dengan 59 test (29 loader + 30 understanding), seluruhnya PASS.

## Phase 3.3 — Data Profiling

Perintah aktual:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s app\preprocessing\tests -p "test_*.py" -v
```

**Hasil aktual:** 86 tests, 86 PASS, 0 FAIL (29 loader + 30 understanding + 27 profiling).

Regression official workbook menggunakan alur `load_workbook -> classify_columns -> profile_dataset` menghasilkan **62 pemeriksaan PASS, 0 FAIL**.

| Kelompok regression | Hasil ringkas |
|---|---|
| Struktur dataset | 1030 row, 21 column, 21630 cell |
| Missing/complete | 644 missing, 20986 filled, 97.0226537217% complete, 762 complete rows |
| Duplicates/IDs | 0 duplicate rows, 0 duplicate IDs, 1030 unique IDs, 0 missing IDs |
| Missing distribution | 26 Kabupaten; 13 Kecamatan; 121 pada Tgl Diagnosa/TD/RR/Suhu/SpO2 |

## Correction Phase 3.4

Jumlah test aktual dihitung dari repository:

| Modul | Jumlah test |
|---|---:|
| Loader | 29 |
| Data Understanding | 30 |
| Data Profiling | 31 |
| Data Integration Verification | 29 |
| **Total** | **119** |

Correction mencakup metadata loader schema `1.2.0`, presisi numerik machine-readable, pemisahan actual category/unlisted bucket, target mapping strict, dan data integrity.

**Hasil aktual:** 119 tests, 119 PASS, 0 FAIL.

## Phase 3.4 — Data Integration Verification

Regression resmi memakai:

```text
load_workbook -> classify_columns -> profile_dataset -> verify_integrity
```

**Hasil:** 24 pemeriksaan PASS, 0 FAIL:

| Pemeriksaan | Hasil |
|---|---|
| Observations/columns | 1030 / 21 |
| Missing cells | 644 |
| Duplicate rows/IDs/conflicts | 0 / 0 / 0 |
| Non-missing/unique/missing IDs | 1030 / 1030 / 0 |
| ID completeness/uniqueness | 100% / 100% |
| Location conditions | 1004 / 13 / 0 / 13 |
| Distinct complete location pairs | 25 |
| Geographic status | not verified tanpa referensi resmi |
| DataFrame and SHA-256 | unchanged |
| Statistik numerik | Semua delapan kolom numerik memiliki profil; delapan Q1/Q3 baseline cocok |
| Understanding | 21 atribut terklasifikasi; 21 mapping unik |
| Immutability/checksum | DataFrame identik; SHA-256 sesuai referensi dan tidak berubah |

Nilai baseline adalah regression reference dan tidak digunakan sebagai hardcoded limit runtime.

## Correction dan Phase 3.6

Jumlah test aktual:

| Modul | Jumlah test |
|---|---:|
| Loader | 29 |
| Understanding | 35 |
| Profiling | 33 |
| Integrity | 36 |
| Cleaning | 33 |
| Standardization | 32 |
| **Total** | **198** |

Correction mencakup cleaning whitespace/empty independent, unresolved required missing, dictionary coverage status, dan strict target mapping integer.

**Hasil aktual:** 198 test PASS, 0 FAIL.

## Phase 3.6 — Data Standardization

Regression resmi:

```text
load_workbook -> classify_columns -> profile_dataset
-> verify_integrity -> clean_representations
-> standardize_categories
```

**Hasil:** 31 pemeriksaan PASS, 0 FAIL.

| Metrik | Sebelum standardisasi | Sesudah |
|---|---:|---:|
| Rows | 1030 | 1030 |
| Columns | 21 | 21 |
| Missing | 645 | 645 |
| Complete rows | 761 | 761 |
| Incomplete rows | 269 | 269 |
| Sumber Air unique | 7 | 5 |
| Actual changed cells | - | 73 |
| Sumur -> Air sumur | - | 52 |
| PDAM -> Air PDAM | - | 21 |
| Pending immunization observations | - | 121 |
| Data retention | - | 100% |

Distribusi Sumber Air sesudah standardisasi:

- Air sumur: 290
- Air kemasan: 262
- Air PDAM: 239
- Air sumur terlindungi: 219
- Sumber air lainnya: 20

Imunisasi, lokasi, ID, dan target tetap tidak berubah. Standardization kedua kali tidak menghasilkan perubahan baru. SHA-256 workbook tetap sama.

## Minor Corrections Before Phase 3.5

Jumlah test aktual setelah correction:

| Modul | Jumlah test |
|---|---:|
| Loader | 29 |
| Understanding | 32 |
| Profiling | 33 |
| Integrity | 36 |
| Cleaning | 30 |
| **Total** | **160** |

Correction mencakup geographic row/pair reconciliation, referensi lokasi teks valid, duplicate conflict numeric/string/missing, trim collision, category dictionary status, dan strict validation RR.

**Hasil aktual:** 160 tests, 160 PASS, 0 FAIL.

## Phase 3.5 — Rule-Based Data Cleaning

Regression resmi memakai:

```text
load_workbook -> classify_columns -> profile_dataset -> verify_integrity -> clean_representations
```

**Hasil:** 30 pemeriksaan PASS, 0 FAIL:

| Metrik | Sebelum | Sesudah |
|---|---:|---:|
| Rows | 1030 | 1030 |
| Columns | 21 | 21 |
| Missing | 644 | 645 |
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

Cleaning kedua kali menghasilkan DataFrame identik. Workbook sumber dan SHA-256 tidak berubah.

## Minor Corrections and Phase 3.7 — Outlier & Invalid Value Handling

### Corrections before Phase 3.7

- Standardization now counts actual distinct non-missing values separately from report buckets. Unknown values stay private in aggregates; multiple unknown values are not collapsed for the distinct count.
- Uncatalogued Kecamatan rows are distinguished from unknown values in a catalogued field and from missing rows. Official baseline: 1,017 non-missing, 13 missing, 37 actual distinct, `not_catalogued`, and zero unknown-category rows.
- Dictionary validation requires all categorical/target configurations from the schema (including Sumber Air, Imunisasi Rotavirus, and Status Diare) and rejects extra columns. Approved Sumber Air mappings and pending immunization mapping remain constrained; Step 08 target mapping stays separate.
- Mapping rate is reported per mapped column using the pre-standardization non-missing denominator. Sumber Air: 73/1,030 = 7.087378640777%.
- Standardization with a supplied location reference reports `reference_available_not_verified`; it does not claim geographic membership checking.
- Target unchanged status uses value comparison for non-string values as well as strings.
- Cleaning validates schema metadata before processing. The official regression calls `classify_columns` first and passes the validated schema into `clean_representations`. Missing ID/target values and an absent target column are reported even when no schema argument is supplied.

Correction regression Phase 3.1–3.6 passed:

| Check | Actual result |
|---|---|
| Official workbook shape and initial missing | 1,030 × 21; 644 |
| ID completeness and uniqueness | 1,030 unique; 0 duplicate IDs |
| Cleaning | 1 approved placeholder change; missing 644 → 645; no row/column loss |
| Standardization | 73 cells changed; source-water categories 7 → 5 |
| Sumber Air mapping rate | 73 / 1,030 = 7.087378640777% |
| Kecamatan | 1,017 non-missing; 13 missing; 37 distinct; not catalogued; 0 unknown |
| Source checksum | Expected hash matched and unchanged |

### Phase 3.7 implementation and algorithm

Function:

```python
flag_outliers_and_invalid_values(
    dataframe,
    domain_rules,
    iqr_multiplier=1.5,
    quartile_interpolation="linear",
)
```

Returns an internal issue `DataFrame` and a JSON-serializable aggregate report. The issue table contains row position, column, rule identifier, issue type, severity, and review status; it contains no row values or IDs. The source DataFrame is read-only and the issue table is not appended to it.

IQR flags use finite numeric values only and linear Q1/Q3:

```text
IQR = Q3 - Q1
lower = Q1 - 1.5 × IQR
upper = Q3 + 1.5 × IQR
```

Values strictly outside the fences are statistical warnings. Missing values and conversion errors are excluded from IQR. Floating-point tolerance is `1e-12 × max(|value|, |bound|) + 4 × max(ulp(value), ulp(bound))`, without a unit-scale floor. Finite-input overflow during IQR/fence computation yields null statistics/counts and an explicit blocking issue. No-data columns are `not computable`; one-value columns are `insufficient sample`; constant zero-IQR distributions produce no outliers; varied zero-IQR distributions receive a warning without automatic flags.

Domain validation is separate: age/frequencies are integer and nonnegative; age 60 is warning-only; BB/TB/RR must be positive; fractional RR is pending dtype review; temperature must be finite but has no invented clinical limits; SpO2 is 0–100 inclusive; TD must contain two finite numeric components separated by `/`. Missing nullable values are preserved. Missing required ID/target/other required schema values, numeric conversion errors, domain violations, and invalid TD format are blocking until reviewed. Statistical outliers are not automatically domain violations.

### Unit test results

Command run from repository root:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s app\preprocessing\tests -p "test_*.py" -v
```

Actual result: **255 tests, 255 PASS, 0 FAIL**.

| Module | Tests | Result |
|---|---:|---|
| `test_loader.py` | 29 | PASS |
| `test_understanding.py` | 35 | PASS |
| `test_profiling.py` | 33 | PASS |
| `test_integrity.py` | 36 | PASS |
| `test_cleaning.py` | 37 | PASS |
| `test_standardization.py` | 39 | PASS |
| `test_outlier_handling.py` | 46 | PASS |
| **Total** | **255** | **PASS** |

New tests cover validation, numeric conversion, missing-vs-conversion errors, finite-value handling, quartile/fence calculations, floating-point boundaries, IQR special cases, technical domain rules, TD format, multi-issue reconciliation, stable row positions, JSON safety, no patient values in the report, and DataFrame immutability.

### Official workbook regression

The read-only execution sequence was:

```text
load_workbook
-> classify_columns
-> profile_dataset
-> verify_integrity
-> clean_representations (validated schema passed)
-> standardize_categories
-> flag_outliers_and_invalid_values
```

The final enumerated official regression ran **28 assertions: 28 PASS, 0 FAIL**.

| Regression item | Actual result |
|---|---|
| Source SHA-256 before/after | `e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9`; unchanged |
| Source shape | 1,030 × 21 |
| Missing count before cleaning | 644 |
| Missing count after cleaning | 645; one `TD="."` placeholder normalized |
| Complete/incomplete rows after cleaning | 761 / 269 |
| Unique IDs / duplicate IDs | 1,030 / 0 |
| Standardization changes | 73 cells; all approved water mappings |
| Outlier handling shape/missing | 1,030 × 21 / 645 |
| Eight numeric valid counts | 1,030 for age, BB, TB, meal frequency, and stool frequency; 909 for RR, temperature, and SpO2 |
| Statistical outlier cells | 252 |
| Age 60 boundary warnings | 3 |
| Conversion errors / technical domain violations | 0 / 0 |
| TD format / missing | 908 valid non-missing / 122 missing |
| Unique affected issue cells | 255 |
| Observations with statistical outliers / any row-level issues | 235 / 237 |
| Rows removed / values changed by Phase 3.7 | 0 / 0 |
| DataFrame input identity | Unchanged |
| Execution status / quality status | `success` / `WARNING` |

Per-attribute IQR regression:

| Attribute | Valid n | Q1 | Q3 | Lower | Upper | Lower flags | Upper flags | Total flags |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Umur (bulan) | 1,030 | 9 | 30 | -22.5 | 61.5 | 0 | 0 | 0 |
| BB (kg) | 1,030 | 7.2 | 11.9 | 0.15 | 18.95 | 0 | 4 | 4 |
| TB (cm) | 1,030 | 68 | 85 | 42.5 | 110.5 | 1 | 5 | 6 |
| Frekuensi makan dalam 24 jam terakhir | 1,030 | 3 | 5 | 0 | 8 | 0 | 0 | 0 |
| Frekuensi BAB 24 jam | 1,030 | 4 | 9 | -3.5 | 16.5 | 0 | 0 | 0 |
| RR | 909 | 22 | 30 | 10 | 42 | 0 | 38 | 38 |
| Suhu | 909 | 36.8 | 37.2 | 36.2 | 37.8 | 35 | 132 | 167 |
| SpO2 | 909 | 98 | 99 | 96.5 | 100.5 | 37 | 0 | 37 |
| **Total** |  |  |  |  |  | **73** | **179** | **252** |

The 255 unique affected cells include 252 statistical outlier cells plus 3 age-boundary warning cells. There are 235 distinct observations with statistical outliers and 237 observations with the combined row-level issues; both were counted directly, not inferred by summing per-column counts. The quality status is `WARNING`, not `PASS`, because statistical outliers and clinical decisions remain for review even though execution succeeded and no blocking technical issue was found.

### Acceptance and limitations

| Criterion | Status |
|---|---|
| Corrections before Phase 3.7 | PASS |
| Complete approved domain rules and strict IQR V1 config | PASS |
| All Phase 3.1–3.7 tests | PASS — 255/255 |
| Official IQR baseline | PASS — 252 flags |
| IQR and domain validation separated | PASS |
| Missing and conversion errors distinguished | PASS |
| Issue table separate from source data | PASS |
| No deletion, imputation, clipping, winsorization, rounding, or value mutation | PASS |
| Pending clinical/dtype decisions retained | PASS |
| 100% data retention and unchanged source checksum | PASS |
| Protected project areas unchanged | PASS |

Known limitations: no clinical thresholds were introduced for weight, height, temperature, respiratory rate, or blood pressure; no conclusions are drawn about clinical validity. Upstream integrity still reports geographic membership as not verified without an approved official reference, and standardization retains 121 pending immunization observations. The outlier function reports its own quality status and does not erase or override those upstream reports.

## Scope — Phase 3.7

Only preprocessing modules/tests and `docs/preprocessing/` documentation were changed for Phase 3.7. At that stage, no Phase 3.8 transformation had started. No files in ETL, warehouse, models, model service, paper, frontend, backend, or the official workbook were modified. No Phase 3.9 validation/export, pipeline, API, dashboard, or database work was started. No dependencies were installed; no commit/push was made.

## Phase 3.8 — Data Transformation

### Pre-Phase 3.8 corrections

- IQR overflow now produces null statistics/counts and an explicit blocking issue; tolerance scales to the compared magnitudes and ULPs.
- Category configuration rejects blank/whitespace catalog values and pending mappings for `Status Diare`.
- Regression passed the schema validated by `classify_columns` to cleaning.
- Canonical names remain unchanged because the current schema and Data Dictionary use matching names; no new rename approval was found.
- Corrected Phase 3.1–3.7 tests: **264 PASS, 0 FAIL**. Official preflight regression: **28/28 PASS**.
- Statistical outlier rows and all issue rows are reported separately: **235** and **237**, respectively.

### Unit tests

Command run from the repository root:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s app\preprocessing\tests -p "test_*.py" -v
```

Final result: **287 tests, 287 PASS, 0 FAIL**.

| Test module | Tests | Result |
|---|---:|---|
| `test_loader.py` | 29 | PASS |
| `test_understanding.py` | 37 | PASS |
| `test_profiling.py` | 33 | PASS |
| `test_integrity.py` | 36 | PASS |
| `test_cleaning.py` | 37 | PASS |
| `test_standardization.py` | 42 | PASS |
| `test_outlier_handling.py` | 50 | PASS |
| `test_transformation.py` | 23 | PASS |
| **Total** | **287** | **PASS** |

### Official workbook regression

Read-only sequence: loader → understanding → profiling → integrity → cleaning → standardization → outlier handling → transformation.

Final regression: **19 assertions, 19 PASS, 0 FAIL**.

| Check | Result |
|---|---|
| Official source shape / initial missing | 1,030 × 21 / 644 |
| SHA-256 before and after | Reference hash matched; unchanged |
| Missing after cleaning | 645 |
| Outlier baseline | 252 flags; quality status `WARNING` |
| Transformed shape | 1,030 × 26 |
| Output columns and nullable dtypes | Exact canonical mapping; conditional RR `Int64` |
| Date precision | 788 complete, 121 month-only, 121 unknown/missing |
| Target labels | 873 `Diare`, 157 `Tidak Diare`; derived mapping exact |
| Conversion/pending-dtype issues | 0 / 0 |
| Source DataFrame immutability | Unchanged |

The public transformation report contains aggregate issue counts only. Optional row-level issue records are returned separately through the internal `internal_issues` sink and are not embedded in the public report; neither output includes source values or IDs.

## Phase 3.9 — Data Validation & Quality Gate

### Phase 3.8 corrections

- Exact month dictionary; no arbitrary or swapped month mapping.
- `pd.NaT` missing handling and robust native/text datetime handling.
- Leap-year validation and calendar-date checks against the actual `datetime64[ns]` limits; `OutOfBoundsDatetime` is captured as a conversion issue.
- RR exact integer conversion, Int64 overflow protection, and fractional float precision-loss protection.
- Semantic/destination dtype compatibility and 21 primary/five derived contract validation.
- Unknown target labels are reported in an aggregate bucket, without exposing their raw text.
- Public transformation reports are aggregate-only; optional row-level issues are kept in a separate internal sink.
- All-missing RR is reported as an `Int64` nullable candidate, consistent with the produced dtype.
- Validator blocks missing targets, blank identifiers, and unresolved upstream `FAIL` issues. Aggregate upstream reports are accepted; resolved upstream failures do not block.
- Validator baseline compatibility now accepts the profile module's `filled_cells` output.

### Unit test results

Command:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s app\preprocessing\tests -p "test_*.py" -v
```

Final result: **342 tests, 342 PASS, 0 FAIL**.

| Module | Tests | Result |
|---|---:|---|
| Loader | 29 | PASS |
| Understanding | 37 | PASS |
| Profiling | 33 | PASS |
| Integrity | 36 | PASS |
| Cleaning | 37 | PASS |
| Standardization | 42 | PASS |
| Outlier handling | 50 | PASS |
| Transformation | 38 | PASS |
| Validation | 39 | PASS |
| **Total** | **342** | **PASS** |

### Official workbook regression

Read-only pipeline:

```text
load_workbook
-> classify_columns
-> profile_dataset
-> verify_integrity
-> clean_representations
-> standardize_categories
-> flag_outliers_and_invalid_values
-> transform_to_canonical_schema
-> validate_output
```

Final regression: **22 assertions, 22 PASS, 0 FAIL**.

| Check | Result |
|---|---|
| Source shape / missing | 1,030 x 21 / 644 |
| SHA-256 | Reference hash matched and unchanged |
| Cleaning missing | 645 |
| Canonical shape | 1,030 x 26 |
| Primary missing before/after | 644 / 645 |
| Derived missing | 605 total |
| Overall missing | 1,250 |
| Retention | 100% |
| Unique/duplicate IDs | 1,030 / 0 |
| Target counts | 873 / 157 |
| Statistical outliers | 252 |
| Quality gate | WARNING |
| Candidate/final export eligibility | true / false |

The final regression also confirms the source SHA-256 remained `e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9`. No export artifact was written.

## Phase 3.10 — Data Export & Round-Trip Verification

The handover and implementation preflight each passed the 346-test recovery suite. The Phase 3.9 totals above are historical. The current Phase 3.1–3.10 suite ran from the repository root.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s app\preprocessing\tests -p "test_*.py" -v
```

| Module | Tests | Pass |
|---|---:|---:|
| Loader | 29 | 29 |
| Understanding | 37 | 37 |
| Profiling | 33 | 33 |
| Integrity | 36 | 36 |
| Cleaning | 37 | 37 |
| Standardization | 42 | 42 |
| Outlier handling | 50 | 50 |
| Transformation | 38 | 38 |
| Validation | 50 | 50 |
| Exporter | 25 | 25 |
| **Total** | **377** | **377** |

**0 failures, 0 errors, 0 skipped.** Duration 29.321 seconds. Windows, Python 3.12.6, pandas 2.3.3, NumPy 2.5.5, openpyxl 3.1.5, and PyYAML 6.0.3.

Synthetic coverage includes schema and baseline errors, source and report provenance, altered aggregate metrics, changed row order, all gate outcomes, CSV and XLSX dtype reconstruction, text and missing values, exact precision, date modes, injected round-trip mismatches, Windows junction or symlink escape, concurrent version conflicts, staging failures, rollback, completion order, checksums, and input immutability.

Local official workbook regression passed **27/27 baseline checks**. The gate was WARNING, with candidate eligible true and final eligible false. Both round-trips passed. The five candidate artifacts, manifest, and four hashes were verified. Staging, reservation, and temporary artifacts were removed. Source checksum, canonical frame, and validation report each matched their pre-export state. [Full baseline and acceptance results](PHASE_3_10_DATA_EXPORT_REPORT.md#23-official-workbook-regression)
