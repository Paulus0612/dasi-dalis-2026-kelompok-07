# Phase 3.1 — Data Loading Report

**Status:** Selesai setelah koreksi minor dan regression ulang  
**Penanggung jawab:** Paulus  
**Tanggal:** 10 Desember 2026

## 1. Objective

Mengimplementasikan loader `.xlsx` dengan validasi fail-fast pada path, workbook, sheet, dan header; membaca schema resmi 21 kolom; menjaga ID/missing sesuai kontrak; serta menghasilkan metadata dan SHA-256 tanpa mengubah sumber.

## 2. Files Created or Modified

**Source/config/test dibuat:**

- `app/preprocessing/__init__.py`
- `app/preprocessing/loader.py`
- `app/preprocessing/schema.yaml`
- `app/preprocessing/tests/__init__.py`
- `app/preprocessing/tests/test_loader.py`

**Dokumentasi diperbarui/dibuat:**

- `docs/preprocessing/PROGRESS.md`
- `docs/preprocessing/CHANGELOG.md`
- `docs/preprocessing/TEST_REPORT.md`
- `docs/preprocessing/PHASE_3_1_DATA_LOADING_REPORT.md`

Implementasi Phase 3.1 tidak mencakup tahap preprocessing berikutnya. Phase 3.2 dilaporkan terpisah.

## 3. Function Implementation

Fungsi utama:

```python
load_workbook(
    path,
    sheet_name,
    expected_columns,
    missing_policy,
    dtype_overrides=None,
)
```

Return: `(dataframe, metadata, source_sha256)`.

Exception spesifik: `InputFileNotFoundError`, `InputPathIsDirectoryError`, `UnsupportedWorkbookFormatError`, `WorkbookReadError`, `WorkbookSchemaError`, `IdentifierRepresentationError`, `FormulaCellError`, `ExcelErrorCellError`, `EmptyDatasetError`, dan `SourceChangedDuringLoadError`.

## 4. Algorithm Explanation

1. Memastikan path ada, merupakan file biasa, dan suffix `.xlsx`.
2. Menghitung SHA-256 sumber sebelum dibaca.
3. Membuka workbook menggunakan OpenPyXL dalam read-only mode.
4. Memastikan tepat satu sheet bernama `Data Gabungan`.
5. Memeriksa header asli sebelum Pandas: header kosong, non-text, duplikat, missing, extra, atau urutan salah menyebabkan error.
6. Memeriksa `cell.data_type` dengan OpenPyXL (`data_only=False`) sebelum Pandas membaca data. Formula dan Excel error ditolak; formula/error pada kolom ID menghasilkan `IdentifierRepresentationError`, sedangkan formula dan Excel error di kolom lain menghasilkan exception spesifik.
7. Pesan formula/error hanya menyebut kategori, nama kolom, dan jumlah temuan; nilai sel dan formula mentah tidak ditampilkan atau dieksekusi.
8. Memastikan nilai ID nonblank tersimpan sebagai text cell; numeric/format ambigu ditolak, bukan dikonversi dengan tebakan.
9. Membaca sheet dengan Pandas tanpa default NA token parsing; literal `"nan"` dan teks literal `"#N/A"` dipertahankan.
10. Mengubah sel kosong dan string whitespace-only menjadi `pd.NA`, sambil menghitung kedua kategori terpisah. Nilai string lain tidak di-trim.
11. Membiarkan placeholder TD `"."`, kategori, tanggal, dan nilai numeric dalam representasi sumber; tidak ada cleaning, cast, parsing, atau penghapusan baris.
12. Menghitung ulang checksum; jika berbeda dari hash awal, loader gagal.

## 5. Input and Output Contract

Kontrak loading awal menggunakan schema version `1.0.0`. Pada Phase 3.2, `schema.yaml` diperluas menjadi `1.1.0` untuk definisi atribut; seluruh field kontrak loading Phase 3.1 tetap ada dan tidak berubah.

Metadata mencakup nama file, sheet, jumlah sheet, row/column count, original column names, source hash, schema version, loading status, serta hitungan blank/whitespace normalization. Tidak ada ID atau baris pasien di metadata.

## 6. Unit Test Results

Command aktual:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B -m unittest discover -s app\preprocessing\tests -p "test_*.py" -v
```

**Hasil setelah koreksi:** 29 tests; 29 PASS; 0 FAIL. Delapan test tambahan mencakup formula/error, teks `#N/A`, formula ID, urutan/non-text header, ID kosong, dan perubahan sumber saat load. Fixture dibuat sintetis dalam `tempfile`; tidak menggunakan data pasien.

## 7. Regression Test Results

Workbook diuji secara read-only. Hasil pemeriksaan aktual:

| Pemeriksaan | Hasil |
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

**Jumlah pemeriksaan regression:** 11 PASS, 0 FAIL. Baseline hanya regression untuk workbook resmi, bukan batas runtime.

## 8. Source Checksum Verification

Hash referensi dan aktual:

```text
e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9
```

Hash yang dilaporkan loader sama dengan referensi; hash sumber sebelum/sesudah load identik.

## 9. Error Handling

- File tidak ada, path direktori, extension salah, workbook corrupt/unreadable, struktur sheet/header invalid, ID numeric/ambigu, formula, Excel error, dan dataset tanpa observasi menghasilkan exception spesifik.
- Kebijakan missing atau dtype override yang tidak didukung ditolak sebagai input konfigurasi invalid.
- Pesan error tidak menyertakan nilai ID atau baris pasien.
- Tidak ada broad catch yang mengubah error menjadi sukses.

## 10. Acceptance Criteria Status

Semua acceptance criteria Phase 3.1 lulus: workbook terbaca; schema diperiksa sebelum Pandas; invalid inputs menghasilkan error spesifik; semua test lulus; regression sesuai; missing tidak diubah menjadi string; jumlah observasi tidak di-hardcode; dataset asli tidak berubah.

## 11. Known Limitations and Blockers

- Hanya workbook `.xlsx`, satu sheet `Data Gabungan`, dan header exact sesuai urutan schema yang didukung.
- Kolom ID yang nilai nonblank-nya disimpan secara numeric atau formula ditolak; loader tidak menebak format/leading zero.
- Metadata kosong/whitespace normalization dihitung saat load agar tahap cleaning tidak menghitung perubahan yang sama lagi.
- Loader belum melakukan Data Understanding, profiling, cleaning (termasuk normalisasi TD), standardisasi, transformasi, validasi kualitas, atau export.
- Tidak ada blocker teknis pada lingkup Data Loading.

## 12. Readiness for Phase 3.2

Koreksi Phase 3.1 dan regression resmi lulus sebelum implementasi Phase 3.2 dimulai. Tidak ada fungsi Data Understanding yang menjadi bagian dari implementasi Phase 3.1.

## Scope Confirmation

Tidak ada dataset yang diubah. Tidak ada file pada `etl/`, `warehouse/`, `models/`, `app/model/`, `paper/`, `frontend/`, atau `backend/` yang dibuat/diubah. Tidak ada EDA, model, warehouse, database, API, atau commit/push.
