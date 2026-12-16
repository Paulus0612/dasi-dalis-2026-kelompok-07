package main

import (
	"crypto/rand"
	"crypto/sha256"
	"crypto/subtle"
	_ "embed"
	"html/template"
	"net/http"
	"strings"
	"sync"
	"time"
)

const (
	sessionName = "__Host-dashboard"
	sessionTTL  = 8 * time.Hour
)

//go:embed login.html
var loginHTML string

var loginPage = template.Must(template.New("login").Parse(loginHTML))

// The volume-backed Railway service has one replica. Restarting it revokes all sessions.
type sessions struct {
	mu      sync.Mutex
	expires map[string]time.Time
}

func (s *sessions) valid(token string) bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	return time.Now().Before(s.expires[token])
}

func (s *sessions) replace(w http.ResponseWriter, old string, login bool) {
	cookie := &http.Cookie{
		Name: sessionName, Path: "/", Secure: true, HttpOnly: true,
		SameSite: http.SameSiteLaxMode, MaxAge: -1,
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	delete(s.expires, old)
	if login {
		now := time.Now()
		for token, expiry := range s.expires {
			if !now.Before(expiry) {
				delete(s.expires, token)
			}
		}
		cookie.Value = rand.Text()
		cookie.MaxAge = int(sessionTTL.Seconds())
		s.expires[cookie.Value] = now.Add(sessionTTL)
	}
	http.SetCookie(w, cookie)
}

func showLogin(w http.ResponseWriter, status int, message string) {
	nonce := rand.Text()
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	w.Header().Set("Content-Security-Policy", "default-src 'none'; style-src 'nonce-"+nonce+"'; script-src 'nonce-"+nonce+"'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'; img-src data:")
	w.WriteHeader(status)
	_ = loginPage.Execute(w, struct{ Message, Nonce string }{message, nonce})
}

func protected(password string, next http.Handler) http.Handler {
	want := sha256.Sum256([]byte(password))
	store := sessions{expires: make(map[string]time.Time)}
	guard := http.NewCrossOriginProtection()
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("X-Frame-Options", "DENY")
		w.Header().Set("Referrer-Policy", "same-origin")
		if guard.Check(r) != nil {
			http.Error(w, "Permintaan lintas situs ditolak.", http.StatusForbidden)
			return
		}
		var token string
		if cookie, err := r.Cookie(sessionName); err == nil {
			token = cookie.Value
		}
		switch r.URL.Path {
		case "/login":
			if r.Method == http.MethodGet {
				if !r.URL.Query().Has("expired") && store.valid(token) {
					http.Redirect(w, r, "/", http.StatusSeeOther)
					return
				}
				message := ""
				if r.URL.Query().Has("check") {
					message = "Cookie sesi tidak tersimpan. Izinkan cookie untuk situs ini, lalu masuk lagi."
				} else if r.URL.Query().Has("expired") {
					message = "Sesi Anda berakhir. Silakan masuk lagi."
				}
				showLogin(w, http.StatusOK, message)
				return
			}
			if r.Method != http.MethodPost {
				w.WriteHeader(http.StatusMethodNotAllowed)
				return
			}
			r.Body = http.MaxBytesReader(w, r.Body, 4096)
			if err := r.ParseForm(); err != nil {
				showLogin(w, http.StatusBadRequest, "Formulir tidak dapat dibaca. Silakan coba lagi.")
				return
			}
			supplied := r.PostForm.Get("password")
			if password == strings.TrimSpace(password) {
				supplied = strings.TrimSpace(supplied)
			}
			got := sha256.Sum256([]byte(supplied))
			if subtle.ConstantTimeCompare(got[:], want[:]) != 1 || r.PostForm.Get("username") != "team" {
				showLogin(w, http.StatusUnauthorized, "Nama pengguna atau kata sandi salah. Periksa kembali dan coba lagi.")
				return
			}
			store.replace(w, token, true)
			http.Redirect(w, r, "/login?check", http.StatusSeeOther)
			return
		case "/logout":
			if r.Method != http.MethodPost {
				w.WriteHeader(http.StatusMethodNotAllowed)
				return
			}
			store.replace(w, token, false)
			http.Redirect(w, r, "/login", http.StatusSeeOther)
			return
		}
		if !store.valid(token) {
			if r.Method == http.MethodGet && (r.URL.Path == "/" || r.URL.Path == "/index.html") {
				http.Redirect(w, r, "/login", http.StatusSeeOther)
				return
			}
			w.Header().Set("Content-Type", "application/json")
			w.WriteHeader(http.StatusUnauthorized)
			_, _ = w.Write([]byte(`{"error":"Silakan masuk kembali."}`))
			return
		}
		r.Header.Del("Authorization")
		r.Header.Del("Cookie")
		next.ServeHTTP(w, r)
	})
}
