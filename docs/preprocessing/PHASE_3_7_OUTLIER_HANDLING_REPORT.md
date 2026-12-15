# Phase 3.7 — Outlier & Invalid Value Handling

**Status:** Selesai untuk review  
**Penanggung jawab:** Paulus

## 1. Objective

Menandai statistical outlier menggunakan IQR dan memeriksa domain teknis yang disetujui secara read-only. Tidak ada nilai yang dihapus, diganti, diimputasi, di-winsorize, di-clip, atau dibulatkan.

## 2. Files Created or Modified

**Dibuat:**

- `app/preprocessing/outlier_handling.py`
- `app/preprocessing/tests/test_outlier_handling.py`
- `docs/preprocessing/PHASE_3_7_OUTLIER_HANDLING_REPORT.md`

**Diperbarui untuk koreksi minor dan Phase 3.7:**

- `app/preprocessing/standardization.py`
- `app/preprocessing/tests/test_standardization.py`
- `app/preprocessing/cleaning.py`
- `app/preprocessing/tests/test_cleaning.py`
- `app/preprocessing/__init__.py`
- `docs/preprocessing/PROGRESS.md`
- `docs/preprocessing/CHANGELOG.md`
- `docs/preprocessing/TEST_REPORT.md`

Tidak ada perubahan pada `schema.yaml`, `category_dictionary.yaml`, workbook resmi, atau dependency.

## 3. Minor Corrections Before Phase 3.7

- Actual distinct category count dipisahkan dari jumlah bucket pada report. Setiap kategori unknown berbeda ikut dihitung sebagai nilai aktual yang berbeda, tanpa menampilkan nilai unknown.
- Uncatalogued observations dipisahkan dari unknown categories dan missing. Kecamatan baseline: 1.017 non-missing, 13 missing, 37 distinct, coverage `not_catalogued`, unknown count 0.
- Dictionary standardization mewajibkan seluruh 10 konfigurasi kategori/target dalam schema; kolom yang tidak sesuai schema ditolak. Pemetaan Sumur/PDAM tetap whitelist V1, mapping imunisasi tetap pending, dan mapping target tetap khusus Step 08.
- Mapping rate memakai denominator non-missing sebelum standardisasi: Sumber Air `73 / 1.030 = 7,087378640777%`.
- Location reference yang diberikan hanya menyatakan ketersediaan referensi, bukan verifikasi membership geografis.
- Pemeriksaan target unchanged membandingkan nilai non-string dengan benar.
- Cleaning memvalidasi metadata schema lebih awal, dan selalu melaporkan missing ID/target atau kolom target yang tidak tersedia. Regression resmi menjalankan `classify_columns` sebelum `clean_representations` dan memberikan schema hasil validasi.

Regression resmi Phase 3.1–3.6 setelah koreksi lulus: shape 1.030 × 21, missing 644 sebelum cleaning dan 645 setelah satu placeholder TD dinormalisasi, 1.030 ID unik tanpa duplikasi, 73 sel standardisasi berubah, serta checksum sumber tetap sama.

## 4. Function Contract

```python
flag_outliers_and_invalid_values(
    dataframe,
    domain_rules,
    iqr_multiplier=1.5,
    quartile_interpolation="linear",
)
```

Return:

1. Issue table terpisah untuk penggunaan internal.
2. Aggregate report yang JSON-serializable dan tidak berisi nilai pasien/ID.

Input harus berisi tepat 21 kolom sumber sesuai urutan schema, tanpa nama kolom duplikat. Delapan kolom numerik semantik divalidasi eksplisit, tidak ditebak dari pandas dtype. DataFrame kosong, struktur tidak sesuai, domain rules tidak lengkap/tidak disetujui, IQR multiplier berbeda dari 1.5, atau interpolasi selain linear menghasilkan exception spesifik.

Issue table berisi `row_position`, `column_name`, `rule_identifier`, `issue_type`, `severity`, dan `review_status`. Posisi menggunakan urutan baris, bukan index pandas atau ID balita. Issue table tidak ditambahkan ke DataFrame utama dan tidak untuk artefak publik.

## 5. IQR Algorithm

Nilai missing dikeluarkan dari view numerik. Hanya angka finite yang lolos konversi digunakan untuk:

```text
Q1 = quantile(0.25, interpolation="linear")
Q3 = quantile(0.75, interpolation="linear")
IQR = Q3 - Q1
lower = Q1 - 1.5 × IQR
upper = Q3 + 1.5 × IQR
```

Nilai tepat pada fence bukan outlier. Toleransi pembanding floating point ialah `1e-12 × max(|value|, |bound|) + 4 × max(ulp(value), ulp(bound))`, sehingga skala nilai kecil tidak memakai floor 1. Jika input finite menghasilkan overflow saat menghitung IQR atau fence, statistik/batas terkait dan hitungan outlier bernilai null, status menjadi `computation unavailable`, dan issue eksplisit berstatus FAIL dicatat. Conversion error, boolean, tanggal, complex, NaN/Infinity yang tersimpan sebagai nilai non-missing, dan teks yang tidak dapat dikonversi tidak dimasukkan ke IQR.

Kondisi khusus:

- Tidak ada numeric valid: `not computable`, statistik/fence JSON null, tanpa flag.
- Satu angka valid: `insufficient sample`, tanpa statistical outlier.
- IQR nol dan semua nilai sama: tanpa statistical outlier.
- IQR nol tetapi variasi ada: issue `special_iqr_distribution`, warning, tanpa automatic outlier flag.

## 6. Domain Validation Rules

Aturan diterima hanya jika cocok dengan konfigurasi teknis Phase 3.7 yang disetujui:

| Atribut | Aturan teknis |
|---|---|
| Umur (bulan) | Angka integer nonnegatif; 60 bulan warning saja |
| BB (kg), TB (cm) | Angka finite positif; tidak ada batas klinis |
| Frekuensi makan, Frekuensi BAB | Integer nonnegatif |
| RR | Angka finite positif; nilai pecahan dilaporkan sebagai pending dtype decision, tanpa rounding |
| Suhu | Harus finite; unit/batas klinis tetap pending |
| SpO2 | 0 sampai 100 inklusif |
| TD | Dua komponen angka finite dipisahkan `/`; missing diperbolehkan; tidak ada batas klinis |
| Atribut wajib | Missing ID, target, atau field wajib lain dilaporkan tanpa imputasi |

Domain validation terpisah dari IQR. Statistical outlier berstatus WARNING dan tidak otomatis menjadi domain violation. Conversion error, pelanggaran domain, format TD tidak valid, serta missing required value bersifat blocking/unresolved. Missing pada atribut nullable tidak dianggap invalid.

## 7. Statistical Outlier Results

| Atribut | Valid n | Q1 | Q3 | Lower | Upper | Lower flags | Upper flags | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Umur (bulan) | 1.030 | 9 | 30 | -22,5 | 61,5 | 0 | 0 | 0 |
| BB (kg) | 1.030 | 7,2 | 11,9 | 0,15 | 18,95 | 0 | 4 | 4 |
| TB (cm) | 1.030 | 68 | 85 | 42,5 | 110,5 | 1 | 5 | 6 |
| Frekuensi makan dalam 24 jam terakhir | 1.030 | 3 | 5 | 0 | 8 | 0 | 0 | 0 |
| Frekuensi BAB 24 jam | 1.030 | 4 | 9 | -3,5 | 16,5 | 0 | 0 | 0 |
| RR | 909 | 22 | 30 | 10 | 42 | 0 | 38 | 38 |
| Suhu | 909 | 36,8 | 37,2 | 36,2 | 37,8 | 35 | 132 | 167 |
| SpO2 | 909 | 98 | 99 | 96,5 | 100,5 | 37 | 0 | 37 |
| **Total** |  |  |  |  |  | **73** | **179** | **252** |

Nilai machine-readable pada report mempertahankan presisi floating point; angka pada tabel ditampilkan mengikuti presisi baseline referensi.

## 8. Domain Validation Summary

- Numeric conversion errors: **0**.
- Numeric domain violations: **0**.
- Invalid TD formats: **0**.
- Required ID/target/other required values missing: **0**.
- TD valid format: **908** nilai non-missing; missing **122**.
- Umur tepat 60 bulan: **3 WARNING**.
- Fractional RR: **0**; dtype decision tetap pending jika ditemukan pada data lain.
- Statistical outlier cells: **252**.

## 9. Issue Severity and Affected Observations

Regression resmi final menjalankan **28 assertion: 28 PASS, 0 FAIL**. Aggregate issue events pada workbook resmi: **257**, terdiri dari:

- 252 `statistical_outlier` berstatus WARNING.
- 3 `population_boundary_pending` untuk umur 60 bulan.
- 2 `clinical_rule_pending` untuk konteks klinis Suhu dan TD.

Terdapat **235 observasi unik dengan statistical outlier**. Jika 3 issue usia 60 bulan ikut dihitung, ada **237 observasi unik dengan semua row-level issues**. Jumlah sel issue unik tetap **255**: 252 sel outlier ditambah 3 sel usia 60 bulan. Dua issue clinical-pending adalah aturan konfigurasi, tanpa row position.

Execution status `success` hanya menunjukkan proses berhasil dijalankan. Quality status tetap `WARNING`, bukan `PASS`, karena statistical outlier dan keputusan klinis memerlukan review.

## 10. Pending Decisions

- Batas populasi untuk umur tepat 60 bulan.
- Tipe tujuan RR jika terdapat nilai pecahan.
- Unit dan batas klinis Suhu.
- Unit dan batas klinis TD.
- Definisi klinis target diare akut, mapping imunisasi (121 observasi), dan verifikasi geografis tetap unresolved dari tahap sebelumnya; outlier report tidak menghapus atau menimpa laporan upstream tersebut.
- Tidak ada batas klinis BB/TB/RR/TD/Suhu baru yang ditambahkan.

## 11. Unit Test Results

Command:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s app\preprocessing\tests -p "test_*.py" -v
```

Hasil awal Phase 3.7: **255 tests; 255 PASS; 0 FAIL**. Setelah koreksi pra-Phase 3.8 dan tambahan test robustness, suite Phase 3.1–3.7 dijalankan ulang: **264 tests; 264 PASS; 0 FAIL**.

| Modul | Test | Hasil |
|---|---:|---|
| Loader | 29 | PASS |
| Understanding | 37 | PASS |
| Profiling | 33 | PASS |
| Integrity | 36 | PASS |
| Cleaning | 37 | PASS |
| Standardization | 42 | PASS |
| Outlier handling | 50 | PASS |
| **Total setelah koreksi** | **264** | **PASS** |

Test baru menggunakan fixture sintetis dan mencakup validasi input/configuration, Q1/Q3 linear, fence, exact boundary/tolerance, IQR khusus, missing dan conversion errors, technical domains, TD, required missing, issue reconciliation, row positions, JSON serialization, privacy, retensi, dan immutability.

## 12. Official Regression Results

Alur read-only:

```text
load_workbook
-> classify_columns
-> profile_dataset
-> verify_integrity
-> clean_representations (validated schema)
-> standardize_categories
-> flag_outliers_and_invalid_values
```

Hasil aktual:

- Shape input/outlier: **1.030 × 21**.
- Missing: **644** dari loader; **645** setelah satu placeholder TD dibersihkan; tetap 645 saat outlier flagging.
- Complete/incomplete rows setelah cleaning: **761 / 269**.
- ID unik: **1.030**; duplicate ID: **0**.
- Standardization changed cells: **73**; missing tidak berubah.
- Semua Q1/Q3, bounds, dan hitungan outlier pada tabel §7 sesuai baseline.
- Regression assertions: **28 PASS, 0 FAIL**.
- Total outlier: **252**; umur 60: **3 warnings**.
- TD: **908** valid format; **122** missing.
- Domain violation dan conversion error: **0**.
- Distinct affected cells: **255**.
- Observations with statistical outliers / any row-level issues: **235 / 237**.
- Rows removed/changed cells oleh Step 07: **0 / 0**.
- Execution/quality status: `success` / `WARNING`.
- Semua assertion regresi lulus.

## 13. Immutability and Source Checksum

DataFrame sebelum dan sesudah pemanggilan Step 07 identik; tidak ada kolom flag permanen, baris dihapus, atau nilai diubah. Retensi observasi **100%**.

SHA-256 sebelum dan sesudah proses sama dengan referensi:

```text
e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9
```

Workbook sumber dibaca read-only. Tidak ada dataset yang diekspor.

## 14. Acceptance Criteria

| Kriteria | Status |
|---|---|
| Minor corrections selesai dan diuji | PASS |
| Semua Phase 3.1–3.7 unit tests lulus setelah koreksi pra-Phase 3.8 | PASS — 264/264 |
| Regression IQR resmi sesuai baseline | PASS — 252 flags |
| IQR dan domain checks dipisahkan | PASS |
| Missing dan conversion errors dibedakan | PASS |
| Issue table terpisah dari dataset utama | PASS |
| Tidak ada drop, imputation, clipping, winsorization, atau rounding | PASS |
| Keputusan klinis pending tidak ditebak | PASS |
| Data retention 100%; workbook tidak berubah | PASS |
| Protected project areas unchanged | PASS |

## 15. Known Limitations and Blockers

Tidak ada blocker teknis untuk Phase 3.7. Pemeriksaan teknis tidak menyatakan clinical validity. Batas klinis untuk BB/TB/RR/Suhu/TD dan keputusan umur 60 bulan tetap memerlukan persetujuan. Geographic membership belum verified tanpa referensi resmi; 121 observasi mapping imunisasi tetap pending. Nilai IQR ekstrem hanya flags untuk review, bukan keputusan menghapus data.

## 16. Scope Confirmation

Laporan ini membahas Phase 3.7; Phase 3.8 dilaksanakan kemudian dan didokumentasikan terpisah di `PHASE_3_8_DATA_TRANSFORMATION_REPORT.md`. Tidak ada perubahan pada `etl/`, `warehouse/`, `models/`, `app/model/`, `paper/`, `frontend/`, `backend/`, atau workbook sumber. Tidak ada Phase 3.9 validation/export, pipeline lengkap, API, dashboard, warehouse, commit, atau push. Tidak ada dependency baru.
