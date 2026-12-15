# Phase 3.4 — Data Integration Verification Report

**Status:** Selesai untuk review  
**Penanggung jawab:** Paulus

## 1. Objective

Memverifikasi integritas teknis tabel gabungan melalui struktur, identifier, duplicate rows/IDs/conflicts, lokasi, dan severity. Dataset tidak digabung ulang atau diubah.

## 2. Files Created or Modified

**Dibuat:**

- `app/preprocessing/integrity.py`
- `app/preprocessing/tests/test_integrity.py`
- `docs/preprocessing/PHASE_3_4_DATA_INTEGRATION_VERIFICATION_REPORT.md`

**Diperbaiki sesuai correction:**

- `app/preprocessing/loader.py`
- `app/preprocessing/profiling.py`
- `app/preprocessing/tests/test_profiling.py`
- `app/preprocessing/understanding.py`
- `app/preprocessing/tests/test_understanding.py`
- `app/preprocessing/__init__.py`
- `docs/preprocessing/PROGRESS.md`
- `docs/preprocessing/CHANGELOG.md`
- `docs/preprocessing/TEST_REPORT.md`

## 3. Minor Corrections

### Loader

Loader dan `schema.yaml` kini sinkron pada schema version `1.2.0`.

### Profiling

Pembulatan desimal tetap pada statistik machine-readable dihapus. Nilai yang tersedia dipertahankan sebagai float; NaN/Infinity dinyatakan null.

Profil kategori Kecamatan membedakan:

- 37 actual distinct non-missing values;
- satu reported `__UNLISTED_CATEGORY__` bucket;
- 1017 unlisted rows;
- 37 unlisted distinct values;
- missing 13;
- dictionary coverage `not_catalogued`.

### Understanding

Target mapping Status Diare divalidasi hanya pada `step08_target_mapping`: `Diare=1` dan `Tidak Diare=0`, dengan integer dan bukan boolean. Mapping pada atribut non-target ditolak. Category replacement mapping target string canonical disetujui.

## 4. Algorithm Explanation

1. Validasi tipe DataFrame, kelengkapan, kolom duplikat, kolom ID, dan kolom Kabupaten/Kecamatan.
2. Hitung identifier completeness, uniqueness, duplicate IDs, duplicate groups, dan trim-collision diagnostik.
3. Hitung duplicate rows terpisah dari duplicate IDs.
4. Bandingkan signature seluruh kolom non-ID untuk setiap kelompok duplicate ID.
5. Hitung empat kombinasi Kabupaten/Kecamatan dan reconcile dengan row count.
6. Jika location reference tersedia, lakukan exact pair membership terhadap referensi sintetis/disetujui.
7. Terapkan severity tertinggi: FAIL, WARNING, atau PASS.

## 5. Function Contract

```python
verify_integrity(
    dataframe,
    id_column,
    location_reference=None,
)
```

Return JSON-safe aggregate dictionary berisi structure, identifier completeness/uniqueness, duplicate rows/IDs/conflicts, location completeness, geographic status, issue summary, severity, dan limitations.

## 6. Mathematical Formulas

- ID completeness = non-missing IDs / total observations × 100%.
- ID uniqueness = unique non-missing IDs / non-missing IDs × 100%.
- Duplicate ID rate = duplicate IDs setelah kemunculan pertama / total observations × 100%.
- Duplicate row rate = duplicate rows / total observations × 100%.
- Empat kondisi lokasi dijumlahkan dan harus sama dengan N.

## 7. Identifier Integrity Results

Baseline resmi:

- Non-missing IDs: 1030
- Unique IDs: 1030
- Missing IDs: 0
- Duplicate IDs: 0
- ID completeness: 100%
- ID uniqueness: 100%
- Potential trim-collision: 0

## 8. Duplicate Conflict Results

- Duplicate rows: 0
- Duplicate ID groups: 0
- Duplicate ID conflict groups: 0
- Affected conflict rows: 0

ID missing tidak dikelompokkan sebagai duplicate ID.

## 9. Location Completeness Results

- Kabupaten dan Kecamatan terisi: 1004
- Kabupaten missing, Kecamatan terisi: 13
- Kabupaten terisi, Kecamatan missing: 0
- Kabupaten dan Kecamatan missing: 13
- Distinct complete location pairs: 25

Keempat kondisi konsisten dengan 1030 observasi.

## 10. Geographic Verification Status

Tanpa location_reference resmi, status adalah `not verified`. Pasangan lokasi tidak dinyatakan valid atau invalid, dan tidak ada fuzzy matching atau imputasi.

## 11. Severity and Issue Summary

Baseline resmi menghasilkan status keseluruhan `WARNING` karena missing lokasi dan geographic reference belum tersedia. Tidak ada FAIL untuk missing/duplicate/conflict ID.

Severity dipilih dari issue tertinggi. Missing ID, duplicate ID, dan duplicate conflict adalah FAIL. Missing lokasi, trim-collision, duplicate row, dan reference belum terverifikasi adalah WARNING.

## 12. Unit Test Results

Command aktual:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s app\preprocessing\tests -p "test_*.py" -v
```

Hasil aktual:

| Modul | Test |
|---|---:|
| Loader | 29 |
| Understanding | 30 |
| Profiling | 31 |
| Integrity | 29 |
| **Total** | **119** |

**119 PASS, 0 FAIL**.

## 13. Regression Results

Regression resmi memakai alur:

```text
load_workbook -> classify_columns -> profile_dataset -> verify_integrity
```

**24 pemeriksaan PASS, 0 FAIL**, termasuk:

- shape 1030 × 21;
- missing 644;
- 1030 unique non-missing IDs;
- duplicate rows/IDs/conflicts 0;
- ID completeness/uniqueness 100%;
- location conditions 1004/13/0/13;
- 25 distinct complete location pairs;
- geographic status not verified;
- DataFrame identik;
- SHA-256 sama dengan referensi.

## 14. DataFrame Immutability

`pandas.testing.assert_frame_equal` digunakan pada unit test dan regression. DataFrame tidak berubah.

## 15. Source Checksum

SHA-256 referensi resmi:

```text
e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9
```

Regression terakhir mengonfirmasi checksum sebelum dan sesudah seluruh alur sama dengan referensi.

## 16. Acceptance Criteria

| Kriteria | Status |
|---|---|
| Minor corrections selesai | PASS |
| Semua unit test lulus | PASS — 119/119 |
| Regression baseline lulus | PASS — 24/24 |
| ID integrity diperiksa | PASS |
| Duplicate/conflict dibedakan | PASS |
| Location completeness dihitung | PASS |
| Geographic status tidak dikarang | PASS |
| Tidak ada join/merge/reset nilai | PASS |
| Dataset dan DataFrame tidak berubah | PASS |

## 17. Known Limitations

- Tidak ada referensi kabupaten/kecamatan resmi dalam phase ini.
- Integritas teknis tidak membuktikan provenance gabungan rumah sakit/sumber asli.
- Trim collision hanya diagnostik dan tidak memperbaiki ID.
- Duplicate row adalah warning; duplicate ID/conflict adalah FAIL.

## 18. Scope Confirmation

Phase 3.4 selesai untuk review. Tidak ada Phase 3.5 Cleaning atau tahap berikutnya, pipeline lengkap, API, dashboard, warehouse, database, atau commit/push.
