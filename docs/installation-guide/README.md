# Instalasi di Windows

Siapkan Python dan Go sesuai versi pada [README proyek](../../README.md#teknologi-yang-digunakan), serta Node.js dan npm. Jalankan perintah berikut di PowerShell dari root repository.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm --prefix frontend ci
.\start-all.bat
```

Buka dashboard di [localhost:5173](http://localhost:5173). Skrip menjalankan backend Go di port 8080 dan layanan FastAPI di port 8000 serta membuat SQLite dari CSV di `data/processed/` jika warehouse bawaan belum tersedia. Biarkan terminal layanan tetap terbuka. FastAPI diperlukan untuk preprocessing unggahan dan fitur model.

Periksa backend dan layanan model dari PowerShell.

```powershell
Invoke-RestMethod http://127.0.0.1:8080/api/dashboard/status
Invoke-RestMethod http://127.0.0.1:8000/health
```

Jika port 8080 dipakai layanan lain, hentikan instance Vite proyek yang masih berjalan agar proxy membaca pengaturan port baru. Jalankan ulang dari PowerShell yang sama.

```powershell
$env:PORT = '8081'
.\start-all.bat
Invoke-RestMethod "http://127.0.0.1:$env:PORT/api/dashboard/status"
```

Jika warehouse belum siap, periksa keluaran loader dan lokasi file database. Lihat [petunjuk menyiapkan warehouse](../../README.md#menyiapkan-warehouse) sebelum memuat ulang data.
