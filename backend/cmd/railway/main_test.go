package main

import (
	"net/http"
	"net/http/httptest"
	"net/url"
	"strings"
	"testing"
	"time"
)

func TestProtected(t *testing.T) {
	const password = "test-password-for-this-handler"
	handler := protected(password, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Authorization") != "" || r.Header.Get("Cookie") != "" {
			t.Error("dashboard credentials reached model or API")
		}
		w.WriteHeader(http.StatusNoContent)
	}))
	const site = "https://dashboard.example"
	const other = "https://other.example"
	request := func(method, path, pass, origin string, cookie *http.Cookie, status int) *httptest.ResponseRecorder {
		t.Helper()
		body := url.Values{"username": {"team"}, "password": {pass}}.Encode()
		r := httptest.NewRequest(method, site+path, strings.NewReader(body))
		r.Header.Set("Content-Type", "application/x-www-form-urlencoded")
		r.Header.Set("Origin", origin)
		if cookie != nil {
			r.AddCookie(cookie)
		}
		// A browser can keep sending a cached Basic header after the migration.
		r.SetBasicAuth("team", password)
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, r)
		if w.Code != status || w.Header().Get("Cache-Control") != "no-store" || w.Header().Get("WWW-Authenticate") != "" {
			t.Fatalf("%s %s: got %d, expected %d, no-store and no Basic challenge", method, path, w.Code, status)
		}
		return w
	}
	if request("GET", "/", "", site, nil, 303).Header().Get("Location") != "/login" {
		t.Fatal("missing login redirect")
	}
	request("GET", "/login", "", site, nil, 200)
	request("GET", "/api/dashboard/data", "", site, nil, 401)
	request("POST", "/api/data-management/load", "", site, nil, 401)
	request("POST", "/login", password, other, nil, 403)
	failed := request("POST", "/login", "incorrect", site, nil, 401)
	if !strings.Contains(failed.Body.String(), "sandi salah") || len(failed.Result().Cookies()) != 0 {
		t.Fatal("wrong password must show a message without starting a session")
	}
	success := request("POST", "/login", " "+password+" ", site, nil, 303)
	cookies := success.Result().Cookies()
	if len(cookies) != 1 || !cookies[0].HttpOnly || !cookies[0].Secure || cookies[0].MaxAge != 28800 ||
		cookies[0].Path != "/" || cookies[0].SameSite != http.SameSiteLaxMode {
		t.Fatal("session cookie missing or incorrect")
	}
	cookie := cookies[0]
	check := success.Header().Get("Location")
	if !strings.Contains(request("GET", check, "", site, nil, 200).Body.String(), "Cookie sesi") {
		t.Fatal("a blocked cookie must show a message instead of redirecting again")
	}
	if request("GET", check, "", site, cookie, 303).Header().Get("Location") != "/" {
		t.Fatal("session did not reach dashboard")
	}
	for _, path := range []string{"/", "/assets/app.js", "/api/dashboard/data", "/api/dashboard/kpi", "/"} {
		request("GET", path, "", site, cookie, 204)
	}
	request("POST", "/api/data-management/load", "", other, cookie, 403)
	request("POST", "/api/data-management/load", "", site, cookie, 204)
	request("POST", "/logout", "", other, cookie, 403)
	request("POST", "/logout", "", site, cookie, 303)
	request("GET", "/api/dashboard/data", "", site, cookie, 401)
}

func TestExpiredSession(t *testing.T) {
	store := sessions{expires: map[string]time.Time{"old": time.Now().Add(-time.Second)}}
	if store.valid("old") || store.valid("unknown") {
		t.Fatal("expired or unknown session accepted")
	}
}

func TestMongoSnapshot(t *testing.T) {
	calls := 0
	model := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		calls++
		if r.Method != "POST" || r.URL.Path != "/internal/warehouse/refresh" || r.Header.Get("Cookie") != "" {
			t.Error("unexpected snapshot request")
		}
		if calls > 1 {
			w.WriteHeader(503)
		}
	}))
	defer model.Close()
	handler := withMongoSnapshot(model.URL, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(204)
	}))
	for _, tc := range []struct {
		path   string
		status int
	}{{"/", 204}, {"/api/dashboard/kpi", 204}, {"/api/dashboard/data", 503}, {"/api/predict", 204}} {
		req := httptest.NewRequest("GET", tc.path, nil)
		req.Header.Set("Cookie", "private=session")
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, req)
		if w.Code != tc.status {
			t.Fatalf("%s returned %d", tc.path, w.Code)
		}
	}
	if calls != 2 {
		t.Fatal("only dashboard reads should refresh")
	}
}
