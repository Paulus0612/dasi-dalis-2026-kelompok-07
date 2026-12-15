# Phase 3.9 — Data Validation & Quality Gate

**Status:** Selesai untuk review  
**Penanggung jawab:** Paulus

## 1. Objective

Membentuk pemeriksaan kualitas read-only pada DataFrame canonical 26 kolom dan menghasilkan quality gate `PASS`, `WARNING`, atau `FAIL` beserta export eligibility. Phase ini tidak mengubah data, tidak mengimputasi, tidak mengekspor, dan tidak memulai warehouse atau integrasi API.

## 2. Files Created or Modified

Created:

- `app/preprocessing/validation.py`
- `app/preprocessing/tests/test_validation.py`
- `docs/preprocessing/PHASE_3_9_DATA_VALIDATION_REPORT.md`

Modified:

- `app/preprocessing/__init__.py`
- `app/preprocessing/transformation.py`
- `app/preprocessing/tests/test_transformation.py`
- `docs/preprocessing/PROGRESS.md`
- `docs/preprocessing/CHANGELOG.md`
- `docs/preprocessing/TEST_REPORT.md`

No files under `etl/`, `warehouse/`, `models/`, `app/model/`, `paper/`, `frontend/`, or `backend/` were modified.

## 3. Phase 3.8 Corrections

Before Phase 3.9, transformation was corrected for:

- Exact approved Indonesian month mapping.
- `pd.NaT` as missing before datetime processing.
- Leap-year and out-of-datetime64-bounds handling.
- Preservation of unsupported datetime text and precision issues.
- Exact RR source conversion without Float64 integer precision loss.
- Int64 capacity and `9007199254740993`-class precision loss protection.
- Semantic type/destination dtype consistency.
- Canonical 21-column and five-derived-column contract.
- Transformation audit fields and strict JSON-safe aggregate report.

Prerequisite Phase 3.1–3.8 suite: 300 unit tests passed.

## 4. Function Contract

`validate_output(dataframe, schema, required_rules, issues, baseline_profile)` returns a JSON-safe report containing:

- Quality gate.
- Per-check results.
- Before/after primary metrics.
- Retention and identifier uniqueness.
- Per-rule validity metrics.
- Derived and overall missing completeness.
- Blocking and warning issues.
- Upstream issue summary.
- Export eligibility.
- Execution status.

The function does not rename, cast, clean, impute, remove rows, or append columns.

## 5. Validation Rules

Checks include exact 26-column structure and order, canonical/dtype contract, conditional RR dtype, identifier non-missing/nonblank/uniqueness, required-field missing values, technical domain rules, TD format, target label/numeric consistency, temporal consistency, unknown categories, upstream unresolved issues, and pending decisions.

Missing allowed clinical values remain permitted and are not automatically failures.

## 6. Mathematical Quality Metrics

Primary completeness uses 21 primary columns:

```text
filled primary cells / (rows x 21) x 100
```

Retention uses output rows divided by baseline rows.

Identifier uniqueness uses unique non-missing, nonblank IDs divided by non-missing, nonblank IDs.

Validity is reported per rule with explicit numerator and denominator. Zero denominators return `not computable`.

The 26-column completeness is reported separately for structural context.

## 7. Before-After Quality Comparison

Official baseline:

- Raw rows: 1,030.
- Primary columns: 21.
- Raw primary missing: 644.
- Raw primary filled: 20,986.
- Raw complete rows: 762.

Official canonical result:

- Rows: 1,030.
- Primary missing: 645.
- Primary filled: 20,985.
- Primary complete rows: 761.
- Derived missing: `tanggal_lengkap=242`, `tahun=242`, `bulan=121`, `presisi_waktu=0`, `status_diare=0`.
- Overall missing: 1,250.
- Retention: 100%.
- Unique IDs: 1,030.
- Duplicate IDs: 0.

## 8. Upstream Issue Integration

Unresolved upstream FAIL issues force `FAIL`. Warning issue types remain warnings and are not converted to success. Statistical outliers and age-60 warnings remain separate from blocking technical/domain violations.

The official pipeline preserves:

- 252 statistical outlier cells.
- 235 observations with statistical outliers.
- 237 observations with combined row-level issues.
- 121 pending immunization observations.
- Geographic reference unavailable.
- Clinical and RR decisions pending.

## 9. Quality Gate Decision

Priority: `FAIL > WARNING > PASS`.

- `FAIL`: schema mismatch, dtype mismatch, missing/duplicate identifier, missing required value, target inconsistency, technical violation, conversion issue, or upstream FAIL.
- `WARNING`: statistical outliers, age 60, pending RR dtype, pending clinical/location/immunization decisions.
- `PASS`: no unresolved FAIL or WARNING.

Official gate: `WARNING`.

## 10. Export Eligibility

- `PASS`: candidate and final export eligible.
- `WARNING`: candidate local export eligible; final export blocked.
- `FAIL`: candidate and final export blocked.

Official result: candidate export eligible, final export blocked.

## 11. Unit Test Results

Command:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s app\preprocessing\tests -p "test_*.py" -v
```

Actual result after final review corrections: 342 tests passed, 0 failed.

Per-module counts:

| Module | Tests |
|---|---:|
| Loader | 29 |
| Understanding | 37 |
| Profiling | 33 |
| Integrity | 36 |
| Cleaning | 37 |
| Standardization | 42 |
| Outlier handling | 50 |
| Transformation | 38 |
| Validation | 39 |
| **Total** | **342** |

## 12. Regression Results

The official read-only pipeline ran loader, understanding, profiling, integrity, cleaning, standardization, outlier handling, transformation, and validation.

Final official regression: 22 assertions passed, 0 failed.

| Check | Result |
|---|---|
| Workbook shape and hash | 1,030 x 21; reference checksum unchanged |
| Loader missing baseline | 644 |
| Cleaning missing | 645 |
| Standardization approved changes | 73 |
| Statistical outliers | 252 |
| Canonical shape | 1,030 x 26 |
| Conversion issues | 0 |
| Target | 873 Diare, 157 Tidak Diare |
| Retention | 100% |
| Primary missing before/after | 644 / 645 |
| Derived missing | 605 total |
| Overall missing | 1,250 |
| Quality gate | WARNING |
| Candidate/final export | True / False |

## 13. Immutability and Checksum

The canonical DataFrame was compared before and after `validate_output` and remained identical. The source workbook SHA-256 remained:

```text
e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9
```

No CSV, XLSX, manifest, or other export artifact was written.

## 14. Acceptance Criteria

- Phase 3.8 corrections complete: PASS
- Phase 3.1–3.9 unit suite after final review: PASS 342/342
- Official gate: PASS for correct WARNING result
- Official export eligibility: PASS
- Blocking issue preservation: PASS
- Canonical DataFrame immutability: PASS
- Workbook immutability: PASS
- No protected area changes: PASS
- No export or pipeline implementation: PASS

## 15. Known Limitations

Technical validation does not establish clinical validity. Clinical thresholds, target definition, RR dtype, immunization mapping, and geographic reference remain pending. Public reports contain no patient values or IDs.

## 16. Scope Confirmation

Work was limited to preprocessing source/tests and preprocessing documentation. Phase 3.10 export, pipeline, API, backend, frontend, warehouse, database, and modeling work were not implemented. No dependency or commit/push was created.

## 17. Final Review Corrections

- Date validation checks actual calendar dates against the `datetime64[ns]` limits, rather than using year-only bounds. `OutOfBoundsDatetime` and overflow are reported as `datetime_out_of_bounds`.
- Missing target values and blank/whitespace-only identifiers remain blocking `FAIL` issues.
- Unknown target labels are represented only by an aggregate `unknown` count in public target-label counts.
- Transformation row-level issues are separate from the public aggregate report and can be collected through optional `internal_issues`.
- All-missing RR is kept as nullable `Int64` and reported as an `Int64_nullable_candidate`.
- Fractional RR values that cannot be represented faithfully in the output float are rejected as conversion issues.
- The validator consumes aggregate upstream reports and continues to block unresolved upstream `FAIL`; resolved issues do not count as unresolved.
- Baseline validation accepts the profiling report's `filled_cells` field.

Final verification: **342/342 unit tests passed** and **22/22 official regression checks passed**. Official baseline remained `1,030 x 26`, primary missing `645`, derived missing `605`, overall missing `1,250`, statistical outliers `252`, conversion errors `0`, retention `100%`, quality gate `WARNING`, candidate export eligible, and final export blocked. Source SHA-256 remained `e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9`.

Phase 3.9 final review corrections are complete. Stop for review; Phase 3.10 has not started.
