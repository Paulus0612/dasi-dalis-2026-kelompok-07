# Preprocessing Changelog

Catatan hanya berisi perubahan dan verifikasi yang benar-benar dilakukan.

## 10 Desember 2026 — Phase 2 Technical Specification

### Dokumen diperbarui

- `docs/preprocessing/PREPROCESSING_SPEC.md`
- `docs/preprocessing/IMPLEMENTATION_PLAN.md`
- `docs/preprocessing/TEST_REPORT.md`
- `docs/preprocessing/PROGRESS.md`
- `docs/preprocessing/CHANGELOG.md`
- `docs/data-dictionary/PREPROCESSING_DATA_DICTIONARY.md`

### Keputusan didokumentasikan

- Workbook resmi menggunakan path aktual `data/raw/dataset_diare_balita_FINAL_ID_ANK.xlsx`.
- Modul preprocessing diusulkan independen pada `app/preprocessing/`.
- Unit testing awal menggunakan `unittest` bawaan Python.
- Output schema 26 kolom, dengan target label `status_diare_label` dan numeric `status_diare`.
- Severity PASS/WARNING/FAIL, IQR=0, kebijakan missing, dan round-trip gates diselaraskan.

## 10 Desember 2026 — Phase 3.1 Data Loading

### File source/config/test ditambahkan

- `app/preprocessing/__init__.py`
- `app/preprocessing/loader.py`
- `app/preprocessing/schema.yaml`
- `app/preprocessing/tests/__init__.py`
- `app/preprocessing/tests/test_loader.py`

### Dokumentasi diperbarui/dibuat

- `docs/preprocessing/PROGRESS.md`
- `docs/preprocessing/CHANGELOG.md`
- `docs/preprocessing/TEST_REPORT.md`
- `docs/preprocessing/PHASE_3_1_DATA_LOADING_REPORT.md`

### Perilaku loader

- Mendukung `.xlsx` saja dan memeriksa workbook/sheet/header menggunakan OpenPyXL sebelum Pandas.
- Menegakkan satu sheet `Data Gabungan` dan 21 header asli dalam urutan schema.
- Mewajibkan ID tersimpan sebagai teks; mencegah inferensi format numeric.
- Menormalisasi blank dan whitespace-only menjadi missing, sambil mempertahankan literal `"nan"` dan placeholder TD `"."`.
- Merekam metadata agregat serta SHA-256 sebelum/sesudah read; tidak mengubah workbook sumber.

### Verifikasi awal sebelum koreksi minor

- Unit tests: 21 PASS, 0 FAIL.
- Regression workbook resmi: 11/11 pemeriksaan PASS.
- SHA-256 aktual dan referensi cocok: `e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9`.

### Tidak diubah

- Tidak ada file dalam `etl/`, `warehouse/`, `models/`, `app/model/`, `paper/`, `frontend/`, atau `backend/`.
- Tidak ada workbook/dataset mentah atau hasil preprocessing.
- Tidak ada dependency yang diinstal.
- Tidak ada EDA, cleaning, modeling, API, atau pipeline lengkap.
- Tidak ada commit atau push.

## Phase 3.1 Correction and Phase 3.2 Data Understanding

### Koreksi Data Loading

- Loader memeriksa `cell.data_type` dengan OpenPyXL `data_only=False` sebelum Pandas membaca data.
- Formula dan Excel error ditolak; formula/error pada ID menggunakan `IdentifierRepresentationError`, sedangkan kolom non-ID menggunakan exception spesifik.
- Pesan error dibatasi pada kategori, kolom, dan jumlah; formula mentah dan nilai sel tidak dicetak atau dieksekusi.
- Ditambahkan delapan test koreksi. Total unit test loader menjadi 29 PASS, 0 FAIL.
- Regression resmi diperbarui menjadi 11 pemeriksaan eksplisit; seluruhnya PASS.

### Data Understanding

- `schema.yaml` diperluas menjadi versi `1.1.0` tanpa mengubah kontrak field loading Phase 3.1.
- Dibuat definisi metadata untuk semua 21 atribut, tipe semantik, dtype tujuan, nullable, satuan, domain, allowed values, verification status, dan keputusan pending.
- Ditambahkan lima nama derived yang dicadangkan untuk mencegah canonical name collision.
- Dibuat `category_dictionary.yaml` untuk observed/approved categories, approved mappings, dan pending mappings.
- Dibuat `classify_columns` sebagai fungsi read-only; tidak melakukan rename, cast, cleaning, mapping, parsing, atau akses nilai individual.
- Mapping sumber air yang disetujui dicatat; air sumur terlindungi tetap berbeda. Mapping imunisasi tetap pending.

### Verifikasi aktual

- Seluruh unit test Phase 3.1 dan 3.2: 49 PASS, 0 FAIL.
- Regression workbook resmi Phase 3.2: 14 PASS, 0 FAIL.
- DataFrame identik sebelum dan sesudah classification.
- SHA-256 sumber sama dengan referensi dan tidak berubah selama regresi.
- Pylance diagnostics untuk loader, understanding, dan test files: 0 diagnostic.

### Scope

- Tidak ada perubahan pada `etl/`, `warehouse/`, `models/`, `app/model/`, `paper/`, `frontend/`, atau `backend/`.
- Dataset resmi hanya dibaca; tidak ada dependency yang diinstal.
- Tidak ada implementasi Phase 3.3, EDA, API, database, warehouse, modeling, atau commit/push.

## Phase 3.2 Minor Correction and Phase 3.3 Data Profiling

### Minor correction Phase 3.2

- `schema.yaml` menjadi versi `1.2.0`.
- `category_dictionary.yaml` menjadi versi `1.1.0`.
- Ditambahkan validation schema/dictionary version.
- Ditambahkan daftar destination dtype yang didukung.
- RR menggunakan aturan conditional machine-readable dan tidak membulatkan nilai.
- Reserved derived columns divalidasi sebagai kelima nama yang tepat.
- Allowed values kategori divalidasi terhadap observed categories.
- Approved mapping divalidasi menuju kategori canonical yang sah.
- Target Status Diare dipindahkan ke `step08_target_mapping` dan tidak diperlakukan sebagai replacement pada Step 06.
- Schema report menyertakan description atribut.

### Phase 3.3

- Ditambahkan `app/preprocessing/profiling.py`.
- Ditambahkan `app/preprocessing/tests/test_profiling.py`.
- `profile_dataset` mengembalikan overview, missing summary, per-column profile, duplicate/ID summary, numeric statistics, category frequencies, conversion issues, dan quality metrics.
- Implementasi read-only; tidak ada cleaning, imputasi, outlier, cross-tab, correlation, atau rename.
- Boolean, infinity, dan tipe tanggal tidak diterima sebagai numeric valid.
- Nilai unknown category diringkas sebagai `__UNLISTED_CATEGORY__` tanpa menampilkan nilai individu.

### Verifikasi aktual

- Unit test gabungan: 86 PASS, 0 FAIL.
- Pencatatan test Phase 3.3 saat itu: 29 loader + 30 understanding + 31 profiling.
- Regression official: 62/62 pemeriksaan PASS.
- Missing 644; completeness 97.0226537217%; complete rows 762.
- 1030 unique non-missing IDs; duplicate rows/IDs 0.
- Delapan Q1/Q3 baseline lulus.
- SHA-256 workbook resmi sesuai referensi dan tidak berubah.
- DataFrame identik sebelum dan sesudah loader, understanding, dan profiling.
- SHA-256 workbook resmi sesuai referensi dan tidak berubah.
- Pylance diagnostics untuk loader, understanding, dan test files: 0 diagnostic.

## Phase 3.4 — Minor Correction and Data Integration Verification

### Correction

- Loader metadata schema synchronization menjadi `1.2.0`.
- Statistik profiling mempertahankan presisi numerik machine-readable tanpa pembulatan desimal tetap.
- Category profiling membedakan actual distinct, reported bucket, unlisted row count, unlisted distinct count, dan dictionary coverage.
- Understanding divalidasi untuk target mapping exact integer, approved mapping string canonical, dan penolakan target mapping pada atribut non-target.
- Kecamatan resmi dilaporkan sebagai 37 actual distinct, satu unlisted bucket, 1017 rows, dan coverage `not_catalogued`.

### Data Integration

- Ditambahkan `app/preprocessing/integrity.py`.
- Ditambahkan 29 unit test sintetik untuk integrity.
- Regression resmi empat tahap menghasilkan 24 pemeriksaan PASS.

### Jumlah test aktual

- Loader: 29.
- Understanding: 30.
- Profiling: 31.
- Integrity: 29.
- Total: 119.

## Phase 3.5 — Minor Correction and Rule-Based Data Cleaning

### Minor correction

- Integrity geographic output membedakan matched/unmatched/missing rows dan distinct pairs.
- Referensi lokasi kini menolak angka, missing, dan whitespace-only.
- Duplicate ID conflict memakai nilai numerik/string/missing yang konsisten.
- 8 dan 8.0 dianggap numerik setara; string "8" tetap berbeda.
- Trim collision membedakan duplicate ID asli dan collision tambahan.
- Understanding RR memvalidasi conditional dtype secara eksplisit.
- Profiling category dictionary mendukung status `dictionary_unavailable`, `catalogued`, dan `not_catalogued`.

### Data cleaning

- Ditambahkan `app/preprocessing/cleaning.py`.
- Ditambahkan 30 unit test cleaning.
- Trimming hanya string non-ID.
- `""`/whitespace non-ID menjadi missing.
- Hanya TD `"."` menjadi missing.
- Identifier, nomor observasi, kolom, duplicate, dan conflict dipertahankan.
- Audit membedakan rule count dan actual changed cell count.

### Verifikasi

- Total unit test aktual: 160 PASS, 0 FAIL.
- Regression lima tahap: 30 PASS, 0 FAIL.
- Before: 1030 rows, 644 missing, 762 complete.
- After: 1030 rows, 645 missing, 761 complete.
- TD: 121 missing menjadi 122; satu `"."` berubah menjadi NULL.
- Data retention 100%; completeness 97.01803051317614%.

## Phase 3.6 — Minor Correction and Data Standardization

### Minor correction

- Empty/whitespace-only strings menjadi missing meskipun trimming dinonaktifkan.
- Trimming dihitung hanya bila trimming benar-benar dijalankan.
- Cleaning dengan schema melaporkan missing pada ID/target/required; missing nullable tetap dipertahankan.
- Dictionary coverage membedakan dictionary unavailable, catalogued, dan not_catalogued.
- Kecamatan tetap not_catalogued meski entri tersedia tanpa kategori.
- Target mapping menolak float, boolean, mapping terbalik, dan mapping tidak lengkap.

### Standardization

- Ditambahkan `app/preprocessing/standardization.py`.
- Ditambahkan 32 unit test standardization.
- Hanya exact mapping approved Sumber Air diterapkan:
  - Sumur -> Air sumur: 52
  - PDAM -> Air PDAM: 21
- Imunisasi pending tidak diterapkan; 121 observasi dicatat.
- Location mapping tidak diaktifkan; location reference hanya memverifikasi struktur.
- Target Diare/Tidak Diare tetap label asli.

### Verifikasi

- Total unit test: 198 PASS, 0 FAIL.
- Regression enam tahap: 31 PASS, 0 FAIL.
- Sumber Air unique categories: 7 -> 5.
- Missing tetap 645.
- Data retention 100%; 73 sel aktual berubah.
- DataFrame kedua kali standar tidak berubah.
- SHA-256 workbook tetap sama.

## Phase 3.7 — Minor Corrections and Outlier & Invalid Value Handling

### Minor corrections

- Standardization now reports actual distinct non-missing categories separately from aggregate reporting buckets; each unknown source category contributes to the actual count.
- Uncatalogued category observations (including Kecamatan) are reported separately from unknown catalogued values and missing observations.
- Category dictionary validation requires every categorical/target schema entry, rejects names outside that schema, and protects the approved water mapping, pending immunization mapping, and Step 08 target mapping.
- Standardization audit reports each mapping rate using the non-missing pre-standardization denominator; the Sumber Air rate is `73 / 1030`.
- A supplied location reference is reported as structurally available but not geographically verified by standardization.
- Target unchanged checks compare actual values consistently, including preserved non-string invalid values.
- Cleaning validates schema metadata before processing and always reports missing ID/target values or absent target column; the official regression passes the schema after `classify_columns` validation.

### Outlier handling

- Added `app/preprocessing/outlier_handling.py` and `app/preprocessing/tests/test_outlier_handling.py`.
- IQR uses linear quartiles and the approved 1.5 multiplier; source missing and conversion errors are excluded from IQR.
- Technical rules cover nonnegative integer age/frequencies, positive BB/TB/RR, finite numeric temperature, SpO2 0–100 inclusive, and two finite numeric TD components.
- Age 60, fractional RR dtype, temperature/TD clinical context, and clinical limits remain warnings/pending decisions. No clinical boundaries were introduced.
- Statistical outlier and domain issues are separate; an internal issue table uses row positions and contains no patient values or IDs.
- The source DataFrame is not mutated and no record, column, or value is altered.

### Verifikasi aktual

- All Phase 3.1–3.7 unit tests: 255 PASS, 0 FAIL.
- Official workbook regression: 252 statistical outlier cells; 235 observations with statistical outliers; 237 observations with all row-level issues combined; 3 age-60 warnings.
- Source SHA-256 matched the expected reference and remained unchanged.
- No dependencies were installed; no commit or push was made.

## Phase 3.8 — Preflight Corrections and Data Transformation

### Corrections before transformation

- IQR calculations now surface finite-input overflow as `computation unavailable`, null bounds/counts, and an explicit blocking issue instead of a false pass or non-JSON numeric values.
- Floating-point tolerance now scales with compared magnitudes and ULPs, so tiny values are not compared against an artificial unit-scale floor.
- Category dictionaries reject empty/whitespace category entries; standardization also rejects pending target mappings.
- Verified cleaning behavior with a validated schema; the official regression uses the schema returned by `classify_columns`.
- Kept the existing long-form canonical names because `schema.yaml` and the approved Data Dictionary agree; no shorter-name approval was found.

### Data Transformation

- Added `app/preprocessing/transformation.py` and `app/preprocessing/tests/test_transformation.py`.
- Added `transform_to_canonical_schema`, which checks exact source/schema order, returns the 21 canonical attributes plus five derived columns, and never mutates its input.
- Nullable integer, float, and string dtypes are used; fractional RR is preserved as `Float64` with a pending-decision warning, while integral RR uses `Int64`.
- Full dates use `%d/%m/%Y`; Indonesian month-only values produce a month without inventing day/year. Missing dates produce null date components and `presisi_waktu="Tidak diketahui"`.
- `status_diare_label` is retained; the approved mapping adds `Diare=1` and `Tidak Diare=0`. Unknown labels and conversion failures are reported without source values or IDs.
- Conversion issue reports contain row positions and aggregate categories only; no patient-level values are included.

### Verification

- Corrected Phase 3.1–3.7 suite: 264 PASS, 0 FAIL; official correction regression: 28/28 PASS.
- Complete Phase 3.1–3.8 suite: 287 PASS, 0 FAIL.
- Final official Phase 3.1–3.8 regression: 19/19 PASS.
- Workbook remains 1,030 × 21 with the reference SHA-256; transformed output is 1,030 × 26.
- Date precision counts: 788 complete dates, 121 month-only values, and 121 unknown/missing values; no official conversion issues.
- No dependencies were installed, protected areas were not changed, and no commit/push was made.

## Phase 3.9 — Data Validation & Quality Gate

### Phase 3.8 corrections completed

- Month dictionaries now require the exact approved 1–12 Indonesian mapping.
- `pd.NaT`, timezone/time components, out-of-bounds dates, leap years, and exact textual date precision are handled with explicit issues.
- RR conversion avoids Float64 integer precision loss and rejects Int64 overflow or representability loss.
- Schema validation now checks semantic type/destination dtype compatibility and the 21/5 canonical contract.
- Transformation audit includes versions, mapping, dtype, missing, derived precision, target counts, retention, and quality status.

### Validation implementation

- Added `app/preprocessing/validation.py` and `app/preprocessing/tests/test_validation.py`.
- Added `validate_output` as a read-only canonical 26-column quality gate.
- Added schema/dtype, ID, required value, technical domain, target, temporal, category, and upstream issue checks.
- Implemented severity precedence as `FAIL > WARNING > PASS`.
- Added candidate/final export eligibility without writing export artifacts.

### Verification

- Complete unit suite: 337 PASS, 0 FAIL.
- Official workbook regression: 22 assertions, 22 PASS, 0 FAIL.
- Official gate: `WARNING`.
- Candidate export eligible: true.
- Final export eligible: false.
- Primary missing: 645; derived missing: 605; overall missing: 1250.
- Source checksum remained unchanged.

### Final review corrections

- Datetime64 bounds use actual dates; out-of-bounds inputs are reported without exposing values.
- Missing targets and blank identifiers remain blocking. Unknown target labels use an aggregate-only count.
- Row-level transformation issues are separated into an optional internal sink; public reports contain aggregate counts only.
- All-missing RR reports an `Int64` nullable candidate; fractional RR precision loss is blocked rather than silently coerced.
- The validator accepts aggregate upstream reports and blocks unresolved upstream FAIL issues.
- Full suite: 342 PASS, 0 FAIL. Official workbook regression: 22/22 PASS; baseline and source checksum unchanged.

## Phase 3.10 — Data Export & Round-Trip Verification

- Published five versioned artifacts after exact schema-directed CSV and XLSX round-trips. Added aggregate audit CSV and a completion manifest with checksums for the other four artifacts.
- Preserved leading-zero IDs, literal missing-like text, nullable dtypes, and date precision. Added safe XLSX text cells, explicit CSV missing encoding, and controlled failures for formula-like CSV text and XLSX precision loss.
- Bound the entire validation report and verified that the profile and upstream reports belong to the data being exported. Legacy aggregate-only baselines remain available for diagnostic validation with export eligibility disabled.
- Restricted output to the approved repository locations. Added exclusive version reservation, no-clobber publication, rollback, and staging cleanup.
- Verified 377/377 unit tests and 27/27 official workbook baseline checks. The official workbook produced a local candidate with both round-trips and checksums verified. Temporary artifacts were removed.
