package api

import (
	"context"
	"database/sql"
	"encoding/json"
	"log"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"strings"

	_ "modernc.org/sqlite"
)

type DashboardRecord struct {
	AgeMonths       string `json:"ageMonths"`
	Sex             string `json:"sex"`
	County          string `json:"county"`
	District        string `json:"district"`
	WeightKg        string `json:"weightKg"`
	HeightCm        string `json:"heightCm"`
	FoodType        string `json:"foodType"`
	MealFrequency   string `json:"mealFrequency"`
	WaterSource     string `json:"waterSource"`
	WaterCooked     string `json:"waterCooked"`
	Handwashing     string `json:"handwashing"`
	Rotavirus       string `json:"rotavirus"`
	StoolFrequency  string `json:"stoolFrequency"`
	StoolShape      string `json:"stoolShape"`
	DiagnosisDate   string `json:"diagnosisDate"`
	BloodPressure   string `json:"bloodPressure"`
	RespiratoryRate string `json:"respiratoryRate"`
	Temperature     string `json:"temperature"`
	SPO2            string `json:"spo2"`
	DiarrheaStatus  string `json:"diarrheaStatus"`
}

// A request opens a read-only handle so the next refresh can see a newly loaded file.
func warehouseHandler(path string, read func(context.Context, *sql.DB) (any, error)) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("Cache-Control", "no-store")

		info, err := os.Stat(path)
		if err != nil || !info.Mode().IsRegular() {
			log.Printf("warehouse %q unavailable: %v", path, err)
			writeWarehouseError(w, "File warehouse tidak tersedia. Periksa WAREHOUSE_DB atau jalankan python etl/load/load.py dari folder proyek.")
			return
		}

		// SQLite file URIs require a leading slash before the drive letter on Windows.
		filename := filepath.ToSlash(path)
		if !strings.HasPrefix(filename, "/") {
			filename = "/" + filename
		}
		uri := url.URL{Scheme: "file", Path: filename, RawQuery: "mode=ro&_pragma=busy_timeout(3000)"}
		db, err := sql.Open("sqlite", uri.String())
		if err != nil {
			log.Printf("open warehouse: %v", err)
			writeWarehouseError(w, "Koneksi ke warehouse gagal dibuka.")
			return
		}
		defer db.Close()

		result, err := read(r.Context(), db)
		if err != nil {
			if r.Context().Err() != nil {
				return
			}
			log.Printf("read warehouse: %v", err)
			writeWarehouseError(w, "Warehouse gagal dibaca. Periksa skema tabel dan pastikan proses ETL selesai.")
			return
		}
		_ = json.NewEncoder(w).Encode(result)
	})
}

func writeWarehouseError(w http.ResponseWriter, message string) {
	w.WriteHeader(http.StatusServiceUnavailable)
	_ = json.NewEncoder(w).Encode(map[string]string{"error": message})
}

// Keep month-only observations distinct from missing dates without inventing a day or year.
const dashboardQuery = `
	SELECT
		COALESCE(CAST(f.umur_bulan AS TEXT), ''),
		COALESCE(b.jenis_kelamin, ''),
		COALESCE(wi.kabupaten, ''),
		COALESCE(wi.kecamatan, ''),
		COALESCE(CAST(f.bb_kg AS TEXT), ''),
		COALESCE(CAST(f.tb_cm AS TEXT), ''),
		COALESCE(fk.jenis_makanan, ''),
		COALESCE(CAST(f.frekuensi_makan AS TEXT), ''),
		COALESCE(fk.sumber_air, ''),
		COALESCE(fk.pengelolaan_air, ''),
		COALESCE(fk.cuci_tangan, ''),
		COALESCE(fk.imunisasi_rotavirus, ''),
		COALESCE(CAST(f.frekuensi_bab AS TEXT), ''),
		COALESCE(f.bentuk_feses, ''),
		COALESCE(strftime('%d/%m/%Y', wt.tanggal), CASE wt.bulan
			WHEN 1 THEN 'Januari' WHEN 2 THEN 'Februari' WHEN 3 THEN 'Maret'
			WHEN 4 THEN 'April' WHEN 5 THEN 'Mei' WHEN 6 THEN 'Juni'
			WHEN 7 THEN 'Juli' WHEN 8 THEN 'Agustus' WHEN 9 THEN 'September'
			WHEN 10 THEN 'Oktober' WHEN 11 THEN 'November' WHEN 12 THEN 'Desember'
		END, ''),
		COALESCE(f.td, ''),
		COALESCE(CAST(f.rr AS TEXT), ''),
		COALESCE(CAST(f.suhu AS TEXT), ''),
		COALESCE(CAST(f.spo2 AS TEXT), ''),
		CASE f.status_diare WHEN 1 THEN 'Diare' WHEN 0 THEN 'Tidak Diare' ELSE '' END
	` + dashboardFrom

const dashboardFrom = `
	FROM Fact_ObservasiBalita f
	JOIN Dim_Balita b ON b.balita_key = f.balita_key
	JOIN Dim_Wilayah wi ON wi.wilayah_key = f.wilayah_key
	JOIN Dim_Waktu wt ON wt.waktu_key = f.waktu_key
	JOIN Dim_FaktorKesehatan fk ON fk.faktor_key = f.faktor_key
`

func dashboardData(ctx context.Context, db *sql.DB) (any, error) {
	rows, err := db.QueryContext(ctx, dashboardQuery+" ORDER BY f.observasi_key")
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	records := make([]DashboardRecord, 0)
	for rows.Next() {
		var record DashboardRecord
		if err := rows.Scan(
			&record.AgeMonths,
			&record.Sex,
			&record.County,
			&record.District,
			&record.WeightKg,
			&record.HeightCm,
			&record.FoodType,
			&record.MealFrequency,
			&record.WaterSource,
			&record.WaterCooked,
			&record.Handwashing,
			&record.Rotavirus,
			&record.StoolFrequency,
			&record.StoolShape,
			&record.DiagnosisDate,
			&record.BloodPressure,
			&record.RespiratoryRate,
			&record.Temperature,
			&record.SPO2,
			&record.DiarrheaStatus,
		); err != nil {
			return nil, err
		}
		records = append(records, record)
	}
	if err := rows.Err(); err != nil {
		return nil, err
	}
	return map[string]any{"records": records}, nil
}

func dashboardStatus(ctx context.Context, db *sql.DB) (any, error) {
	// Validate the same tables and columns used by /data.
	const query = `SELECT COUNT(*), (SELECT COUNT(*) FROM (
		SELECT b.id_balita` + dashboardFrom + `
		WHERE TRIM(b.id_balita) <> ''
		GROUP BY b.id_balita HAVING COUNT(*) > 1
	)) FROM (` + dashboardQuery + `)`
	var count, duplicateIDCount int
	if err := db.QueryRowContext(ctx, query).Scan(&count, &duplicateIDCount); err != nil {
		return nil, err
	}
	warehouse := "SQLite"
	if os.Getenv("WAREHOUSE_BACKEND") == "mongodb" {
		warehouse = "MongoDB Atlas"
	}
	return map[string]any{
		"status":           "connected",
		"warehouse":        warehouse,
		"recordCount":      count,
		"factTable":        "Fact_ObservasiBalita",
		"duplicateIdCount": duplicateIDCount,
	}, nil
}
