package tests

import (
	"database/sql"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"testing"

	"github.com/bnsrsrg03/da-ds-2026-kelompok-07/backend/api"
	"github.com/bnsrsrg03/da-ds-2026-kelompok-07/backend/config"
	"github.com/bnsrsrg03/da-ds-2026-kelompok-07/backend/middleware"
)

func TestConfigDefaultsAndEnvironment(t *testing.T) {
	t.Setenv("MODEL_URL", "")
	t.Setenv("FRONTEND_URL", "")
	t.Setenv("WAREHOUSE_DB", "")

	defaults := config.Load()
	if defaults.ModelURL != "http://localhost:8000" {
		t.Fatalf("unexpected default MODEL_URL: %q", defaults.ModelURL)
	}
	if defaults.FrontendURL != "http://localhost:5173" {
		t.Fatalf("unexpected default FRONTEND_URL: %q", defaults.FrontendURL)
	}

	t.Setenv("MODEL_URL", "http://model.internal:9000")
	t.Setenv("FRONTEND_URL", "https://dashboard.example")
	t.Setenv("WAREHOUSE_DB", "D:/warehouse/custom.db")
	fromEnvironment := config.Load()
	if fromEnvironment.ModelURL != "http://model.internal:9000" {
		t.Fatalf("unexpected MODEL_URL: %q", fromEnvironment.ModelURL)
	}
	if fromEnvironment.FrontendURL != "https://dashboard.example" {
		t.Fatalf("unexpected FRONTEND_URL: %q", fromEnvironment.FrontendURL)
	}
	if fromEnvironment.WarehouseDB != "D:/warehouse/custom.db" {
		t.Fatalf("unexpected WAREHOUSE_DB: %q", fromEnvironment.WarehouseDB)
	}
}

func TestHealth(t *testing.T) {
	handler := newTestHandler(t, "http://localhost:8000", "http://localhost:5173")
	response := httptest.NewRecorder()
	request := httptest.NewRequest(http.MethodGet, "/health", nil)

	handler.ServeHTTP(response, request)

	if response.Code != http.StatusOK {
		t.Fatalf("expected status %d, got %d", http.StatusOK, response.Code)
	}
	if response.Header().Get("Content-Type") != "application/json" {
		t.Fatalf("unexpected Content-Type: %q", response.Header().Get("Content-Type"))
	}
	if strings.TrimSpace(response.Body.String()) != `{"status":"ok"}` {
		t.Fatalf("unexpected health response: %q", response.Body.String())
	}
}

func TestPredictForwardsRequestAndResponse(t *testing.T) {
	modelServer := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodPost {
			t.Errorf("expected POST, got %s", r.Method)
		}
		if r.URL.Path != "/predict" {
			t.Errorf("expected path /predict, got %s", r.URL.Path)
		}
		body, err := io.ReadAll(r.Body)
		if err != nil {
			t.Errorf("read upstream request: %v", err)
		}
		if string(body) != `{"umur_bulan":12}` {
			t.Errorf("unexpected upstream request body: %s", body)
		}

		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(http.StatusUnprocessableEntity)
		_, _ = w.Write([]byte(`{"detail":"invalid input"}`))
	}))
	defer modelServer.Close()

	handler := newTestHandler(t, modelServer.URL, "http://localhost:5173")
	response := httptest.NewRecorder()
	request := httptest.NewRequest(
		http.MethodPost,
		"/api/predict",
		strings.NewReader(`{"umur_bulan":12}`),
	)
	request.Header.Set("Content-Type", "application/json")

	handler.ServeHTTP(response, request)

	if response.Code != http.StatusUnprocessableEntity {
		t.Fatalf("expected status %d, got %d", http.StatusUnprocessableEntity, response.Code)
	}
	if response.Header().Get("Content-Type") != "application/json" {
		t.Fatalf("unexpected Content-Type: %q", response.Header().Get("Content-Type"))
	}
	if response.Body.String() != `{"detail":"invalid input"}` {
		t.Fatalf("unexpected proxied response: %q", response.Body.String())
	}
}

func TestModelInfoForwardsResponse(t *testing.T) {
	modelServer := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodGet || r.URL.Path != "/model-info" {
			t.Errorf("unexpected upstream request: %s %s", r.Method, r.URL.Path)
		}
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"nama_model":"fake"}`))
	}))
	defer modelServer.Close()

	handler := newTestHandler(t, modelServer.URL, "http://localhost:5173")
	response := httptest.NewRecorder()
	request := httptest.NewRequest(http.MethodGet, "/api/model-info", nil)

	handler.ServeHTTP(response, request)

	if response.Code != http.StatusOK {
		t.Fatalf("expected status %d, got %d", http.StatusOK, response.Code)
	}
	var result map[string]string
	if err := json.Unmarshal(response.Body.Bytes(), &result); err != nil {
		t.Fatalf("decode proxied response: %v", err)
	}
	if result["nama_model"] != "fake" {
		t.Fatalf("unexpected proxied response: %#v", result)
	}
}

const dashboardFixtureID = "ANK-PRIVACY-TEST"

func testWarehouse(t *testing.T) string {
	t.Helper()
	path := filepath.Join(t.TempDir(), "warehouse #1.db")
	schema, err := os.ReadFile(filepath.Join("..", "..", "warehouse", "ddl", "schema.sql"))
	if err != nil {
		t.Fatal(err)
	}
	db, err := sql.Open("sqlite", path)
	if err != nil {
		t.Fatal(err)
	}
	defer db.Close()
	if _, err := db.Exec(string(schema)); err != nil {
		t.Fatal(err)
	}
	if _, err := db.Exec("INSERT INTO Dim_Balita VALUES (1, ?, 'P')", dashboardFixtureID); err != nil {
		t.Fatal(err)
	}
	if _, err := db.Exec(`
		INSERT INTO Dim_Wilayah VALUES (1, 'Toba', NULL);
		INSERT INTO Dim_Waktu VALUES (1, '2025-07-02', 7, 2025), (2, NULL, 4, NULL), (3, NULL, NULL, NULL);
		INSERT INTO Dim_FaktorKesehatan VALUES (1, 'PDAM', 'Ya', 'Tidak', 'Ya', 'Nasi');
		INSERT INTO Fact_ObservasiBalita (
			balita_key, wilayah_key, waktu_key, faktor_key, umur_bulan, bb_kg, status_diare
		) VALUES (1, 1, 1, 1, 0, 4.5, 1), (1, 1, 2, 1, 2, NULL, 0), (1, 1, 3, 1, 3, NULL, 0);
	`); err != nil {
		t.Fatal(err)
	}
	return path
}

func dashboardRequest(t *testing.T, path, endpoint string) *httptest.ResponseRecorder {
	t.Helper()
	mux := http.NewServeMux()
	if err := api.RegisterRoutes(mux, "http://localhost:8000", path); err != nil {
		t.Fatal(err)
	}
	response := httptest.NewRecorder()
	mux.ServeHTTP(response, httptest.NewRequest(http.MethodGet, "/api/dashboard/"+endpoint, nil))
	if response.Header().Get("Cache-Control") != "no-store" || response.Header().Get("Content-Type") != "application/json" {
		t.Fatalf("unexpected warehouse response headers: %v", response.Header())
	}
	return response
}

func TestDashboardDataReadsWarehouse(t *testing.T) {
	path := testWarehouse(t)
	response := dashboardRequest(t, path, "data")
	if response.Code != http.StatusOK {
		t.Fatalf("dashboard data: %d %s", response.Code, response.Body.String())
	}
	var result struct {
		Records []map[string]string `json:"records"`
	}
	if err := json.Unmarshal(response.Body.Bytes(), &result); err != nil {
		t.Fatal(err)
	}
	if len(result.Records) != 3 || len(result.Records[0]) != 20 {
		t.Fatalf("unexpected dashboard dimensions: %v", result.Records)
	}
	for field, want := range map[string]string{
		"ageMonths": "0", "sex": "P", "weightKg": "4.5", "district": "",
		"county": "Toba", "waterSource": "PDAM", "diarrheaStatus": "Diare", "diagnosisDate": "02/07/2025",
	} {
		if got, exists := result.Records[0][field]; !exists || got != want {
			t.Errorf("field %s: got %q, want %q", field, got, want)
		}
	}
	if result.Records[1]["diagnosisDate"] != "April" || result.Records[1]["weightKg"] != "" ||
		result.Records[1]["diarrheaStatus"] != "Tidak Diare" || result.Records[2]["diagnosisDate"] != "" {
		t.Fatalf("unexpected partial dates or missing values: %v", result.Records)
	}

	status := dashboardRequest(t, path, "status")
	var info struct {
		Status           string `json:"status"`
		RecordCount      int    `json:"recordCount"`
		DuplicateIDCount int    `json:"duplicateIdCount"`
	}
	if err := json.Unmarshal(status.Body.Bytes(), &info); err != nil {
		t.Fatal(err)
	}
	if status.Code != http.StatusOK || info.Status != "connected" || info.RecordCount != len(result.Records) || info.DuplicateIDCount != 1 {
		t.Fatalf("unexpected dashboard status: %+v", info)
	}
}

func TestDashboardResponsesExcludeBalitaIdentifiers(t *testing.T) {
	path := testWarehouse(t)
	identifierKey := regexp.MustCompile(`(?i)"(?:id|id[ _-]?balita|balita[ _-]?(?:id|key))"\s*:`)
	for _, endpoint := range []string{"data", "status", "kpi"} {
		t.Run(endpoint, func(t *testing.T) {
			response := dashboardRequest(t, path, endpoint)
			if response.Code != http.StatusOK {
				t.Fatalf("dashboard %s: want HTTP 200, got %d", endpoint, response.Code)
			}
			if identifierKey.Match(response.Body.Bytes()) || strings.Contains(response.Body.String(), dashboardFixtureID) {
				t.Fatalf("dashboard %s exposes a balita identifier", endpoint)
			}
			var payload map[string]json.RawMessage
			if err := json.Unmarshal(response.Body.Bytes(), &payload); err != nil {
				t.Fatal(err)
			}
			if endpoint == "data" {
				var records []json.RawMessage
				if err := json.Unmarshal(payload["records"], &records); err != nil || len(records) != 3 {
					t.Fatalf("test must inspect all three observations, got %d: %v", len(records), err)
				}
			} else if _, exists := payload["records"]; exists {
				t.Fatalf("dashboard %s must only return a summary", endpoint)
			}
		})
	}
}

func TestDashboardKPIReturnsScopedSummary(t *testing.T) {
	path := testWarehouse(t)
	tests := []struct {
		name, query string
		want        map[string]any
	}{
		{
			name: "all observations",
			want: map[string]any{
				"recordCount": 3.0, "uniqueBalita": 1.0, "duplicateIdCount": 1.0,
				"completeDiagnosisDates": 1.0, "averageAge": 5.0 / 3.0, "averageWeight": 4.5,
				"diarrheaCount": 1.0, "nonDiarrheaCount": 2.0, "diarrheaDenominator": 3.0,
				"diarrheaPercent": 100.0 / 3.0,
			},
		},
		{
			name:  "period and dashboard filters",
			query: "?period=30+hari&county=Toba&district=__missing_location__&ageGroup=0%E2%80%935+bulan&sex=P&search=TOBA",
			want: map[string]any{
				"recordCount": 1.0, "uniqueBalita": 1.0, "duplicateIdCount": 0.0,
				"completeDiagnosisDates": 1.0, "averageAge": 0.0, "averageWeight": 4.5,
				"diarrheaCount": 1.0, "nonDiarrheaCount": 0.0, "diarrheaDenominator": 1.0,
				"diarrheaPercent": 100.0,
			},
		},
		{
			name:  "empty scope has null averages and proportion",
			query: "?search=%25",
			want: map[string]any{
				"recordCount": 0.0, "uniqueBalita": 0.0, "duplicateIdCount": 0.0,
				"completeDiagnosisDates": 0.0, "averageAge": nil, "averageWeight": nil,
				"diarrheaCount": 0.0, "nonDiarrheaCount": 0.0, "diarrheaDenominator": 0.0,
				"diarrheaPercent": nil,
			},
		},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			response := dashboardRequest(t, path, "kpi"+test.query)
			if response.Code != http.StatusOK {
				t.Fatalf("dashboard KPI: %d %s", response.Code, response.Body.String())
			}
			var summary map[string]any
			if err := json.Unmarshal(response.Body.Bytes(), &summary); err != nil {
				t.Fatal(err)
			}
			for key, want := range test.want {
				if got, ok := summary[key]; !ok || got != want {
					t.Errorf("%s: got %v, want %v", key, got, want)
				}
			}
		})
	}
}

func TestDashboardKPIRejectsInvalidFilters(t *testing.T) {
	path := testWarehouse(t)
	for _, field := range []string{"ageGroup", "sex", "period"} {
		response := dashboardRequest(t, path, "kpi?"+field+"=unknown")
		if response.Code != http.StatusBadRequest || !strings.Contains(response.Body.String(), field) {
			t.Errorf("invalid %s: %d %s", field, response.Code, response.Body.String())
		}
	}
}

func TestWarehouseUnavailable(t *testing.T) {
	path := filepath.Join(t.TempDir(), "missing.db")
	for _, endpoint := range []string{"status", "data", "kpi"} {
		response := dashboardRequest(t, path, endpoint)
		if response.Code != http.StatusServiceUnavailable || !strings.Contains(response.Body.String(), "WAREHOUSE_DB") {
			t.Fatalf("missing warehouse: %d %s", response.Code, response.Body.String())
		}
		if _, err := os.Stat(path); !os.IsNotExist(err) {
			t.Fatal("API must not create a missing warehouse")
		}
	}
	db, err := sql.Open("sqlite", path)
	if err != nil {
		t.Fatal(err)
	}
	defer db.Close()
	if _, err := db.Exec("CREATE TABLE Fact_ObservasiBalita (observasi_key INTEGER PRIMARY KEY)"); err != nil {
		t.Fatal(err)
	}
	for _, endpoint := range []string{"status", "data", "kpi"} {
		response := dashboardRequest(t, path, endpoint)
		if response.Code != http.StatusServiceUnavailable || !strings.Contains(response.Body.String(), "skema") {
			t.Fatalf("incomplete warehouse: %d %s", response.Code, response.Body.String())
		}
	}
}

func TestCORSAllowsConfiguredFrontend(t *testing.T) {
	handler := newTestHandler(t, "http://localhost:8000", "http://localhost:5173")
	response := httptest.NewRecorder()
	request := httptest.NewRequest(http.MethodOptions, "/api/predict", nil)
	request.Header.Set("Origin", "http://localhost:5173")
	request.Header.Set("Access-Control-Request-Method", "POST")
	request.Header.Set("Access-Control-Request-Headers", "content-type")

	handler.ServeHTTP(response, request)

	if response.Code != http.StatusNoContent {
		t.Fatalf("expected status %d, got %d", http.StatusNoContent, response.Code)
	}
	if got := response.Header().Get("Access-Control-Allow-Origin"); got != "http://localhost:5173" {
		t.Fatalf("unexpected allowed origin: %q", got)
	}
	if got := response.Header().Get("Access-Control-Allow-Methods"); got != "GET, POST, OPTIONS" {
		t.Fatalf("unexpected allowed methods: %q", got)
	}

	response = httptest.NewRecorder()
	request = httptest.NewRequest(http.MethodOptions, "/api/dashboard/data", nil)
	request.Header.Set("Origin", "http://127.0.0.1:5173")
	request.Header.Set("Access-Control-Request-Method", "GET")
	handler.ServeHTTP(response, request)
	if got := response.Header().Get("Access-Control-Allow-Origin"); got != "http://127.0.0.1:5173" {
		t.Fatalf("unexpected loopback allowed origin: %q", got)
	}
}

func newTestHandler(t *testing.T, modelURL, frontendURL string) http.Handler {
	t.Helper()
	mux := http.NewServeMux()
	mux.HandleFunc("/health", api.Health)
	if err := api.RegisterRoutes(mux, modelURL); err != nil {
		t.Fatalf("register routes: %v", err)
	}
	return middleware.CORS(frontendURL, mux)
}
