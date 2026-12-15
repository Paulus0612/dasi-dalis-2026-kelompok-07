# Definisi KPI Dashboard Overview

## Status dan ruang lingkup

Dokumen ini menetapkan definisi awal KPI Dashboard Overview agar perhitungan pada frontend konsisten dan dapat ditelusuri. Definisi ini tidak mengubah atau menjalankan pipeline ETL maupun model klasifikasi.

Dashboard membaca `GET /api/dashboard/data` dari backend Go. Endpoint menggabungkan `Fact_ObservasiBalita` dengan empat tabel dimensi di SQLite. Pemetaan 21 kolom ke nama kolom CSV final tersedia pada `DASHBOARD_COLUMNS` di `frontend/src/services/api.js`. Tanggal lengkap dikirim sebagai `DD/MM/YYYY`, bulan tanpa tanggal lengkap dikirim sebagai nama bulan, dan nilai kosong dikirim sebagai string kosong.

## Aturan umum

- Satu baris mewakili satu catatan diagnosis, bukan satu balita unik.
- `ID BALITA` diperlakukan sebagai identifier teks. ID yang berulang dapat menunjukkan catatan berbeda dan tidak otomatis dianggap duplikat.
- Duplikat yang dikecualikan adalah baris yang seluruh nilainya sama. Aturan kunci komposit lain belum ditetapkan.
- Kolom inti yang dipakai dashboard antara lain `ID BALITA`, `Tgl Diagnosa`, `Kabupaten`, dan `Kecamatan`.
- Untuk KPI total catatan valid, ketiga kolom inti tersebut harus terisi dan dapat dikenali. Catatan yang kehilangan nilai pada kolom non-inti tetap dapat dihitung sebagai valid, tetapi kekurangannya tercermin pada KPI kelengkapan data.
- Nilai outlier ditandai untuk pemeriksaan; outlier tidak otomatis dihapus atau dianggap tidak valid.
- Catatan dengan `Status Diare` kosong atau tidak dikenal tidak masuk perhitungan proporsi diare. Status yang dihitung adalah `Diare` dan `Tidak Diare`.
- Nilai kosong dihitung sebagai missing. Nilai hanya diperlakukan sebagai tidak berlaku (N/A) apabila aturan data yang terdokumentasi menyatakan kolom tersebut memang tidak berlaku pada catatan itu.
- Tidak ada target atau ambang baik/buruk yang ditetapkan. KPI disajikan sebagai ukuran deskriptif.
- Nilai kolom kosong ditampilkan sebagai `Tidak diketahui`, bukan angka nol.

## Definisi KPI

| KPI | Definisi dan rumus | Kolom utama | Catatan |
|---|---|---|---|
| Total catatan valid | Jumlah catatan setelah mengecualikan baris duplikat penuh dan catatan yang gagal aturan validitas yang telah disetujui. | `id_balita`, `tanggal_pengukuran`, `kecamatan`, serta kolom dengan aturan domain yang disetujui | Catatan tidak otomatis gugur hanya karena satu kolom non-inti kosong. Batas nilai/domain yang belum disetujui tidak boleh ditebak saat implementasi. |
| Proporsi status diare | Jumlah catatan berstatus `Diare` dibagi jumlah catatan dengan status diketahui, dikali 100%. | `Status Diare` | Tampilkan jumlah `Diare` dan penyebut yang diketahui bersama persentase. Status kosong/tidak dikenal tidak dianggap `Tidak Diare`. Filter status tidak diterapkan ke metrik proporsi, distribusi, tren, dan insight status diare; filter lain yang relevan tetap berlaku. |
| Kelengkapan data | Jumlah sel terisi dan berlaku dibagi jumlah sel yang seharusnya berlaku, dikali 100%. | Semua kolom pada workbook final | Dihitung pada seluruh baris sumber sebelum filter dashboard dan sebelum catatan tidak valid dikeluarkan. Sel N/A hanya dikecualikan jika aturan applicability-nya terdokumentasi. |
| Cakupan wilayah | Jumlah kecamatan berbeda yang memiliki catatan valid dibagi 16 kecamatan di Kabupaten Toba, dikali 100%. | `kecamatan` | Tampilkan juga jumlahnya, misalnya `x/16 kecamatan`. Filter kecamatan yang dipilih tidak mengubah KPI ini; filter relevan lainnya mengikuti cakupan data terpilih. |
| Balita unik | Jumlah nilai `ID BALITA` berbeda dan tidak kosong pada catatan sesuai filter. | `ID BALITA` | Catatan berulang untuk ID yang sama dihitung satu balita unik. |

## Filter Dashboard

- Periode menggunakan `Tgl Diagnosa`.
- Kabupaten dan kecamatan menggunakan `Kabupaten` dan `Kecamatan`.
- Kelompok umur menggunakan `Umur (bulan)` dengan kelompok: `<6`, `6–11`, `12–23`, `24–35`, `36–47`, dan `48–59` bulan.
- Jenis kelamin menggunakan `Jenis Kelamin`.
- Status diare menggunakan `Status Diare`.
- Filter diterapkan pada KPI dan visualisasi yang relevan. Filter status menyaring catatan, tabel, dan metrik umum, tetapi tidak mengubah metrik/visualisasi proporsi dan tren status diare. Kelengkapan dihitung untuk seluruh sumber data dan tidak berubah oleh filter. Cakupan wilayah mengabaikan pilihan kecamatan tunggal agar tetap menunjukkan cakupan wilayah dataset.

## Acuan cakupan wilayah

Denominator sementara adalah 16 kecamatan Kabupaten Toba:

Ajibata, Balige, Bonatua Lunasi, Borbor, Habinsaran, Laguboti, Lumban Julu, Nassau, Parmaksian, Pintu Pohan Meranti, Porsea, Siantar Narumonda, Sigumpar, Silaen, Tampahan, dan Uluan.

Referensi jumlah kecamatan:

- [BPS Provinsi Sumatera Utara — Jumlah Kecamatan Menurut Kabupaten/Kota, 2025](https://sumut.bps.go.id/id/statistics-table/3/S3pkSVdHdG1iVU50TXlzdlNYY3pZVzFVV1haVlFUMDkjMyMxMjAw/jumlah-kecamatan-menurut-kabupaten-kota-di-provinsi-sumatera-utara.html?year=2025)
- [BPS Kabupaten Toba — tabel statistik wilayah menurut kecamatan](https://tobakab.bps.go.id/id/statistics-table/1/NDI4IzE=/geographical-location-of-sub-district-in-toba-regency--2020.html)

## Hal yang harus diverifikasi sebelum implementasi

- Cocokkan seluruh header CSV hasil preprocessing dengan pemetaan kolom respons API.
- Konfirmasi aturan domain dan nilai yang membuat catatan tidak valid dengan pemilik data/data dictionary. Jangan menyimpulkan batas klinis atau menghapus outlier tanpa acuan.
- Dokumentasikan kolom dan kondisi yang memang dapat bernilai N/A. Sebelum ada aturan tersebut, nilai kosong tetap dihitung missing.
- Pastikan daftar kecamatan dan jumlah 16 masih sesuai dengan referensi administratif yang dipakai tim.
