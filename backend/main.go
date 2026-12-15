package main

import (
	"log"
	"net"
	"net/http"
	"os"

	"github.com/bnsrsrg03/da-ds-2026-kelompok-07/backend/api"
	"github.com/bnsrsrg03/da-ds-2026-kelompok-07/backend/config"
	"github.com/bnsrsrg03/da-ds-2026-kelompok-07/backend/middleware"
)

func main() {
	cfg := config.Load()
	mux := http.NewServeMux()
	mux.HandleFunc("/health", api.Health)
	if err := api.RegisterRoutes(mux, cfg.ModelURL, cfg.WarehouseDB); err != nil {
		log.Fatal(err)
	}

	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}

	host := os.Getenv("HOST")
	if host == "" {
		host = "127.0.0.1"
	}
	address := net.JoinHostPort(host, port)
	listener, err := net.Listen("tcp", address)
	if err != nil {
		log.Fatalf("Backend gagal dimulai di %s. Periksa apakah backend sudah berjalan. %v", address, err)
	}
	log.Println("backend listening on http://" + address)
	log.Fatal(http.Serve(listener, middleware.CORS(cfg.FrontendURL, mux)))
}
