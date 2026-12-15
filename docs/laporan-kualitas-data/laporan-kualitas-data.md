# Laporan Kualitas Data

## Ringkasan

Laporan ini merangkum hasil profiling dan integrity workbook resmi serta audit preprocessing yang tersedia. Dataset berisi 1.030 observasi × 21 kolom. Pemeriksaan dilakukan secara teknis; hasilnya bukan validasi klinis.

`data/processed/ringkasan_preprocessing.json` tidak tersedia di repository. Karena itu, angka before/after di bawah dirujuk dari laporan regression preprocessing tahap 3.3–3.6. Artefak `etl/reports/laporan_kualitas.json` mencatat hasil untuk `dataset_diare_balita_final_clean.csv`, tetapi bukan file ringkasan yang disebut di atas. Selain itu, `etl/validate.py` dan `etl/config/config.yaml` yang ada saat ini masih mengharapkan file, sheet, dan schema lama (19 kolom), sehingga tidak dapat digunakan untuk mereproduksi laporan bagi workbook final 21 kolom tanpa perubahan. Laporan ini tidak mengklaim bahwa artefak JSON yang ada dihasilkan oleh versi skrip saat ini.

## Kelengkapan

Baseline sebelum cleaning dan hasil setelah cleaning:

| Metrik | Sebelum preprocessing | Sesudah cleaning |
|---|---:|---:|
| Baris | 1.030 | 1.030 |
| Kolom | 21 | 21 |
| Total sel | 21.630 | 21.630 |
| Sel terisi | 20.986 | 20.985 |
| Sel kosong | 644 | 645 |
| Kelengkapan sel | 97,0227% | 97,0180% |
| Baris lengkap | 762 | 761 |
| Baris dengan nilai kosong | 268 | 269 |

Perubahan satu sel kosong berasal dari placeholder `.` pada `TD` yang dikonversi menjadi missing sesuai aturan cleaning; tidak ada imputasi. Pembacaan pandas langsung atas workbook final menghitung 644 nilai `NaN`: 26 pada `Kabupaten`, 13 pada `Kecamatan`, serta masing-masing 121 pada `Tgl Diagnosa`, `TD`, `RR`, `Suhu`, dan `SpO2`. Titik placeholder `TD` belum dihitung sebagai missing oleh pembacaan workbook tersebut.

## Validitas

| Pemeriksaan | Sebelum preprocessing | Sesudah preprocessing / hasil validasi yang tersedia |
|---|---|---|
| Struktur | 21 observasi atribut cocok dengan schema resmi; 1.030 × 21. | Schema laporan ETL: 21 kolom wajib, 21 aktual, tidak ada kolom hilang/tambahan; status sesuai. |
| Numerik | Delapan atribut numerik diprofilkan; profiling bukan penilaian batas klinis. | Laporan ETL mencatat 0 nilai non-numerik dan 0 nilai negatif pada atribut numerik yang diperiksa. |
| Kategori | Kategori sumber diprofilkan; 37 nilai kecamatan distinct tidak dapat dinilai terhadap domain resmi karena dictionary wilayah belum tersedia. | Laporan ETL mencatat 0 nilai di luar daftar untuk kategori yang tercatat dalam katalog; `Kecamatan` tidak dikatalogkan sehingga validitas geografisnya belum dapat dipastikan. |
| Tanggal | Representasi sumber dipertahankan; parsing tidak dilakukan pada tahap profiling. | Laporan ETL mencatat 0 nilai `Tgl Diagnosa` tidak valid menurut pemeriksaan format yang tersedia. |

Tidak ada klaim tentang kelayakan klinis rentang umur, suhu, RR, tekanan darah, berat/tinggi badan, atau definisi klinis target. Keputusan domain yang masih pending tetap memerlukan konfirmasi pemilik data.

## Konsistensi

- Integrity baseline menemukan 1.004 baris dengan Kabupaten dan Kecamatan terisi, 13 baris dengan Kabupaten kosong tetapi Kecamatan terisi, tidak ada baris dengan Kabupaten terisi tetapi Kecamatan kosong, dan 13 baris dengan keduanya kosong.
- Tidak ada referensi resmi pasangan Kabupaten–Kecamatan, sehingga konsistensi geografis berstatus **belum diverifikasi**. Missing lokasi tetap menjadi peringatan, bukan alasan untuk mengisi atau menebak wilayah.
- Standardisasi kategori yang disetujui mengubah 73 nilai `Sumber Air` (`Sumur` → `Air sumur`: 52; `PDAM` → `Air PDAM`: 21), menyatukan jumlah kategori teramati dari 7 menjadi 5.
- Pemetaan imunisasi `Ya/Tidak` tetap pending; 121 observasi terkait dipertahankan tanpa perubahan. Label target juga tidak diubah.
- Setelah cleaning dan standardisasi, jumlah baris tetap 1.030 dan tidak ada baris yang dihapus.

## Keunikan dan Integritas Identifier

| Metrik | Sebelum preprocessing | Sesudah cleaning/standardisasi |
|---|---:|---:|
| ID non-kosong | 1.030 | 1.030 |
| ID unik | 1.030 | 1.030 |
| ID duplikat | 0 | 0 |
| Baris duplikat | 0 | 0 |
| Konflik antarbaris dengan ID sama | 0 | 0 |
| Retensi baris | - | 100% |

## Status Keseluruhan

Regression preprocessing melaporkan kelengkapan ID dan keunikan ID 100%, tanpa duplikasi atau konflik. Artefak ETL yang tersedia memberi quality gate **WARNING**, tanpa kegagalan, karena missing pada `Kabupaten` dan `Kecamatan`. Geografi belum bisa dinyatakan konsisten tanpa referensi resmi. Pemeriksaan ini tidak membuktikan provenance sumber data maupun validitas klinis.

## Sumber dan Batasan

- [Laporan profiling tahap 3.3](../preprocessing/PHASE_3_3_DATA_PROFILING_REPORT.md) dan [laporan integrity tahap 3.4](../preprocessing/PHASE_3_4_DATA_INTEGRATION_VERIFICATION_REPORT.md) — baseline sebelum cleaning.
- [Laporan cleaning tahap 3.5](../preprocessing/PHASE_3_5_DATA_CLEANING_REPORT.md) dan [laporan standardisasi tahap 3.6](../preprocessing/PHASE_3_6_DATA_STANDARDIZATION_REPORT.md) — before/after cleaning dan standardisasi.
- [Artefak laporan ETL](../../etl/reports/laporan_kualitas.json) — hasil agregat yang tersimpan untuk file hasil clean; bukan hasil yang dapat direproduksi dengan kode `etl/validate.py` saat ini.
- Workbook final saat ini menjadi sumber hitungan missing pada deskripsi dataset; tidak ada file data yang diubah untuk penyusunan laporan ini.
