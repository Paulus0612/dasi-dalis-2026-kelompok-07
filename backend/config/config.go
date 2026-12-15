package config

import (
	"os"
	"path/filepath"
	"strings"
)

const (
	defaultModelURL    = "http://localhost:8000"
	defaultFrontendURL = "http://localhost:5173"
)

type Config struct {
	ModelURL    string
	FrontendURL string
	WarehouseDB string
}

func Load() Config {
	return Config{
		ModelURL:    envOrDefault("MODEL_URL", defaultModelURL),
		FrontendURL: envOrDefault("FRONTEND_URL", defaultFrontendURL),
		WarehouseDB: envOrDefault("WAREHOUSE_DB", defaultWarehouseDB()),
	}
}

func envOrDefault(key, fallback string) string {
	if value := strings.TrimSpace(os.Getenv(key)); value != "" {
		return value
	}
	return fallback
}

func defaultWarehouseDB() string {
	// Keep the same target even when the first ETL load runs after Go starts.
	if cwd, err := os.Getwd(); err == nil && filepath.Base(cwd) == "backend" {
		return "../data/warehouse.db"
	}
	return "data/warehouse.db"
}
