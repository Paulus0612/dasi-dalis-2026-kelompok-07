# Phase 3.2 — Data Understanding Report

**Status:** Selesai untuk review  
**Penanggung jawab:** Paulus

## 1. Objective

Mengklasifikasikan 21 kolom sumber menggunakan exact mapping dari nama asli ke canonical snake_case, membedakan dtype aktual dari semantic type dan dtype tujuan, serta melaporkan kategori/domain dan keputusan yang masih pending. Fungsi ini read-only dan tidak mengubah DataFrame.

## 2. Files Created or Modified

**Dibuat:**

- `app/preprocessing/understanding.py`
- `app/preprocessing/category_dictionary.yaml`
- `app/preprocessing/tests/test_understanding.py`
- `docs/preprocessing/PHASE_3_2_DATA_UNDERSTANDING_REPORT.md`

**Diperbarui:**

- `app/preprocessing/schema.yaml` — definisi 21 atribut, tipe, domain, nullable, nama turunan yang dicadangkan, dan versi schema `1.1.0`.
- `app/preprocessing/loader.py` dan `app/preprocessing/tests/test_loader.py` — koreksi Phase 3.1 dan test tambahan.
- `docs/preprocessing/PHASE_3_1_DATA_LOADING_REPORT.md`
- `docs/preprocessing/PROGRESS.md`
- `docs/preprocessing/CHANGELOG.md`
- `docs/preprocessing/TEST_REPORT.md`

Tidak ada perubahan pada folder protected atau workbook sumber.

## 3. Minor Correction Phase 3.1

Sebelum Pandas membaca data, loader memeriksa `cell.data_type` dengan OpenPyXL menggunakan `data_only=False`. Formula dan Excel error ditolak agar tidak menjadi NULL tanpa diketahui; formula/error pada kolom ID menghasilkan `IdentifierRepresentationError`, sedangkan formula dan Excel error pada kolom lain menghasilkan `FormulaCellError` dan `ExcelErrorCellError`.

Pesan error hanya memuat kategori, kolom, dan jumlah temuan. Formula tidak dieksekusi dan nilai mentah tidak disertakan. Teks literal `"#N/A"` tetap diterima bila disimpan sebagai teks. Delapan test koreksi ditambahkan; total loader menjadi 29 PASS. Regression workbook resmi lulus 11/11 pemeriksaan sebelum implementasi Phase 3.2 dimulai.

## 4. Algorithm Explanation

1. Memastikan input berupa DataFrame serta konfigurasi schema/category dictionary berbentuk mapping.
2. Memvalidasi kelengkapan atribut, original/canonical uniqueness, semantic group, snake_case canonical names, dtype tujuan, unit, nullable, allowed values, domain, dan status pending.
3. Memastikan 21 nama kolom DataFrame sama dengan definisi schema; kolom hilang, ekstra, atau duplikat menghasilkan exception spesifik.
4. Memastikan kategori/target memiliki konfigurasi terpisah untuk kategori teramati, kategori disetujui, mapping disetujui, dan mapping pending.
5. Menghitung jumlah dan persentase atribut per semantic group secara dinamis: `jumlah kelompok / total atribut * 100`.
6. Menghasilkan laporan dari metadata schema dan `Series.dtype`; tidak membaca atau mengembalikan nilai individual.
7. Mengembalikan mapping nama kolom, tanpa menerapkannya pada DataFrame.

## 5. Function Contract

```python
classify_columns(dataframe, schema, category_dictionary)
```

Return berupa tuple `(schema_report, original_to_canonical_mapping)`.

`schema_report` memuat versi schema/dictionary, total atribut, jumlah dan persentase per kelompok, nama original/canonical, dtype aktual, semantic type, dtype tujuan, unit, nullable, required-field status, allowed values, domain, verification status, pending rules, serta kategori/mapping yang relevan.

Exception utama: `SchemaDefinitionError`, `InvalidSemanticTypeError`, `CategoryDictionaryError`, `MissingColumnError`, `UnexpectedColumnError`, dan `DuplicateColumnError`.

## 6. Schema Classification

Baseline schema mencakup 21 atribut dengan komposisi:

| Kelompok | Jumlah | Persentase |
|---|---:|---:|
| Identifier | 1 | 4,76% |
| Numerik diskrit | 3 | 14,29% |
| Numerik pengukuran | 5 | 23,81% |
| Kategorikal | 9 | 42,86% |
| Klinis majemuk | 1 | 4,76% |
| Temporal | 1 | 4,76% |
| Target | 1 | 4,76% |
| **Total** | **21** | **100,00%** |

Canonical names mengikuti Data Dictionary, termasuk `ID BALITA -> id_balita`, `Umur (bulan) -> umur_bulan`, `BB (kg) -> bb_kg`, `TB (cm) -> tb_cm`, dan `Status Diare -> status_diare_label`. Kelima nama turunan dicadangkan untuk mencegah collision. Tidak ada rename DataFrame.

Mapping `Sumur -> Air sumur` dan `PDAM -> Air PDAM` dicatat sebagai disetujui; `Air sumur terlindungi` tetap kategori berbeda. Mapping imunisasi `Ya/Tidak -> Sudah/Belum`, definisi diare akut, usia 60 bulan, batas klinis, dan verifikasi wilayah tetap pending.

## 7. Unit Test Results

Command aktual dari root repository:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s app\preprocessing\tests -p "test_*.py" -v
```

**Hasil:** 49 tests; 49 PASS; 0 FAIL (29 loader dan 20 Data Understanding). Test Data Understanding mencakup schema lengkap, kelompok/persentase, kolom hilang/ekstra/duplikat, canonical collision, tipe semantic invalid, perbedaan dtype aktual/semantik, aturan pending, mapping kategori, immutability, dan ketiadaan nilai individual pada report.

Pylance diagnostics untuk `loader.py`, `understanding.py`, `test_loader.py`, dan `test_understanding.py`: 0 diagnostic.

## 8. Regression Test Results

Workbook resmi diperiksa read-only. **14 PASS, 0 FAIL**:

- Loader success; 1.030 observasi; 21 atribut; 644 missing; ID non-missing bertipe string.
- Semua atribut terklasifikasi; mapping original-to-canonical berisi 21 entri unik; canonical names unik.
- Jumlah kelompok sesuai kontrak dan persentase berjumlah 100%.
- DataFrame identik sebelum dan sesudah `classify_columns`.
- Loader schema version sesuai konfigurasi.
- SHA-256 sesuai referensi dan tidak berubah selama proses.

SHA-256 referensi dan aktual:

```text
e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9
```

Tidak ada DataFrame, ID, atau nilai individual yang dicetak.

## 9. DataFrame Immutability Verification

Test sintetis menggunakan `pandas.testing.assert_frame_equal`; regression workbook membandingkan DataFrame sebelum dan sesudah classification. Kedua pemeriksaan lulus. Fungsi hanya membaca nama kolom dan dtype aktual, lalu membentuk objek report terpisah; tidak melakukan rename, cast, cleaning, imputation, mapping, parsing, drop, join, atau merge.

## 10. Acceptance Criteria

| Kriteria | Status |
|---|---|
| Koreksi minor loader Phase 3.1 selesai | PASS |
| Unit test Phase 3.1 dan 3.2 lulus | PASS — 49/49 |
| Regression resmi lulus | PASS — 14/14 |
| Definisi schema lengkap untuk 21 atribut | PASS |
| Canonical mapping unik dan tanpa collision derived | PASS |
| DataFrame tidak berubah | PASS |
| Keputusan klinis/mapping pending tidak diaktifkan | PASS |
| Folder protected dan dataset asli tidak diubah | PASS |

## 11. Known Limitations and Blockers

- Dtype tujuan RR tetap kondisional sesuai data dictionary; nilai non-integer memerlukan keputusan schema.
- Kategori Kecamatan belum dikatalogkan dalam Data Dictionary; normalisasi membutuhkan referensi wilayah resmi.
- Unit/batas klinis tertentu, batas usia 60 bulan, definisi diare akut, dan mapping imunisasi masih memerlukan konfirmasi.
- Data Understanding hanya mengklasifikasikan metadata; tidak menguji isi nilai terhadap domain dan tidak menjalankan mapping.
- Tidak ada blocker teknis untuk meninjau Phase 3.2.

## 12. Scope Confirmation and Readiness

Phase 3.2 selesai dan siap direview. Phase 3.3 Data Profiling **belum** diimplementasikan. Tidak ada EDA, feature engineering, model, ETL Warehouse, database, API, atau integrasi dashboard. Tidak ada dependency yang diinstal dan tidak ada commit/push.
