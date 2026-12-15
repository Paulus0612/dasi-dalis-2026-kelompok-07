# Spesifikasi Teknis Data Preprocessing

**Status:** Spesifikasi Phase 2 - belum diimplementasikan  
**Tanggal finalisasi:** 10 Desember 2026  
**Penanggung jawab:** Paulus

> Spesifikasi ini merancang preprocessing saja. Tidak ada data individual pasien dalam dokumen ini.

## 1. Tujuan dan Batasan

Mendefinisikan kontrak teknis bagi 10 tahapan preprocessing:

1. Data Loading
2. Data Understanding
3. Data Profiling
4. Data Integration Verification
5. Data Cleaning
6. Data Standardization
7. Outlier & Invalid Value Handling
8. Data Transformation
9. Data Validation
10. Data Export

Tidak termasuk EDA penelitian, feature engineering lanjutan, machine learning, model evaluation, ETL/Data Warehouse, database ingestion, dashboard, atau pekerjaan anggota kelompok lain. Ekspor hanya ke file lokal CSV dan Excel.

## 2. Dataset dan Referensi Terverifikasi

Path sumber resmi aktual:

```text
data/raw/dataset_diare_balita_FINAL_ID_ANK.xlsx
```

Nama pada prompt/PDF berakhiran `(2)`, sedangkan path aktual tidak. Hash SHA-256 aktual cocok dengan hash dalam PDF: `e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9`. Jangan rename atau mengubah workbook.

`REPOSITORY_AUDIT.md` adalah snapshot Phase 1. Verifikasi Phase 2 pada 10 Desember 2026 memperbarui status ketersediaan workbook/PDF; hasil verifikasi terbaru pada dokumen ini yang digunakan untuk perencanaan.

Workbook terverifikasi secara read-only:

- Sheet tunggal: `Data Gabungan`
- Baseline: 1.030 baris, 21 atribut
- Missing: 644 sel
- Duplikat baris: 0
- ID terisi dan unik: 1.030
- Tidak ada sheet `Peta ID`, atribut `asal_data`, atau atribut asal rumah sakit

Baseline ini menjadi **regression test** terhadap salinan dataset resmi yang sama, bukan hard limit pipeline. Dataset masa depan boleh memiliki jumlah baris berbeda jika schema dan aturan wajib tetap dipenuhi.

Environment yang diverifikasi: Python 3.12.6, pandas 2.3.3, NumPy 2.5.5, openpyxl 3.1.5, PyYAML 6.0.3. Import berhasil di `.venv`; tidak ada paket diinstal.

## 3. Arsitektur yang Diusulkan

Lokasi logika preprocessing diusulkan sebagai paket Python independen:

```text
app/preprocessing/
├── __init__.py
├── loader.py
├── understanding.py
├── profiling.py
├── integrity.py
├── cleaning.py
├── standardization.py
├── outlier_handling.py
├── transformation.py
├── validation.py
├── exporter.py
├── pipeline.py
├── schema.yaml
├── category_dictionary.yaml
└── tests/                 # unittest bawaan Python
```

Semua jalur di atas merupakan **usulan file/folder baru**, bukan struktur yang sudah ada. Folder `app/preprocessing/` tidak dibuat dalam Phase 2. Walaupun `app/` sudah digunakan untuk Python, `docs/architecture/REPOSITORY_STRUCTURE.md` saat ini hanya mendokumentasikan `app/model/`; karena struktur mengikuti panduan dosen, pembuatan subfolder baru harus mendapat persetujuan terlebih dahulu. Usulan ini tidak memindahkan atau mengubah folder utama.

Lokasi pendukung yang sudah tersedia:

- Notebook pengembangan: `notebooks/data_cleaning/`
- Dataset sumber: `data/raw/`
- Dataset bersih berversi: `data/processed/`
- Manifest dan log agregat: `data/metadata/`
- Laporan kualitas agregat: `docs/laporan-kualitas-data/`
- Spesifikasi dan catatan preprocessing: `docs/preprocessing/`
- Kamus data: `docs/data-dictionary/`

Notebook dan FastAPI masa depan harus memanggil fungsi preprocessing yang sama, bukan menyalin algoritma. Pada Phase 2 tidak ada endpoint atau integrasi UI yang dirancang untuk implementasi.

## 4. Invariants dan Kebijakan Umum

- Sumber dibuka hanya untuk dibaca; seluruh transformasi bekerja pada salinan DataFrame.
- Versi 1 hanya mendukung `.xlsx`.
- Header asli diperiksa langsung dari workbook sebelum Pandas agar header duplikat tidak tertutupi.
- Kolom wajib adalah 21 header resmi yang tercantum di data dictionary; schema mismatch menghentikan pipeline.
- Pembacaan mempertahankan teks ID dan membedakan blank/missing dari teks literal. Teks `"nan"` tidak boleh menjadi hasil konversi missing.
- Kebijakan missing: sel kosong/`None` dan string yang setelah trim menjadi kosong -> missing; string literal `"nan"` tetap teks. Placeholder lain hanya menjadi missing jika tercantum eksplisit dalam rule per kolom, seperti `TD='.'`.
- Missing klinis dipertahankan. Tidak ada imputasi otomatis, penghapusan baris otomatis, atau penghapusan konflik ID.
- Tidak ada join, merge, concat ulang, kolom `asal_data`, atau asumsi asal rumah sakit dari kabupaten.
- Kategori tidak dikenal dan nilai klinis meragukan ditandai, tidak dinormalisasi dengan tebakan.
- Outlier hanya dihitung dan diberi flag di hasil validasi terpisah, bukan kolom permanen dataset utama.
- Log dan laporan yang dapat dibagikan hanya berisi agregat/metadata, tanpa ID atau nilai individual.
- Tidak ada database atau warehouse.

## 5. Kontrak Teknis Sepuluh Tahapan

Setiap tahap di bawah menyatakan tujuan, kontrak fungsi, input/output, algoritma ringkas, kondisi error, acceptance, test inti, dan ketergantungan.

Parameter yang dapat dikonfigurasi harus berasal dari schema/dictionary berversi, bukan nilai klinis tersembunyi di kode:

| Fungsi | Parameter utama yang diusulkan |
|---|---|
| `load_workbook` | `path`, `sheet_name`, `expected_columns`, `missing_policy`, `dtype_overrides` |
| `classify_columns` | `dataframe`, `schema`, `category_dictionary` |
| `profile_dataset` | `dataframe`, `schema`, `numeric_columns`, `ddof=1`, `quartile_interpolation="linear"` |
| `verify_integrity` | `dataframe`, `id_column`, `location_reference` (opsional, harus disetujui) |
| `clean_representations` | `dataframe`, `trim_strings`, `empty_to_missing`, `placeholder_rules` |
| `standardize_categories` | `dataframe`, `category_dictionary`, `location_reference` (opsional, harus disetujui) |
| `flag_outliers_and_invalid_values` | `dataframe`, `domain_rules`, `iqr_multiplier=1.5`, `quartile_interpolation="linear"` |
| `transform_to_canonical_schema` | `dataframe`, `schema`, `date_format`, `month_dictionary`, `target_mapping` |
| `validate_output` | `dataframe`, `schema`, `required_rules`, `issues`, `baseline_profile` |
| `export_versioned_dataset` | `dataframe`, `validation_result`, `version`, `output_paths`, `source_hash`, `config_version`, `code_version` |
| `run_preprocessing` | `source_path`, `schema_path`, `dictionary_path`, `output_version` |

Error harus spesifik pada tahap dan surfaced ke pemanggil. Tidak ada broad catch yang mengubah kegagalan menjadi hasil sukses atau fallback silent.

### Step 01 — Data Loading

- **Fungsi:** `load_workbook`
- **File usulan:** `app/preprocessing/loader.py`
- **Tujuan:** fail-fast pada input workbook yang tidak memenuhi format/schema.
- **Input/parameter:** path sumber; nama sheet; schema 21 kolom; kebijakan missing.
- **Algoritma:** periksa file ada, ekstensi tepat `.xlsx`, dan dapat dibaca; inspeksi sheet/header mentah dengan openpyxl; wajib tepat satu sheet `Data Gabungan`; tolak header blank/duplikat/missing/extra; setelah itu baca data dengan Pandas dan aturan NA eksplisit; normalisasi sel kosong/whitespace menjadi missing; jaga `ID BALITA` sebagai string; pastikan ada baris; hitung hash sumber.
- **Return:** DataFrame salinan, metadata workbook, checksum sumber.
- **Error:** file hilang, ekstensi salah, workbook rusak, jumlah/nama sheet salah, header kosong/duplikat, schema mismatch, data kosong.
- **Acceptance:** seluruh 21 header cocok, ID bukan hasil konversi numerik, missing tidak menjadi teks `"nan"`, jumlah baris tidak di-hardcode, sumber tidak berubah.
- **Pseudocode:** `validate_path -> inspect_xlsx_headers -> validate_sheet_and_headers -> read_with_explicit_na_policy -> preserve_id_as_string -> validate_nonempty -> return_frame_and_hash`.
- **Test positif/negatif:** workbook fixture valid; path hilang, format salah, duplicate header, missing column, empty sheet.
- **Depends on:** schema dan openpyxl/Pandas. Menjadi prasyarat semua tahap lain.
- **Verifikasi manual:** bila sumber berbeda dari schema/versi yang disetujui, jangan menebak alias.

### Step 02 — Data Understanding

- **Fungsi:** `classify_columns`
- **File usulan:** `app/preprocessing/understanding.py`
- **Input:** DataFrame ter-load, schema, dictionary.
- **Algoritma:** cocokkan nama asli secara exact dengan canonical snake_case; laporkan tipe aktual; klasifikasikan identifier, numerik diskrit, numerik pengukuran, kategorikal, klinis majemuk, temporal, atau target; lampirkan satuan, nullable, domain, dan status keputusan.
- **Return:** schema report dan mapping nama asli -> nama canonical.
- **Error:** kolom tidak dikenal/required hilang atau dictionary tidak valid.
- **Acceptance:** semua 21 kolom dijelaskan; domain yang belum ada bukti ditandai pending, tidak ditebak.
- **Pseudocode:** `for source_column in schema: resolve_exact_mapping -> classify_type -> attach_unit_nullable_domain_and_rule -> mark_unverified_items_pending`.
- **Tests:** schema lengkap; schema dengan kolom hilang/ekstra; tipe yang tidak cocok.
- **Depends on:** Step 01.
- **Verifikasi manual:** definisi, unit, nullable, allowed values, dan aturan klinis yang belum dikonfirmasi.

### Step 03 — Data Profiling

- **Fungsi:** `profile_dataset`
- **File usulan:** `app/preprocessing/profiling.py`
- **Input:** DataFrame sumber, schema.
- **Algoritma:** tidak mengubah DataFrame; konversi numerik dilakukan hanya pada representasi sementara yang tervalidasi. Catat conversion error; statistik dihitung hanya dari nilai numerik valid.
- **Rumus:** per kolom `missing_rate = M/N x 100%`; overall missing rate = total missing / `(N x C)`; `completeness = (N x C - M)/(N x C) x 100%`; duplicate row rate dan duplicate ID rate masing-masing memakai jumlah pengulangan setelah kemunculan pertama dibagi N; mean `Σxi/n`; median nilai tengah; SD sampel `sqrt(Σ(xi-mean)^2/(n-1))`; Q1/Q3 memakai interpolasi linear.
- **Output:** row/column counts, missing count/rate per kolom, completeness, duplicate rows/IDs/rates, unique counts, kategori/frekuensi, min/max/mean/median/SD/Q1/Q3, conversion errors.
- **Kondisi khusus:** jika tidak ada nilai numerik valid, metrik numerik dan IQR diberi status `not computable`; jika satu nilai valid, mean/median/min/max dapat tersedia, sedangkan SD sampel tidak tersedia (`n<2`). Kuartil dihitung hanya bila ada nilai valid dan harus disertai jumlah n.
- **Acceptance:** hasil profiling read-only; baseline regression test N=1030, C=21, M=644; baseline bukan batas runtime.
- **Pseudocode:** `copy_source_for_numeric_views -> count_missing_duplicates_uniques -> validate_numeric_casts_and_record_errors -> compute_stats_when_n_sufficient -> emit_aggregate_report_without_mutation`.
- **Tests:** angka baseline; missing formula; conversion error; kolom kosong numerik; n=1; DataFrame tidak berubah.
- **Depends on:** Step 01–02.
- **Verifikasi manual:** conversion error dan statistik yang tidak dapat dihitung.

### Step 04 — Data Integration Verification

- **Fungsi:** `verify_integrity`
- **File usulan:** `app/preprocessing/integrity.py`
- **Input:** DataFrame dan schema.
- **Algoritma:** verifikasi ID completeness/uniqueness, duplicate row/ID, kolom/sheet/ukuran struktur dan kelengkapan kabupaten-kecamatan; tidak melakukan join, merge, concat, atau menambahkan asal.
- **Return:** integrity summary dan issue flags agregat.
- **Acceptance:** baseline 1.030 ID terisi/unik, duplicate rows=0, duplicate IDs=0; laporan tidak mengklaim integrasi sumber asli terbukti.
- **Pseudocode:** `check_schema -> count_id_missing_and_duplicates -> count_duplicate_rows -> summarize_location_completeness -> emit_integrity_flags_without_joining`.
- **Tests:** ID kosong; ID duplikat nilai sama/berbeda; duplicate rows; wilayah kosong.
- **Depends on:** Step 01–03.
- **Verifikasi manual:** konsistensi kabupaten-kecamatan harus memakai referensi wilayah sah; asal rumah sakit tidak dapat diturunkan dari kabupaten.

### Step 05 — Data Cleaning

- **Fungsi:** `clean_representations`
- **File usulan:** `app/preprocessing/cleaning.py`
- **Input:** DataFrame salinan, schema, daftar placeholder yang disetujui.
- **Algoritma:** trim whitespace untuk string; string kosong/whitespace menjadi missing; placeholder TD titik (`.`) menjadi NULL; pertahankan missing klinis; pertahankan konflik ID dan baris kecuali penghapusan eksplisit kelak disetujui.
- **Return:** DataFrame candidate dan cleaning audit agregat.
- **Audit:** catat aturan, kolom, hitungan perubahan, versi; jangan simpan nilai atau ID individu pada log publik.
- **Acceptance:** baseline baris tetap 1.030; satu placeholder TD dinormalisasi menjadi NULL; missing 21 atribut menjadi 645 setelah perubahan itu; tidak ada imputasi.
- **Pseudocode:** `copy_frame -> apply_approved_trim_and_empty_rules -> normalize_only_approved_placeholders -> record_rule_counts -> retain_rows_and_clinical_nulls`.
- **Tests:** trim/empty string; titik TD; missing; duplicate ID conflict; pastikan tiada baris dihapus.
- **Depends on:** Step 02–04.
- **Verifikasi manual:** placeholder selain yang telah disetujui.

### Step 06 — Data Standardization

- **Fungsi:** `standardize_categories`
- **File usulan:** `app/preprocessing/standardization.py`
- **Input:** DataFrame, dictionary kategori versi.
- **Algoritma:** exact dictionary mapping; simpan nama/nilai sumber pada audit yang aksesnya terbatas; unknown category dilaporkan.
- **Aturan disetujui:** `Sumur -> Air sumur`; `PDAM -> Air PDAM`; `Air sumur terlindungi` tetap kategori berbeda.
- **Pending:** `Ya -> Sudah`, `Tidak -> Belum` untuk imunisasi menunggu konfirmasi makna pertanyaan asli. Pemetaan lokasi hanya dari referensi resmi yang disetujui; tidak ada fuzzy matching.
- **Return:** DataFrame terstandar, mapping summary dan unknown category flags.
- **Acceptance:** jumlah baris konstan; mapping hanya atas daftar yang disetujui; unknown tidak dipaksa.
- **Pseudocode:** `for each configured category: exact_lookup -> replace_only_approved_values -> flag_unrecognized_values -> preserve_original_trace`.
- **Tests:** mapping exact, label tidak berubah, kategori unknown, mapping pending.
- **Depends on:** Step 05 dan dictionary.
- **Verifikasi manual:** kategori/mapping yang belum disetujui dan lokasi.

### Step 07 — Outlier & Invalid Value Handling

- **Fungsi:** `flag_outliers_and_invalid_values`
- **File usulan:** `app/preprocessing/outlier_handling.py`
- **Input:** DataFrame transformed numeric view dan domain schema.
- **Rumus:** `IQR=Q3-Q1`; `lower=Q1-1.5*IQR`; `upper=Q3+1.5*IQR`; flag jika `x<lower` atau `x>upper`. Missing dikecualikan. Kuartil linear.
- **IQR=0:** bila semua nilai sama, tidak ada outlier. Bila IQR=0 tetapi nilai bervariasi, catat distribusi khusus untuk review; jangan menetapkan flag outlier secara otomatis. Bila tidak ada angka valid, laporkan IQR tidak dapat dihitung.
- **Domain awal:** umur integer nonnegatif (usia 60 bulan WARNING menunggu konfirmasi); BB/TB/RR positif; frekuensi tidak negatif; SpO2 0–100; TD dua komponen numerik; suhu/unit/kewajaran dan batas klinis menunggu konfirmasi.
- **Return:** flags/issue table terpisah dari dataset utama dan ringkasan agregat.
- **Acceptance:** tidak menghapus atau mengganti nilai; flags tidak menjadi kolom permanen; laporan publik tanpa ID.
- **Pseudocode:** `numeric_view -> exclude_missing -> compute_linear_quartiles_if_possible -> handle_iqr_zero_rule -> evaluate_domain_rules -> return_separate_flags`.
- **Tests:** nilai outlier; domain invalid; all-same IQR=0; varied IQR=0; no numeric values; missing excluded.
- **Depends on:** Step 02–06.
- **Verifikasi manual:** statistical outlier, usia 60, suhu, RR, TD, unit dan konteks klinis.

### Step 08 — Data Transformation

- **Fungsi:** `transform_to_canonical_schema`
- **File usulan:** `app/preprocessing/transformation.py`
- **Input:** DataFrame kandidat, schema dan keputusan mapping.
- **Algoritma:** rename kolom dengan mapping exact; ID string; umur/frekuensi integer nullable; BB/TB/Suhu/SpO2 numerik nullable; RR integer nullable hanya jika nilai sumber valid bulat; kategori dan TD string; conversion errors dicatat, bukan dipaksa diam-diam menjadi NULL.
- **Tanggal:** parse tanggal lengkap sesuai format `dd/mm/yyyy`; nama bulan Indonesia menghasilkan hanya bulan; tanggal kosong memberi NULL untuk `tanggal_lengkap`, `tahun`, `bulan` dan `presisi_waktu='Tidak diketahui'`; jangan membuat hari/tahun.
- **Target:** pertahankan label asli `status_diare_label`; tambahkan `status_diare` dengan Diare=1 dan Tidak Diare=0. Label tidak dikenal adalah conversion/validation issue, tidak dipaksa menjadi 0.
- **Lima atribut tambahan:** `tanggal_lengkap`, `tahun`, `bulan`, `presisi_waktu`, `status_diare`. Output schema tepat 26 kolom (21 atribut utama canonical + 5 tambahan).
- **Return:** DataFrame canonical dan conversion issue summary.
- **Acceptance:** header canonical snake_case; 26 kolom; label target asli terpelihara; tidak ada tanggal rekaan; error konversi wajib tidak disembunyikan.
- **Pseudocode:** `rename_by_exact_dictionary -> cast_with_error_capture -> parse_only_supported_date_precision -> map_known_target_labels -> assert_26_column_schema`.
- **Tests:** type cast valid/error; tanggal lengkap; bulan saja; missing/invalid date; unknown target; exact output schema.
- **Depends on:** Step 01–07.
- **Verifikasi manual:** domain/tipe yang masih pending di dictionary.
- **Larangan:** scaling, SMOTE, feature selection, encoding berbasis fitting ke seluruh dataset.

### Step 09 — Data Validation

- **Fungsi:** `validate_output`
- **File usulan:** `app/preprocessing/validation.py`
- **Input:** DataFrame 26 kolom, source profile, conversion issues, integrity/standardization/outlier flags.
- **Algoritma:** cek schema/tipe, ID dan target wajib, domain wajib, missing, konflik dan konsistensi. Bandingkan before/after hanya pada 21 atribut utama yang sama.
- **Metrik:** validity rate = nilai valid / nilai yang diperiksa; retention rate = baris akhir / baris awal; completeness memakai 21 atribut utama yang sama. Denominator dan n valid harus disertakan; metrik tanpa denominator valid berstatus not computable.
- **FAIL:** schema mismatch; ID kosong/duplikat belum terselesaikan; target kosong/tidak dikenal; invalid value pada atribut wajib belum terselesaikan; conversion error yang melanggar schema wajib; round-trip mismatch.
- **WARNING:** statistical outlier; usia 60 bulan; lokasi belum diverifikasi; aturan klinis belum pasti; mapping kategori pending.
- **PASS:** semua aturan wajib lolos dan tidak ada WARNING yang belum ditinjau. Bila semua aturan wajib lolos tetapi masih ada WARNING, gate adalah `WARNING`.
- **Missing klinis yang diperbolehkan bukan FAIL.**
- **Return:** gate `PASS`/`WARNING`/`FAIL`, before-after aggregate, issue flags.
- **Acceptance:** FAIL memblokir ekspor final; WARNING ditampilkan untuk review; tidak mengklaim validitas klinis berdasarkan pemeriksaan teknis.
- **Provenance V1:** eligibility ekspor memerlukan profil sumber dan bukti laporan Step 04–08 yang terkait dengan canonical DataFrame. Metadata baseline flat tetap diterima untuk validasi diagnostik dengan eligibility false. Bukti upstream dan binding laporan berlaku dalam proses Python yang sama.
- **Pseudocode:** `check_schema_and_required_constraints -> compare_21_primary_columns_before_after -> compute_denominated_quality_metrics -> assign_FAIL_WARNING_or_PASS -> return_report`.
- **Tests:** masing-masing severity; schema mismatch; target unknown; missing klinis; completeness denominator; before-after comparison.
- **Depends on:** Step 01–08.
- **Verifikasi manual:** semua WARNING serta aturan klinis pending.

### Step 10 — Data Export

- **Fungsi:** `export_versioned_dataset`
- **File usulan:** `app/preprocessing/exporter.py`
- **Input:** DataFrame canonical tervalidasi, validation result, source hash, config/version metadata.
- **Algoritma:** jika gate FAIL, hentikan sebelum ekspor final. Untuk WARNING, hasil boleh dibuat sebagai candidate lokal tetapi tidak dipublikasikan sebagai dataset final sebelum review. Tentukan versi bebas konflik; tulis CSV dan Excel ke `data/processed/`; baca ulang dengan dtype schema; bandingkan schema, N, kolom, ID, nilai, tipe, missing; jika mismatch, tandai gagal dan jangan publikasikan sebagai final.
- **Artefak lokasi:** data bersih `data/processed/`; manifest/log agregat `data/metadata/`; laporan kualitas agregat `docs/laporan-kualitas-data/`.
- **Nama versi usulan:** `dataset_diare_balita_clean_v<versi>.csv` dan `dataset_diare_balita_clean_v<versi>.xlsx`; manifest `preprocessing_manifest_v<versi>.json`.
- **Manifest:** source SHA-256, versi konfigurasi, versi kode, timestamp, row/column count, kualitas agregat dan hasil round-trip.
- **Publikasi V1:** CSV dan XLSX dilengkapi audit agregat CSV, quality report JSON, dan manifest JSON. Candidate memakai suffix `_candidate_v<versi>` pada kelima nama. Manifest berisi checksum empat artefak lain dan diterbitkan terakhir. Root produksi mengikuti lokasi repository dengan tiga direktori tujuan tetap. Reservasi versi dan hard link no-clobber mencegah overwrite. Kebijakan serialisasi, binding, rollback, dan hasil verifikasi dicatat di [laporan Phase 3.10](PHASE_3_10_DATA_EXPORT_REPORT.md).
- **Acceptance:** tidak overwrite raw atau file anggota lain; kedua format lolos round-trip; tidak ada publikasi final jika gate FAIL, WARNING belum ditinjau, atau mismatch.
- **Pseudocode:** `if FAIL: stop -> choose_nonconflicting_version -> write_local_csv_and_xlsx -> read_back_by_schema -> compare_all_round_trip_invariants -> write_aggregate_manifest_and_report`.
- **Tests:** ekspor CSV/Excel; konflik nama versi; output tidak dapat ditulis; round-trip schema/value/type/missing/ID mismatch.
- **Depends on:** Step 09.
- **Verifikasi manual:** WARNING harus ditinjau sebelum menyatakan hasil final.
- **Larangan:** database dan warehouse.

## 6. Orkestrasi

- **Fungsi:** `run_preprocessing`
- **File usulan:** `app/preprocessing/pipeline.py`
- **Input:** path workbook, versi schema/dictionary, output version policy.
- **Pseudocode:** load -> understand -> profile -> integrity -> cleaning -> standardization -> outlier flags -> transformation -> validation -> export.
- **Return:** run summary dan path artefak lokal; tidak mengembalikan/menulis baris pasien ke log.
- **Error handling:** kegagalan loading/schema/validasi FAIL menghentikan proses; error ditampilkan eksplisit; tidak ada fallback yang tampak sukses.
- **Acceptance:** tahapan berurutan dan hanya satu implementasi tiap algoritma; notebook menggunakan fungsi paket yang sama.

## 7. Unit Test Strategy

Gunakan `unittest` bawaan Python dan fixture sintetis/nonpasien. Usulan lokasi `app/preprocessing/tests/` masih subfolder baru dan memerlukan persetujuan sebelum dibuat. Jangan membuat folder test di root atau pada fase spesifikasi ini.

Kasus minimum: file hilang; format bukan XLSX; sheet/kolom hilang; duplicate header; data kosong; duplicate row; duplicate ID conflict; missing; placeholder TD; kategori unknown; numeric conversion error; outlier; domain invalid; IQR nol homogen/bervariasi; data numerik kosong; tanggal lengkap/bulan saja/tidak valid; target unknown; validation FAIL; export failure; round-trip mismatch.

Tidak ada klaim bahwa test pipeline lulus; pipeline belum dibuat.

## 8. Risiko dan Keputusan Klinis Pending

- Batas umur populasi dan perlakuan usia tepat 60 bulan.
- Definisi klinis status diare akut.
- Satuan dan batas kewajaran suhu serta RR.
- Interpretasi rentang domain klinis TD, BB, TB, SpO2.
- Mapping imunisasi `Ya/Tidak` ke `Sudah/Belum`.
- Pemetaan kabupaten-kecamatan berdasarkan sumber sah.
- Aturan khusus IQR=0 dengan variasi perlu dilaporkan untuk pemeriksaan, bukan menghapus nilai.
- Persetujuan pembuatan subfolder baru `app/preprocessing/` menurut panduan struktur dosen.

Tidak ada keputusan klinis baru yang dibuat oleh spesifikasi ini.
