package api

import (
	"context"
	"database/sql"
	"encoding/json"
	"fmt"
	"net/http"
	"net/url"
	"strings"
)

type dashboardKPIFilters struct {
	county, district, ageGroup, sex, search, periodModifier string
}

type dashboardKPISummary struct {
	RecordCount            int      `json:"recordCount"`
	UniqueBalita           int      `json:"uniqueBalita"`
	DuplicateIDCount       int      `json:"duplicateIdCount"`
	CompleteDiagnosisDates int      `json:"completeDiagnosisDates"`
	AverageAge             *float64 `json:"averageAge"`
	AverageWeight          *float64 `json:"averageWeight"`
	DiarrheaCount          int      `json:"diarrheaCount"`
	NonDiarrheaCount       int      `json:"nonDiarrheaCount"`
	DiarrheaDenominator    int      `json:"diarrheaDenominator"`
	DiarrheaPercent        *float64 `json:"diarrheaPercent"`
}

func parseDashboardKPIFilters(query url.Values) (dashboardKPIFilters, error) {
	filters := dashboardKPIFilters{
		county:   strings.TrimSpace(query.Get("county")),
		district: strings.TrimSpace(query.Get("district")),
		ageGroup: strings.TrimSpace(query.Get("ageGroup")),
		sex:      strings.TrimSpace(query.Get("sex")),
		search:   strings.ToLower(strings.TrimSpace(query.Get("search"))),
	}
	if filters.county == "Semua kabupaten" {
		filters.county = ""
	}
	if filters.district == "Semua kecamatan" {
		filters.district = ""
	}
	switch filters.ageGroup {
	case "", "Semua kelompok":
		filters.ageGroup = ""
	case "0–5 bulan", "6–11 bulan", "12–23 bulan", "24–35 bulan", "36–47 bulan",
		"48–59 bulan", "60 bulan (perlu konfirmasi)", "Tidak diketahui", "Tidak valid":
	default:
		return filters, fmt.Errorf("filter ageGroup tidak valid")
	}
	switch filters.sex {
	case "", "Semua":
		filters.sex = ""
	case "L", "P", "Tidak diketahui":
	default:
		return filters, fmt.Errorf("filter sex tidak valid")
	}
	switch strings.TrimSpace(query.Get("period")) {
	case "", "Semua data":
	case "30 hari":
		filters.periodModifier = "-30 days"
	case "6 bulan":
		filters.periodModifier = "-6 months"
	case "12 bulan":
		filters.periodModifier = "-12 months"
	default:
		return filters, fmt.Errorf("filter period tidak valid")
	}
	return filters, nil
}

func dashboardKPIHandler(path string) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		filters, err := parseDashboardKPIFilters(r.URL.Query())
		if err != nil {
			w.Header().Set("Content-Type", "application/json")
			w.Header().Set("Cache-Control", "no-store")
			w.WriteHeader(http.StatusBadRequest)
			_ = json.NewEncoder(w).Encode(map[string]string{"error": err.Error()})
			return
		}
		warehouseHandler(path, func(ctx context.Context, db *sql.DB) (any, error) {
			return dashboardKPI(ctx, db, filters)
		}).ServeHTTP(w, r)
	})
}

const dashboardKPIQuery = `
	WITH observations AS (
		SELECT
			CASE WHEN TRIM(b.id_balita) <> '' THEN b.id_balita END AS identifier,
			COALESCE(NULLIF(TRIM(wi.kabupaten), ''), '__missing_location__') AS county,
			COALESCE(NULLIF(TRIM(wi.kecamatan), ''), '__missing_location__') AS district,
			LOWER(TRIM(COALESCE(wi.kabupaten, ''))) AS county_search,
			LOWER(TRIM(COALESCE(wi.kecamatan, ''))) AS district_search,
			CASE
				WHEN LOWER(TRIM(b.jenis_kelamin)) IN ('l', 'laki-laki', 'laki laki') THEN 'L'
				WHEN LOWER(TRIM(b.jenis_kelamin)) IN ('p', 'perempuan') THEN 'P'
				ELSE 'Tidak diketahui'
			END AS sex,
			CASE
				WHEN f.umur_bulan IS NULL THEN 'Tidak diketahui'
				WHEN f.umur_bulan <> CAST(f.umur_bulan AS INTEGER) OR f.umur_bulan NOT BETWEEN 0 AND 60 THEN 'Tidak valid'
				WHEN f.umur_bulan < 6 THEN '0–5 bulan'
				WHEN f.umur_bulan < 12 THEN '6–11 bulan'
				WHEN f.umur_bulan < 24 THEN '12–23 bulan'
				WHEN f.umur_bulan < 36 THEN '24–35 bulan'
				WHEN f.umur_bulan < 48 THEN '36–47 bulan'
				WHEN f.umur_bulan < 60 THEN '48–59 bulan'
				ELSE '60 bulan (perlu konfirmasi)'
			END AS age_group,
			CASE WHEN DATE(wt.tanggal, '+0 days') = wt.tanggal THEN wt.tanggal END AS diagnosis_date,
			f.umur_bulan AS age, f.bb_kg AS weight, f.status_diare AS diarrhea_status
		` + dashboardFrom + `
	), latest AS (
		SELECT MAX(diagnosis_date) AS diagnosis_date FROM observations
	), scoped AS (
		SELECT observations.* FROM observations CROSS JOIN latest
		WHERE (?1 = '' OR county = ?1)
			AND (?2 = '' OR district = ?2)
			AND (?3 = '' OR age_group = ?3)
			AND (?4 = '' OR sex = ?4)
			AND (?5 = '' OR INSTR(county_search, ?5) > 0 OR INSTR(district_search, ?5) > 0)
			AND (?6 = '' OR observations.diagnosis_date BETWEEN DATE(latest.diagnosis_date, ?6) AND latest.diagnosis_date)
	)
	SELECT COUNT(*), COUNT(DISTINCT identifier),
		(SELECT COUNT(*) FROM (
			SELECT identifier FROM scoped WHERE identifier IS NOT NULL
			GROUP BY identifier HAVING COUNT(*) > 1
		)),
		COUNT(diagnosis_date), AVG(age), AVG(weight),
		COUNT(*) FILTER (WHERE diarrhea_status = 1),
		COUNT(*) FILTER (WHERE diarrhea_status = 0)
	FROM scoped
`

func dashboardKPI(ctx context.Context, db *sql.DB, filters dashboardKPIFilters) (dashboardKPISummary, error) {
	var summary dashboardKPISummary
	err := db.QueryRowContext(ctx, dashboardKPIQuery,
		filters.county, filters.district, filters.ageGroup, filters.sex, filters.search, filters.periodModifier,
	).Scan(&summary.RecordCount, &summary.UniqueBalita, &summary.DuplicateIDCount,
		&summary.CompleteDiagnosisDates, &summary.AverageAge, &summary.AverageWeight,
		&summary.DiarrheaCount, &summary.NonDiarrheaCount)
	if err != nil {
		return summary, err
	}
	summary.DiarrheaDenominator = summary.DiarrheaCount + summary.NonDiarrheaCount
	if summary.DiarrheaDenominator > 0 {
		percent := float64(summary.DiarrheaCount) * 100 / float64(summary.DiarrheaDenominator)
		summary.DiarrheaPercent = &percent
	}
	return summary, nil
}
