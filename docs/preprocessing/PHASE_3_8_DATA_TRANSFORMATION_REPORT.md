# Phase 3.8 — Data Transformation

**Status:** Selesai untuk review  
**Penanggung jawab:** Paulus

## 1. Objective

Mengubah DataFrame hasil tahap sebelumnya ke skema canonical secara deterministik dan read-only terhadap input. Implementasi menambahkan lima atribut turunan untuk tanggal dan target, tanpa mengimputasi missing, menghapus baris, melakukan scaling, atau mengubah makna atribut.

## 2. Files Created or Modified

**Dibuat:**

- `app/preprocessing/transformation.py`
- `app/preprocessing/tests/test_transformation.py`
- `docs/preprocessing/PHASE_3_8_DATA_TRANSFORMATION_REPORT.md`

**Dimodifikasi:**

- `app/preprocessing/__init__.py`
- `app/preprocessing/outlier_handling.py`
- `app/preprocessing/standardization.py`
- `app/preprocessing/understanding.py`
- `app/preprocessing/tests/test_outlier_handling.py`
- `app/preprocessing/tests/test_standardization.py`
- `app/preprocessing/tests/test_understanding.py`
- `docs/preprocessing/PROGRESS.md`
- `docs/preprocessing/CHANGELOG.md`
- `docs/preprocessing/TEST_REPORT.md`
- `docs/preprocessing/PHASE_3_7_OUTLIER_HANDLING_REPORT.md`

Tidak ada perubahan pada workbook sumber atau protected areas proyek.

## 3. Pre-Phase 3.8 Corrections

Sebelum implementasi, koreksi dan regression Phase 3.1–3.7 dijalankan sesuai prasyarat:

- IQR/fence overflow dari nilai finite kini menghasilkan status `computation unavailable`, null bounds/counts, dan issue `FAIL`; tidak ada NaN/Infinity yang menghasilkan false PASS.
- Toleransi floating-point memakai skala nilai dibandingkan dan ULP, tanpa floor `1.0`, agar nilai sangat kecil tidak mendapat toleransi berlebihan.
- Category dictionary menolak kategori kosong/whitespace; standardization menolak pending mapping untuk `Status Diare`.
- Regression resmi meneruskan schema yang telah diverifikasi `classify_columns` ke cleaning.
- Canonical names tetap menggunakan schema/Data Dictionary yang berlaku. Nama panjang kedua dokumen konsisten, dan tidak ada persetujuan perubahan nama alternatif yang terverifikasi.

Hasil preflight: seluruh **264 unit test Phase 3.1–3.7 PASS**; regression resmi pra-transformasi **28/28 PASS**. Untuk metrik outlier, terdapat **235 observasi unik dengan statistical outlier** dan **237 observasi unik dengan seluruh row-level issues**.

## 4. Function Contract

Fungsi publik:

```python
transform_to_canonical_schema(
    dataframe,
    schema,
    date_format,
    month_dictionary,
    target_mapping,
)
```

Mengembalikan `(transformed_dataframe, conversion_issue_report)`.

- Mewajibkan DataFrame dengan urutan 21 kolom asli yang sama persis dengan schema.
- Memvalidasi canonical-name uniqueness, derived-column collision, schema version, 21 definisi atribut, format tanggal, kamus bulan lengkap, dan target mapping yang disetujui.
- Menolak konfigurasi atau struktur input yang tidak valid dengan exception khusus.
- Report berisi dtype tujuan, hitungan issue, serta row positions dan rule identifiers. Report tidak memuat nilai sumber atau ID.
- Eksekusi sukses tidak berarti semua nilai valid; setiap konversi gagal direkam dan dapat ditindaklanjuti oleh tahap validasi.

## 5. Algorithm and Output Schema

### Mapping dan tipe

Nama kolom asli dipetakan exact ke `canonical_name` dari schema; DataFrame sumber tidak di-rename atau dimutasi. Atribut kategori, identifier, target label, dan TD memakai pandas nullable `string`; numerik menggunakan `Int64` atau `Float64`.

Untuk integer nullable, nilai pecahan, non-finite, non-numerik, atau di luar rentang Int64 menjadi missing pada output dan menghasilkan issue konversi—tanpa pembulatan. RR menggunakan `Int64` jika seluruh nilai valid integral. Jika ada nilai pecahan, nilai tetap sebagai `Float64` dan setiap kasus dicatat sebagai keputusan dtype pending, bukan dibulatkan.

### Tanggal

- Tanggal lengkap hanya diparse dengan format `%d/%m/%Y`.
- Objek tanggal native yang valid dipertahankan sebagai tanggal lengkap.
- Nama bulan Indonesia menghasilkan `bulan` saja; `tanggal_lengkap` dan `tahun` tetap null.
- Tanggal missing menghasilkan `tanggal_lengkap`, `tahun`, dan `bulan` null serta `presisi_waktu="Tidak diketahui"`.
- Tanggal invalid tidak ditebak; nilai sumber tetap tersedia pada `tgl_diagnosa` dan error dicatat.

### Target dan jumlah kolom

`status_diare_label` mempertahankan label sumber. Kolom `status_diare` ditambahkan dengan mapping exact `Diare=1` dan `Tidak Diare=0`. Label tak dikenal tidak dipaksa menjadi 0; target turunannya null dan issue `unknown_target_label` dicatat.

Output berisi 21 atribut canonical dan lima derived columns dengan urutan schema:

`tanggal_lengkap`, `tahun`, `bulan`, `presisi_waktu`, `status_diare`.

Total output harus tepat **26 kolom**.

## 6. Input and Output Contract

| Atribut | Input | Output |
|---|---|---|
| Identifier | Teks sumber sesuai hasil loader | `string`, format/leading zero dipertahankan |
| Umur dan frekuensi | Nilai numerik atau teks numerik | Nullable `Int64`; pecahan/error dilaporkan |
| Measurement numeric | Nilai numerik atau teks numerik | Nullable `Float64` |
| RR | Nilai numerik | `Int64` bila seluruh nilai valid integral; selain itu `Float64` dengan warning pending |
| Kategori/TD | Nilai sumber | Nullable `string`, tanpa mapping atau trimming tambahan |
| Tanggal sumber | String tanggal, nama bulan Indonesia, tanggal native, atau missing | Source string dan empat kolom presisi tanggal |
| Target | Label asli | Label sumber dipertahankan dan kolom numeric turunan ditambah |

Baris dan missing input tetap dipertahankan. Nilai individual tidak dicantumkan pada report.

## 7. Unit Test Results

Command:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s app\preprocessing\tests -p "test_*.py" -v
```

Hasil aktual: **287 tests, 287 PASS, 0 FAIL**.

23 test transformation baru mencakup exact 26-column schema, nullable dtypes, identifier/leading-zero, tanggal lengkap/native/bulan/missing/invalid, target unknown dan approved, error casting integer/float, rentang Int64, RR fractional fallback, validasi configuration/schema, input immutable, dan report tanpa nilai sumber.

## 8. Official Workbook Regression

Workbook resmi diuji read-only melalui loader, understanding, profiling, integrity, cleaning, standardization, outlier handling, lalu transformation.

Hasil regression akhir: **19 assertions, 19 PASS, 0 FAIL**.

| Pemeriksaan | Hasil |
|---|---|
| Workbook sumber | 1.030 baris × 21 kolom |
| Missing loader / setelah cleaning | 644 / 645 |
| ID unik / duplicate ID | 1.030 / 0 |
| Approved mapping Sumber Air | 73 perubahan; pending imunisasi tetap 121 observasi |
| IQR | 252 statistical outlier cells; quality `WARNING` |
| Output | 1.030 × 26; urutan canonical sesuai schema |
| Tanggal lengkap / bulan saja / tidak diketahui | 788 / 121 / 121 |
| Target `Diare` / `Tidak Diare` | 873 / 157; mapping output exact |
| Conversion issues / RR pending dtype issues | 0 / 0 |
| DataFrame input transformation | Identik sebelum dan sesudah |

Hash sebelum dan sesudah seluruh regression:

```text
e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9
```

Sama dengan checksum referensi; workbook asli tidak berubah. Tidak ada DataFrame atau nilai pasien individual yang dicetak.

## 9. Error Handling and Known Limitations

- Input columns/order, schema metadata, date format, month dictionary, dan target mapping yang tidak sesuai menghasilkan error spesifik.
- Nilai numeric/text/date yang tidak dapat dikonversi dicatat sebagai issue dan tidak disembunyikan sebagai missing biasa.
- Tanggal invalid tetap tidak diberi presisi rekaan. Unknown target menghasilkan target numeric missing dan issue, bukan label default.
- Fractional RR dipertahankan secara numeric sebagai `Float64` dengan issue warning karena fallback dtype masih pending.
- Missing required value dipertahankan; penetapan quality gate merupakan tanggung jawab Phase 3.9.
- Belum ada validation gate, export, persistence, atau pipeline lengkap.
- Definisi klinis diare akut, mapping imunisasi, batas klinis, dan verifikasi geografis tetap pending; Phase 3.8 tidak membuat keputusan klinis.

## 10. Acceptance Criteria

| Kriteria | Status |
|---|---|
| Preflight koreksi Phase 3.1–3.7 lulus | PASS — 264 unit test dan 28 regression assertions |
| 21 kolom dipetakan exact ke nama canonical schema | PASS |
| Output tepat 26 kolom | PASS |
| Nullable dtypes diterapkan dan conversion failures dilaporkan | PASS |
| Tanggal lengkap/bulan saja/missing tanpa merekayasa presisi | PASS |
| Label target dipertahankan dan mapping approved exact | PASS |
| DataFrame sumber dan workbook asli tidak berubah | PASS |
| Unit test suite lengkap | PASS — 287/287 |
| Official workbook regression | PASS — 19/19 |
| Protected areas dan dependencies | PASS — tidak diubah/tidak ditambah |

## 11. Scope Confirmation

Perubahan terbatas pada `app/preprocessing/`, test preprocessing, dan dokumentasi `docs/preprocessing/`. Tidak ada perubahan pada `etl/`, `warehouse/`, `models/`, `app/model/`, `paper/`, `frontend/`, `backend/`, atau dataset resmi. Tidak dilakukan EDA, feature engineering lanjutan, modeling, API, database ingestion, export, commit, atau push. Tidak ada dependency baru.

## 12. Readiness for Phase 3.9

Phase 3.8 siap direview. Jangan mulai Data Validation (Phase 3.9) sebelum hasil transformation ini disetujui. Isu conversion yang tersisa pada dataset baru harus diteruskan ke validasi, bukan diabaikan atau diimputasi.
