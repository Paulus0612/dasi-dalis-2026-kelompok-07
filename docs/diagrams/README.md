# Diagram arsitektur aplikasi

```mermaid
flowchart LR
    Raw["Workbook sumber lokal"] --> Prep["Pipeline preprocessing Python"]
    Prep --> CSV["CSV hasil preprocessing"]
    CSV --> ETL["Loader ETL"]
    ETL --> DB[("SQLite warehouse")]
    UI["Dashboard React"] -->|Permintaan API| Go["Backend Go"]
    Go -->|Dashboard status, KPI, data| DB
    Go -->|Preprocessing unggahan, prediksi, informasi model| Python["Layanan FastAPI"]
    Python -.->|Hasil unggahan melalui Go| UI
    Python -->|Prediksi dan informasi model| Model["Model terlatih"]
```

- **Dashboard analitik.** Go membaca SQLite dalam mode baca-saja. Endpoint KPI menghitung ringkasan pada backend. Endpoint data menyediakan observasi tanpa ID balita.
- **Data Management.** Go meneruskan unggahan ke layanan FastAPI. Pengguna dapat meninjau hasil preprocessing dan mengunduh CSV dari dashboard. Pemuatan CSV ke warehouse berjalan melalui loader ETL.
- **Modul model.** FastAPI memuat artefak terlatih dari `models/trained/best_model.joblib`.

Lihat [skema bintang](../../warehouse/ERD/erd.md) untuk relasi antar tabel dan [panduan instalasi Windows](../installation-guide/README.md) untuk menjalankan layanan.
