package api

import (
	"fmt"
	"net/http"
	"net/http/httputil"
	"net/url"
	"path"
	"path/filepath"
	"strings"

	"github.com/bnsrsrg03/da-ds-2026-kelompok-07/backend/config"
)

func RegisterRoutes(mux *http.ServeMux, modelURL string, warehousePaths ...string) error {
	target, err := url.Parse(modelURL)
	if err != nil {
		return fmt.Errorf("parse model URL: %w", err)
	}
	if (target.Scheme != "http" && target.Scheme != "https") || target.Host == "" {
		return fmt.Errorf("model URL must be an absolute HTTP or HTTPS URL")
	}

	mux.Handle("POST /api/predict", proxyTo(target, "/predict"))
	mux.Handle("GET /api/model-info", proxyTo(target, "/model-info"))
	mux.Handle("POST /api/data-management/preprocess", proxyTo(target, "/api/data-management/preprocess"))
	mux.Handle("POST /api/data-management/load", proxyTo(target, "/api/data-management/load"))
	var warehousePath string
	if len(warehousePaths) > 0 && strings.TrimSpace(warehousePaths[0]) != "" {
		warehousePath = warehousePaths[0]
	} else {
		warehousePath = config.Load().WarehouseDB
	}
	warehousePath, err = filepath.Abs(warehousePath)
	if err != nil {
		return fmt.Errorf("resolve warehouse path: %w", err)
	}
	mux.Handle("GET /api/dashboard/data", warehouseHandler(warehousePath, dashboardData))
	mux.Handle("GET /api/dashboard/status", warehouseHandler(warehousePath, dashboardStatus))
	mux.Handle("GET /api/dashboard/kpi", dashboardKPIHandler(warehousePath))
	return nil
}

func Health(w http.ResponseWriter, _ *http.Request) {
	w.Header().Set("Content-Type", "application/json")
	_, _ = w.Write([]byte(`{"status":"ok"}`))
}

func proxyTo(target *url.URL, endpoint string) http.Handler {
	proxy := &httputil.ReverseProxy{
		Rewrite: func(request *httputil.ProxyRequest) {
			request.SetURL(target)
			request.Out.URL.Path = path.Join(strings.TrimRight(target.Path, "/"), endpoint)
			request.Out.URL.RawPath = ""
		},
	}
	return proxy
}
