// Command railway serves the dashboard and API on one authenticated origin.
package main

import (
	"log"
	"net/http"
	"os"
	"strings"
	"time"

	"github.com/bnsrsrg03/da-ds-2026-kelompok-07/backend/api"
)

const modelURL = "http://127.0.0.1:8000"

// Only the internal model process holds the Atlas credentials. Refresh the
// read-only SQL snapshot before serving any dashboard query.
func withMongoSnapshot(model string, next http.Handler) http.Handler {
	client := &http.Client{Timeout: 25 * time.Second}
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if strings.HasPrefix(r.URL.Path, "/api/dashboard/") {
			req, err := http.NewRequestWithContext(r.Context(), http.MethodPost, model+"/internal/warehouse/refresh", nil)
			if err == nil {
				resp, fetchErr := client.Do(req)
				if fetchErr == nil {
					resp.Body.Close()
					if resp.StatusCode == http.StatusOK {
						next.ServeHTTP(w, r)
						return
					}
				}
			}
			w.Header().Set("Content-Type", "application/json")
			w.WriteHeader(http.StatusServiceUnavailable)
			_, _ = w.Write([]byte(`{"error":"Warehouse MongoDB tidak tersedia."}`))
			return
		}
		next.ServeHTTP(w, r)
	})
}

func main() {
	password := os.Getenv("DASHBOARD_PASSWORD")
	if len(password) < 20 {
		log.Fatal("DASHBOARD_PASSWORD harus berisi minimal 20 karakter.")
	}
	mux := http.NewServeMux()
	if err := api.RegisterRoutes(mux, modelURL, os.Getenv("WAREHOUSE_DB")); err != nil {
		log.Fatal(err)
	}
	mux.Handle("GET /", http.FileServer(http.Dir("/app/web")))

	public := http.NewServeMux()
	var dashboard http.Handler = mux
	if os.Getenv("WAREHOUSE_BACKEND") == "mongodb" {
		dashboard = withMongoSnapshot(modelURL, mux)
	}
	public.Handle("/", protected(password, dashboard))
	client := &http.Client{Timeout: 2 * time.Second}
	public.HandleFunc("GET /health", func(w http.ResponseWriter, r *http.Request) {
		resp, err := client.Get(modelURL + "/health")
		if err == nil {
			resp.Body.Close()
			if resp.StatusCode == http.StatusOK {
				api.Health(w, r)
				return
			}
		}
		http.Error(w, "Unavailable", http.StatusServiceUnavailable)
	})
	server := &http.Server{
		Addr:              "0.0.0.0:" + os.Getenv("PORT"),
		Handler:           public,
		ReadHeaderTimeout: 10 * time.Second,
		ReadTimeout:       60 * time.Second,
		IdleTimeout:       60 * time.Second,
	}
	log.Fatal(server.ListenAndServe())
}
