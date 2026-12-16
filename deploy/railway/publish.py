"""Create the Railway service and optionally import the approved CSV over HTTPS."""

import argparse
import csv
import http.client
from http.cookies import SimpleCookie
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import time
from urllib.parse import urlencode


ROOT = Path(__file__).resolve().parents[2]
CSV = ROOT / "data/processed/warehouse.csv"
if not CSV.is_file():
    CSV = ROOT / "data/processed/dataset_diare_balita_final_clean.csv"
PROJECT = "dasi-dalis-2026-kelompok-07"
SERVICE = "dashboard"
CLI = ["npx.cmd" if os.name == "nt" else "npx", "-y", "@railway/cli@5.84.0"]


def railway(*args, **kwargs):
    return subprocess.run([*CLI, *args], cwd=ROOT, check=True, **kwargs)


def query(*args):
    return json.loads(railway(*args, "--json", stdout=subprocess.PIPE).stdout)


def create(workspace):
    try:
        account = query("whoami")
    except subprocess.CalledProcessError:
        railway("login")
        account = query("whoami")
    workspaces = account["workspaces"]
    if not workspace and len(workspaces) == 1:
        workspace = workspaces[0]["id"]
    if workspace not in [item["id"] for item in workspaces]:
        for item in workspaces:
            print(item["name"], item["id"])
        raise SystemExit("Pilih workspace dengan --workspace ID.")
    # Do not replace an existing link or change an existing service's password.
    linked = subprocess.run([*CLI, "status", "--json"], cwd=ROOT, capture_output=True)
    if linked.returncode == 0:
        raise SystemExit("Folder sudah terhubung ke Railway. Periksa railway status.")
    if b"no linked project" not in (linked.stdout + linked.stderr).lower():
        raise SystemExit("Gagal memeriksa tautan proyek. Periksa railway status.")
    npm = "npm.cmd" if os.name == "nt" else "npm"
    subprocess.run([npm, "ci", "--prefix", ".railway", "--ignore-scripts"], cwd=ROOT, check=True)
    railway("init", "--name", PROJECT, "--workspace", workspace, "--json")
    # The IaC file defines the service, Docker build, health check and volume.
    railway("config", "apply", "--yes")
    railway("service", "link", SERVICE)
    railway("variable", "set", "DASHBOARD_PASSWORD", "--stdin", "--skip-deploys",
            "--service", SERVICE, input=secrets.token_urlsafe(32).encode(), stdout=subprocess.DEVNULL)
    railway("variable", "set", "PORT=8080", "--skip-deploys", "--service", SERVICE)
    railway("up", "--service", SERVICE, "--detach")
    railway("domain", "--service", SERVICE, "--port", "8080", "--json")


def verify(import_csv):
    variables = query("variable", "list", "--service", SERVICE)
    domain = variables.get("RAILWAY_PUBLIC_DOMAIN", "")
    if (variables.get("RAILWAY_PROJECT_NAME") != PROJECT
            or variables.get("RAILWAY_SERVICE_NAME") != SERVICE
            or not re.fullmatch(r"[a-z0-9-]+\.up\.railway\.app", domain)):
        raise SystemExit("Periksa nama proyek, layanan, dan domain publik Railway.")
    cookie = ""

    def request(path, body=None, login=True):
        connection = http.client.HTTPSConnection(domain, timeout=60)
        headers = {"Cookie": cookie} if login else {}
        if body is not None:
            headers["Content-Type"] = "application/octet-stream"
        try:
            connection.request("POST" if body else "GET", path, body, headers)
            response = connection.getresponse()
            if not login:
                return response.status
            if response.status != 200:
                raise SystemExit(f"{path}: HTTP {response.status}")
            return json.loads(response.read())
        finally:
            connection.close()

    print(f"https://{domain}")
    for _ in range(60):
        try:
            if request("/health", login=False) == 200:
                break
        except (OSError, http.client.HTTPException):
            pass
        time.sleep(5)
    else:
        raise SystemExit("Layanan belum siap. Periksa railway logs.")
    if (request("/", login=False) != 303
            or request("/api/dashboard/status", login=False) != 401):
        raise SystemExit("Pemeriksaan autentikasi gagal. Impor dibatalkan.")
    connection = http.client.HTTPSConnection(domain, timeout=30)
    try:
        form = urlencode({"username": "team", "password": variables["DASHBOARD_PASSWORD"]})
        connection.request("POST", "/login", form, {
            "Content-Type": "application/x-www-form-urlencoded",
            "Origin": f"https://{domain}",
        })
        response = connection.getresponse()
        cookies = SimpleCookie(response.getheader("Set-Cookie", ""))
        if response.status != 303 or "__Host-dashboard" not in cookies:
            raise SystemExit("Login dashboard gagal. Periksa DASHBOARD_PASSWORD.")
        cookie = "__Host-dashboard=" + cookies["__Host-dashboard"].value
    finally:
        connection.close()
    status = request("/api/dashboard/status")
    if import_csv and status["recordCount"] == 0:
        with CSV.open(encoding="utf-8-sig", newline="") as source:
            expected = sum(1 for _ in csv.DictReader(source))
        result = request("/api/data-management/load?format=csv", CSV.read_bytes())
        status = request("/api/dashboard/status")
        if not expected or expected != result["rows_loaded"] or expected != status["recordCount"]:
            raise SystemExit("Jumlah baris hasil impor berbeda dari CSV.")
    elif import_csv:
        print("Warehouse sudah berisi data. Impor dilewati.")
    print("Warehouse:", status["warehouse"], status["recordCount"], "observasi")
    print("Model:", request("/api/model-info")["nama_model"])
    print("Login dengan team. Lihat DASHBOARD_PASSWORD pada Variables layanan dashboard.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", help="Railway workspace ID")
    parser.add_argument("--verify-only", action="store_true", help="Use the linked deployment")
    parser.add_argument("--import-csv", action="store_true", help="Import only if empty")
    args = parser.parse_args()
    if not args.verify_only:
        create(args.workspace)
    verify(args.import_csv)
