# Data Warehouse

## Grain

Satu baris di `Fact_ObservasiBalita` mewakili satu pencatatan observasi pada
dataset final (bukan satu balita unik). Nilai status diare disimpan sebagai `1`
untuk `Diare` dan `0` untuk `Tidak Diare`.

## Surrogate key

`observasi_key` adalah primary key fakta. `balita_key`, `wilayah_key`,
`waktu_key`, dan `faktor_key` adalah surrogate key pada dimensi yang
direferensikan oleh foreign key fakta. Gunakan key tersebut untuk seluruh join
antara fakta dan dimensi; ID balita, nama kecamatan, atau atribut dimensi lain
bukan pengganti key relasional.

## Tabel

- `Fact_ObservasiBalita`: foreign key keempat dimensi dan ukuran observasi
  umur, berat, tinggi, pola makan/BAB, tanda klinis, serta status diare.
- `Dim_Balita`: surrogate key `balita_key`, ID balita, dan jenis kelamin.
- `Dim_Wilayah`: surrogate key `wilayah_key`, kabupaten, dan kecamatan.
- `Dim_Waktu`: surrogate key `waktu_key`, tanggal, bulan, dan tahun diagnosis.
  Nilai tanggal lengkap disimpan sebagai `YYYY-MM-DD`; input nama bulan saja
  hanya mengisi bulan. Untuk 121 baris dengan `Tgl Diagnosa` kosong, loader
  membuat satu baris waktu dengan `tanggal = 'Tidak diketahui'`, `bulan = NULL`,
  dan `tahun = NULL`; semua fakta tersebut menunjuk baris itu melalui
  `waktu_key`.
- `Dim_FaktorKesehatan`: surrogate key `faktor_key`, air, kebiasaan kesehatan,
  imunisasi, dan jenis makanan.

## Menjalankan ETL warehouse

Dari direktori root repository, jalankan:

```powershell
python etl/load/load.py
```

Loader membaca CSV dan path database dari `etl/config/config.yaml`, membuat
`data/warehouse.db`, lalu mengganti tabel-tabel warehouse dengan hasil load
terbaru. SQLite menggunakan modul bawaan Python; loader tidak memerlukan
dependency SQLite tambahan.

Untuk melihat jumlah baris per tabel dan distribusi status:

```powershell
sqlite3 data/warehouse.db ".read warehouse/queries/cek_jumlah.sql"
```

Lima analisis KPI tersedia pada `warehouse/queries/01_*.sql` sampai `05_*.sql`:
prevalensi per kecamatan, status per kelompok umur, status menurut sumber air,
tren bulanan, serta kebersihan dan imunisasi. Setiap query melakukan join fakta
ke dimensi dengan surrogate key. Contoh membaca KPI prevalensi:

```powershell
sqlite3 -header -column data/warehouse.db ".read warehouse/queries/01_prevalensi_per_kecamatan.sql"
```

Contoh hasil untuk dataset final adalah **1.030 observasi**, termasuk **121**
observasi tanpa tanggal diagnosis yang terkait dengan dimensi waktu
`Tidak diketahui`. Query 01 menghitung prevalensi sebagai
`jumlah_diare / jumlah_observasi * 100`; angka per kecamatan ditampilkan
langsung ketika query dijalankan agar mengikuti isi database yang dimuat.
Sebagai contoh hasil Query 02, kelompok umur **0-5 bulan** memiliki **131**
observasi, **105** di antaranya Diare, dengan prevalensi **80,15%**.

Relasi tabel digambarkan di [ERD](../ERD/erd.md).
