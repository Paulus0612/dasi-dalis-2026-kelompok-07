# Preprocessing Progress

**Penanggung jawab:** Paulus  
**Fase terakhir selesai:** Phase 3.10 — Data Export & Round-Trip Verification

## Selesai

- Phase 3.1 Data Loading lulus 29 unit test.
- Koreksi loader untuk formula/Excel error dan SourceChangedDuringLoadError lulus.
- Phase 3.2 Data Understanding lulus; minor correction menambah validasi schema/dictionary dan mapping.
- Schema menjadi versi `1.2.0`; category dictionary menjadi `1.1.0`.
- Phase 3.3 `profile_dataset` dibuat sebagai read-only profiling dengan:
  - overview dataset;
  - missing dan completeness;
  - duplicate/uniqueness;
  - statistik delapan kolom numerik;
  - frekuensi kategori;
  - conversion issues;
  - JSON-safe aggregate output.
- Unit test Phase 3.1–3.3 sebelum integrity: 86 PASS, 0 FAIL.
- Regression workbook resmi `load -> understand -> profile` pada Phase 3.3: 62/62 PASS.
- DataFrame identik, SHA-256 sesuai referensi, dan tidak berubah.
- Minor correction Phase 3.4: loader schema metadata 1.2.0, profil presisi, category semantics, dan understanding strict validation lulus.
- Phase 3.4 integrity lulus: 29 test integrity; total suite 119 PASS.
- Regression resmi empat tahap: 24/24 PASS.
- Minor correction Phase 3.5 lulus untuk geographic, duplicate conflict, trim collision, RR, dan category profiling.
- Phase 3.5 cleaning lulus: 30 test cleaning; total suite 160 PASS.
- Regression lima tahap: 30/30 PASS.
- Workbook resmi tetap 1030×21; missing menjadi 645 setelah satu placeholder TD menjadi NULL.
- Minor correction Phase 3.6 lulus: cleaning whitespace, unresolved missing, dictionary coverage, dan strict target mapping.
- Phase 3.6 standardization lulus: 32 test standardization; total suite 198 PASS.
- Regression resmi enam tahap: 31/31 PASS.
- 73 sel Sumber Air berubah: 52 Sumur dan 21 PDAM.
- Sumber Air berkurang dari 7 menjadi 5 kategori; pending imunisasi 121 observasi tetap tidak diterapkan.
- Koreksi minor sebelum Phase 3.7: actual distinct category, uncatalogued Kecamatan, validasi dictionary lengkap, mapping rate, status referensi geografis, serta missing ID/target pada cleaning.
- Regression Phase 3.1–3.6 setelah koreksi: lulus; missing 644 sebelum cleaning dan 645 setelah satu placeholder TD dinormalisasi.
- Phase 3.7 `flag_outliers_and_invalid_values` menerapkan flagging-only; tidak menghapus, mengubah, mengimputasi, membulatkan, atau menambahkan kolom ke DataFrame utama.
- IQR linear menggunakan delapan atribut numerik; domain validation teknis terpisah dari statistical outlier flags.
- Koreksi pra-Phase 3.8 menambah pengamanan overflow IQR, toleransi floating-point skala kecil, dan validasi kategori kosong/pending target.
- Unit test Phase 3.1–3.7 setelah koreksi: 264 PASS, 0 FAIL (loader 29, understanding 37, profiling 33, integrity 36, cleaning 37, standardization 42, outlier 50).
- Regression resmi Phase 3.1–3.7 setelah koreksi: 28/28 PASS; 252 statistical outlier cells pada 235 observasi unik, dan 237 observasi dengan gabungan seluruh row-level issues.
- Regression: 3 umur tepat 60 bulan menjadi warning; domain violations dan numeric conversion errors = 0; format TD valid 908, missing 122.
- SHA-256 workbook resmi cocok dan tidak berubah; data retention 100%; quality status `WARNING` (bukan PASS) karena outlier statistik dan keputusan klinis masih pending.
- Phase 3.8 `transform_to_canonical_schema` menghasilkan 26 kolom canonical dengan nullable dtypes; tanggal penuh/bulan saja/missing ditangani tanpa merekayasa presisi.
- Mapping target deterministik mempertahankan label sumber; masalah konversi dicatat tanpa nilai sumber atau ID.
- Unit test lengkap Phase 3.1–3.8: 287 PASS, 0 FAIL; regression resmi Phase 3.1–3.8: 19/19 PASS.
- Regression Phase 3.8: 788 tanggal lengkap, 121 bulan saja, 121 tidak diketahui; target `Diare` 873 dan `Tidak Diare` 157; 0 conversion issues.
- Canonical names tetap persis mengikuti schema dan Data Dictionary yang tersedia; tidak ada keputusan rename tambahan yang diasumsikan.
- Koreksi Phase 3.8 untuk bulan exact, pd.NaT, native datetime, out-of-bounds date, RR exact, semantic/dtype consistency, dan transformation audit selesai.
- Unit test lengkap Phase 3.1–3.9 setelah final review corrections: 342 PASS, 0 FAIL.
- Regression resmi Phase 3.1–3.9: 22 PASS, 0 FAIL.
- Final review corrections: tanggal diuji pada batas datetime aktual; unknown target memakai bucket agregat; issue baris dipisahkan dari laporan publik; missing target/blank ID dan upstream unresolved FAIL memblokir; RR precision-loss dan dtype candidate diperbaiki.
- Quality gate resmi adalah `WARNING`; candidate export eligible `true`; final export eligible `false`.
- Primary missing resmi 645; derived missing 605; overall missing 1250; retention 100%.
- Phase 3.10 memublikasikan CSV, XLSX, manifest, audit CSV, dan quality report setelah round-trip lulus.
- Unit test aktual Phase 3.1–3.10 lulus 377/377. Regresi workbook resmi lokal lulus 27/27 metrik baseline dengan gate WARNING, dua round-trip PASS, dan empat checksum artefak valid.
- Workbook resmi, DataFrame canonical, dan laporan validasi tetap identik setelah ekspor. Artefak resmi sementara telah dibersihkan.

## Sedang Dikerjakan

- Menunggu independent review Phase 3.10.

## Belum Dikerjakan

- Phase 4 Pipeline Integration & Final Testing, standalone interface, serta integrasi API/database/dashboard.
- EDA penelitian, feature engineering lanjutan, modeling, ETL Warehouse, database, API, atau dashboard.

## Batasan dan Keputusan Pending

- Formula, Excel error, dan perubahan sumber ditolak/dilaporkan pada tahap loading.
- Mapping imunisasi dan aturan klinis belum disetujui.
- Profiling tidak menghitung outlier flags atau hubungan faktor risiko.
- Category unknown/free text dipagari sebagai `__UNLISTED_CATEGORY__`; tidak mencetak nilai ID.

## Status

**Phase 3.10 selesai untuk independent review.** Phase 4 menunggu persetujuan Paulus.
