# Dashboard React dan Vite

Di Windows, jalankan `.\start-all.bat` dari root proyek setelah memasang dependensi. Skrip memeriksa koneksi dan menggunakan kembali layanan yang sudah aktif.

Untuk menjalankan secara manual, mulai backend Go sesuai [panduan proyek](../README.md#menjalankan-dashboard), lalu buka terminal di folder `frontend`.

```powershell
npm ci
npm run dev
```

Vite meneruskan permintaan `/api` ke `http://127.0.0.1:8080`. Dashboard mengambil 20 kolom tanpa ID balita dari `GET /api/dashboard/data` untuk visualisasi dan ekspor CSV. Kartu KPI mengambil ringkasan sesuai filter dari `GET /api/dashboard/kpi`. Lihat `/api/dashboard/status` untuk memeriksa koneksi tanpa menampilkan catatan individual.

## Alamat API

Untuk mengganti port backend lokal, tetapkan `$env:PORT` sebelum menjalankan `.\start-all.bat`. Jika menjalankan secara manual, gunakan nilai yang sama di terminal Go dan Vite. Mulai ulang keduanya setelah mengganti port.

Untuk menghubungi backend di alamat lain secara langsung, atur alamat dasar tanpa akhiran `/api` sebelum menjalankan Vite atau membuat build.

```powershell
$env:VITE_API_URL = "http://127.0.0.1:8090"
npm run dev
```

Sesuaikan `PORT` pada Go dan `FRONTEND_URL` dengan origin frontend jika memakai alamat langsung. Untuk build statis tanpa `VITE_API_URL`, teruskan `/api` ke Go di server yang menyajikan frontend.

## Data dan laporan

Filter diterapkan pada seluruh halaman analitik dan pratinjau PDF. **Ekspor CSV** mengambil semua observasi dari warehouse yang sudah dimuat, termasuk observasi di luar filter. CSV lengkap hanya untuk pengguna internal yang berizin. Tanggal lengkap memakai format `DD/MM/YYYY`. Jika hanya bulan yang tersedia, nama bulan dipertahankan dan observasi tersebut dikecualikan dari tren bertanggal lengkap.

## Pemeriksaan

```powershell
npm test
npm run lint
npm run build
```
