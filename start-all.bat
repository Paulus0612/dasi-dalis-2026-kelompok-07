@echo off
setlocal
cd /d "%~dp0"
if not defined PORT set "PORT=8080"
set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"

if not defined WAREHOUSE_DB (
    if not exist "data\warehouse.db" (
        echo Membuat warehouse dari CSV hasil preprocessing...
        "%PYTHON%" etl\load\load.py
        if errorlevel 1 (
            echo Pembuatan warehouse gagal. Periksa CSV dan instalasi PyYAML.
            exit /b 1
        )
    )
)

call :ensure Backend %PORT% /api/dashboard/status Fact_ObservasiBalita
if errorlevel 1 exit /b 1
call :ensure Frontend 5173 / "Nexa Analytics"
if errorlevel 1 exit /b 1

if not defined VITE_API_URL (
    curl.exe -fs --noproxy "*" --max-time 5 http://localhost:5173/api/dashboard/status | findstr.exe /L /C:"Fact_ObservasiBalita" >nul
    if errorlevel 1 (
        echo Frontend belum terhubung ke backend. Periksa port dan jalankan ulang Vite.
        exit /b 1
    )
)
echo Dashboard siap di http://localhost:5173

if not defined MODEL_URL (
    call :ensure Model 8000 /model-info nama_model
    if errorlevel 1 echo Model belum tersedia. Dashboard analitik tetap dapat digunakan.
)
exit /b 0

:ensure
set "URL=http://localhost:%2%3"
curl.exe -fs --noproxy "*" --max-time 3 "%URL%" | findstr.exe /L /C:"%~4" >nul
if not errorlevel 1 (
    echo %1 sudah aktif di port %2.
    exit /b 0
)
netstat.exe -ano | findstr.exe /R /C:":%2 .*LISTENING" >nul
if not errorlevel 1 (
    echo Port %2 sedang dipakai tetapi %1 belum siap. Periksa %URL%
    exit /b 1
)

echo Menjalankan %1 di port %2...
if "%1"=="Backend" start "Backend" /D "%~dp0backend" cmd.exe /k "go run ."
if "%1"=="Frontend" start "Frontend" /D "%~dp0frontend" cmd.exe /k "npm run dev -- --strictPort"
if "%1"=="Model" start "Model service" cmd.exe /k "%PYTHON% -m uvicorn app.model.main:app --host 127.0.0.1 --port 8000 --reload"
curl.exe -fs --noproxy "*" --retry 20 --retry-connrefused --retry-delay 1 --retry-max-time 45 --max-time 5 "%URL%" | findstr.exe /L /C:"%~4" >nul
if errorlevel 1 (
    echo %1 belum merespons. Periksa terminal %1.
    exit /b 1
)
exit /b 0
