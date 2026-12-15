# Phase 3.10 — Data Export & Round-Trip Verification

**Penanggung jawab** Paulus

**Status** Implementasi dan verifikasi selesai. Menunggu independent review sebelum Phase 4.

## 1. Objective

Publikasikan CSV, XLSX, dan tiga artefak agregat berversi setelah quality gate dan kedua round-trip lolos.

## 2. Handover & recovery baseline

Commit WIP 734d51e berisi exporter empat artefak dan quality gate Phase 3.9. Recovery sintetis memverifikasi 346/346 unit test, termasuk 44 test validasi. Angka 342 unit test dan 22 assertion workbook resmi pada laporan Phase 3.9 adalah hasil historis.

## 3. Recovery findings

Inferensi tipe merusak leading-zero ID. XLSX dapat mengubah presisi angka dan menginterpretasikan teks sebagai formula atau error. Indeks Pandas memicu false mismatch. Staging JSON tertinggal, path arbitrary diterima, dan HMAC hanya mencakup sebagian laporan. Audit CSV dan suite khusus exporter belum tersedia.

## 4. Mandatory preflight verification

Preflight sebelum perubahan lulus 346/346. Verifikasi tambahan menguji tanggal sumber exact, selisih hari dan nanodetik, presisi waktu kosong, batas datetime64[ns], schema ambigu, count baseline kontradiktif, retensi, dan metrik ID. Validator memblokir bukti upstream yang tidak lengkap, berubah, atau berasal dari data berbeda. Statistik outlier, umur 60 bulan, lokasi, imunisasi, RR, dan keputusan klinis tetap dipertahankan. Wilayah opsional yang seluruhnya kosong tetap menghasilkan WARNING. Metadata flat terdahulu bisa digunakan untuk diagnosis kualitas dengan eligibility ekspor false.

## 5. Corrections implemented

Canonical reader merekonstruksi dtype sejak awal. XLSX memaksa sel teks dan memakai tanggal ISO. Ekspor membandingkan data secara positional, menolak perubahan presisi, mengikat seluruh laporan, memvalidasi root, dan menerbitkan lima artefak dengan reservasi dan rollback.

## 6. Files created or modified

- Dibuat `tests/test_exporter.py`, laporan ini, dan tiga contoh artefak agregat sintetis.
- `exporter.py` menyelesaikan serialisasi, verifikasi, audit, manifest, dan publikasi. `__init__.py` mengekspos API dan exception.
- `validation.py` memperkuat preflight dan HMAC. `tests/test_validation.py` memverifikasi perubahan.
- `profiling.py`, `integrity.py`, `cleaning.py`, `standardization.py`, `outlier_handling.py`, dan `transformation.py` menyediakan bukti keterkaitan data serta laporan. Cleaning mencatat jumlah baris lengkap pada input.
- `PROGRESS.md`, `CHANGELOG.md`, `TEST_REPORT.md`, dan `PREPROCESSING_SPEC.md` mencatat hasil dan kontrak.

## 7. Function contract

`export_versioned_dataset(dataframe, validation_result, version, output_paths, source_hash, config_version, code_version)` mengembalikan status, klasifikasi, eligibility, hasil round-trip, path, hash, dan metadata manifest. Argumen `schema` opsional mempertahankan kompatibilitas WIP jika cocok dengan schema proyek. Kegagalan menghasilkan turunan `ExportError`. Hasil sukses memiliki daftar `export_errors` kosong. Caller memasok source hash, config version, dan code version.

## 8. Quality gate enforcement

Dengan provenance terverifikasi, PASS memberi eligibility final, WARNING memberi eligibility candidate lokal, dan FAIL memblokir publikasi. Tes final memakai fixture terisolasi yang mensimulasikan aturan klinis yang telah ditinjau. Regresi integrasi sintetis dan workbook resmi memakai aturan resmi, sehingga keputusan pending tetap menghasilkan WARNING.

## 9. CSV serialization policy

UTF-8 dengan header 26 kolom, urutan observasi asli, dan tanpa indeks. Canonical reader membaca field sebagai teks terlebih dahulu. ISO YYYY-MM-DD hanya untuk tanggal lengkap turunan. Tanggal sumber tetap teks. Teks potensial formula, termasuk prefix =, +, -, @ dan variasi fullwidth, menghasilkan exception terkontrol sebelum publikasi. Nilai canonical dipertahankan. Aplikasi spreadsheet dapat menginferensikan tipe saat membuka CSV. Gunakan canonical reader untuk round-trip.

## 10. XLSX serialization policy

OpenPyXL menyimpan string sebagai sel teks, termasuk leading-zero ID, formula-like literal, dan #N/A. Kebijakan CSV tetap dapat memblokir satu set lengkap. Angka tetap disimpan sebagai sel numerik. Tanggal lengkap memakai sel tanggal ISO, termasuk tanggal sebelum epoch Excel.

## 11. Numeric precision limitations

CSV nullable integer diparse langsung sebagai integer. Float64 finite harus cocok persis sebagai binary64, termasuk tanda nol. XLSX memakai kebijakan identik pada read-back OpenPyXL. Sebagian integer besar atau float berpresisi tinggi memicu kegagalan terkontrol. Mengedit atau menyimpan ulang file di aplikasi spreadsheet tunduk pada batas numerik aplikasi tersebut.

## 12. Missing value representation

CSV memakai sentinel `\N`. String literal yang dimulai backslash mendapat satu backslash escape dan dikembalikan secara lossless oleh canonical reader. Literal nan, None, dan #N/A dipertahankan. XLSX memakai sel kosong untuk missing.

## 13. Round-trip verification

Kedua reader canonical memeriksa struktur, urutan kolom, jumlah baris, tipe nullable, urutan ID, pola missing per sel, serta semua nilai primer dan derived. Kesetaraan nilai mempertahankan hasil cek target dan temporal yang sudah ditandatangani validator. Indeks diabaikan pada salinan pembanding.

## 14. Validation binding

HMAC same-process mencakup fingerprint DataFrame, schema terurut, dtype, urutan observasi, rule version, gate, eligibility, dan seluruh laporan validasi. Bukti upstream mengikat laporan dan internal issue tables ke data yang diperiksa. Setelah restart, jalankan ulang tahapan yang menghasilkan bukti dan validasi. Mekanisme ini menjaga integritas workflow internal di dalam proses Python tepercaya.

## 15. Output path safety

Root produksi berasal dari lokasi paket di repository. Hanya `data/processed/`, `data/metadata/`, dan `docs/laporan-kualitas-data/` yang disetujui. Path traversal, raw, protected folders, dan symlink atau junction pada direktori tujuan ditolak. Test harness menetapkan root sementara yang terisolasi.

## 16. Version and concurrency policy

Reservasi eksklusif berlaku untuk satu versi bagi candidate maupun final. Versi yang sudah memiliki artefak ditolak. Seluruh nama candidate memakai `_candidate_v<versi>`. Hard link no-clobber melindungi artefak existing jika konflik muncul setelah precheck.

## 17. Transactional publication

Set disiapkan di staging. Setelah baca ulang dan hash berhasil, empat artefak dipublikasikan dan manifest completion menyusul terakhir. Pembaca memakai manifest sebagai penanda satu set lengkap. Publikasi memerlukan filesystem dengan hard link pada volume yang sama. Penghentian proses secara paksa dapat meninggalkan reservasi atau file parsial. Set tanpa manifest completion memerlukan pemeriksaan sebelum digunakan.

## 18. Staging cleanup

Cleanup dijalankan saat berhasil dan pada kegagalan yang ditangani. Rollback memeriksa identitas file untuk membatasi penghapusan pada artefak milik run. Kegagalan cleanup dilaporkan sebagai `ExportCleanupError`.

## 19. Artifact structure

`data/processed/` menerima CSV dan XLSX. `data/metadata/` menerima manifest JSON dan audit CSV. `docs/laporan-kualitas-data/` menerima quality report JSON. Audit berisi hasil check validasi dan issue upstream per stage, tipe, severity, dan status review. Count dengan satuan berbeda berada pada baris terpisah.

## 20. Manifest and checksums

Manifest mencatat schema terurut dan dtype, jumlah baris dan kolom, missing primer, derived dan total, versi rule/config/dictionary/code, source SHA-256, retention, pending decisions, round-trip per format, eligibility, serta nama artefak. Keempat artefak selain manifest memiliki SHA-256. Timestamp dicatat dalam UTC. Quality report juga menyimpan hash CSV, XLSX, dan audit.

## 21. Privacy protection

Workbook resmi diproses secara lokal dan read-only. Artefak resmi dibuat di direktori sementara pengguna dan dibersihkan setelah verifikasi. Manifest, audit, dan quality report memuat metrik agregat dan metadata. Repository sudah melacak dataset pada data/raw, data/sample, dan data/processed sebelum fase ini. Status tersebut perlu ditinjau oleh pemilik repository. File dan riwayat Git tersebut tidak diubah.

## 22. Unit test results

Lihat [TEST_REPORT.md](TEST_REPORT.md) untuk jumlah per modul, durasi, dan environment. Suite aktual memuat 377 test dengan 377 PASS, 0 FAIL, dan 0 skipped, termasuk 25 test exporter dan 50 test validator. Tes mencakup versi concurrent, junction atau symlink Windows, staging, rollback, binding setelah restart, checksum, dan immutability.

## 23. Official workbook regression

Regresi lokal dari loader sampai exporter menghasilkan 27/27 assertion baseline PASS. Shape mentah 1.030 × 21 dan canonical 1.030 × 26. Missing raw 644, primer 645, derived 605, dan total 1.250. ID unik 1.030 dan duplikat 0. Standardisasi mengubah 73 sel. Step 07 mendeteksi 252 sel outlier pada 235 observasi dan 237 observasi dengan isu gabungan, termasuk tiga warning umur 60. Mapping imunisasi pending pada 121 observasi. Error konversi dan pelanggaran domain teknis masing-masing 0. Retensi 100%.

Target Diare dan Tidak Diare berjumlah 873 dan 157. Presisi waktu lengkap, bulan saja, dan tidak diketahui berjumlah 788, 121, dan 121. Missing derived untuk tanggal lengkap, tahun, bulan, presisi waktu, dan target berturut-turut 242, 242, 121, 0, dan 0.

Gate WARNING memberi candidate eligible true dan final eligible false. CSV dan XLSX lulus. Lima artefak candidate lengkap, manifest cocok, dan keempat checksum terverifikasi. Source SHA-256 sebelum dan sesudah adalah `e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9`. DataFrame canonical dan laporan validasi identik setelah ekspor. Staging, reservasi, dan seluruh artefak data resmi dibersihkan.

## 24. Known limitations

Excel membatasi presisi numerik. CSV memerlukan canonical reader untuk hasil yang konsisten. Bukti workflow kedaluwarsa saat proses Python berhenti. Publikasi bergantung pada hard link dan izin filesystem. Keputusan klinis dan verifikasi lokasi tetap pending.

## 25. Acceptance criteria

- PASS untuk preflight, schema, tanggal, ID, missing mask, tipe, quality gate, dan penolakan laporan yang dimodifikasi.
- PASS untuk kedua round-trip, lima artefak, audit agregat, manifest, checksum, output path, reservasi, rollback, dan cleanup.
- PASS untuk suite unit, regresi resmi lokal, immutability sumber dan input, serta privasi artefak agregat.

## 26. Scope confirmation

Perubahan terbatas pada paket dan dokumentasi preprocessing. ETL, warehouse, model, paper, frontend, backend, dependensi, pipeline, commit, dan push di luar fase ini.

## 27. Readiness for Phase 4

Phase 3.10 siap untuk independent review Paulus dan ChatGPT. Contoh yang dapat dibagikan berupa [manifest sintetis](examples/preprocessing_manifest_candidate_vsynthetic-review.json), [audit sintetis](examples/preprocessing_audit_candidate_vsynthetic-review.csv), dan [quality report sintetis](examples/data_quality_report_candidate_vsynthetic-review.json). Phase 4 menunggu persetujuan Paulus.
