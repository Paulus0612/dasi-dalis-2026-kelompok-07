"""Initialize a mounted warehouse once and supervise the API and model."""

import os
import signal
import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path


DATA = Path("/app/data")
DB = DATA / "warehouse.db"


def prepare_warehouse():
    if os.environ.get("RAILWAY_VOLUME_MOUNT_PATH") != str(DATA) or not DATA.is_mount():
        raise SystemExit("Pasang volume persisten Railway di /app/data.")
    os.umask(0o077)
    if os.getuid() == 0:
        # Railway mounts new volumes as root. Run both servers without root.
        os.chown(DATA, 10001, 10001)
        os.setgroups([])
        os.setgid(10001)
        os.setuid(10001)
    if os.environ.get("WAREHOUSE_BACKEND", "sqlite") == "mongodb":
        if not os.environ.get("MONGODB_URI"):
            raise SystemExit("MONGODB_URI belum disetel.")
        os.environ["WAREHOUSE_DB"] = "/tmp/dashboard-atlas.db"
        return
    if os.environ.get("WAREHOUSE_BACKEND", "sqlite") != "sqlite":
        raise SystemExit("WAREHOUSE_BACKEND harus sqlite atau mongodb.")
    os.environ["WAREHOUSE_DB"] = str(DB)
    if not DB.exists():
        staged = DATA / ".initial.db"
        staged.unlink(missing_ok=True)
        with closing(sqlite3.connect(staged)) as db:
            db.executescript(Path("warehouse/ddl/schema.sql").read_text(encoding="utf-8"))
        staged.replace(DB)
    with closing(sqlite3.connect(DB.as_uri() + "?mode=rw", uri=True)) as db:
        if db.execute("PRAGMA quick_check").fetchone() != ("ok",):
            raise SystemExit("Pemeriksaan integritas SQLite gagal.")
        db.execute("SELECT 1 FROM Fact_ObservasiBalita LIMIT 1")
    print("Warehouse siap.")


def stop(*_):
    raise SystemExit(0)


def migrate_warehouse():
    """One-time cutover from the mounted production file, before accepting writes."""
    if os.environ.get("MONGODB_BOOTSTRAP") != "1":
        return
    from app.mongo_warehouse import MongoWarehouse, read_source

    store = None
    try:
        store = MongoWarehouse.from_env(Path("/tmp/dashboard-atlas.db"))
        counts = store.initialize(DB)
        store.refresh()
        if read_source(DB) != read_source(store.cache):
            raise ValueError("Hasil migrasi tidak sama dengan sumber.")
        print("Migrasi MongoDB selesai.", counts)
    except Exception as exc:
        # Never log a URI, document, or connection arguments. A failed initial
        # import must leave the existing service and its volume usable.
        print("Migrasi MongoDB dibatalkan.", type(exc).__name__, getattr(exc, "code", None))
        return
    finally:
        if store is not None:
            store.db.client.close()
    os.environ["WAREHOUSE_BACKEND"] = "mongodb"
    os.environ["WAREHOUSE_DB"] = str(store.cache)


def main():
    prepare_warehouse()
    if os.environ.get("WAREHOUSE_BACKEND", "sqlite") == "sqlite":
        migrate_warehouse()
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    children = []
    try:
        dashboard_env = os.environ.copy()
        dashboard_env.pop("MONGODB_URI", None)
        children.append(subprocess.Popen(["./dashboard"], env=dashboard_env))
        os.environ.pop("DASHBOARD_PASSWORD", None)
        children.append(subprocess.Popen([
            "uvicorn", "app.model.main:app", "--host", "127.0.0.1",
            "--port", "8000", "--no-access-log",
        ]))
        pid, status = os.wait()
        raise SystemExit(f"Layanan {pid} berhenti (status {os.waitstatus_to_exitcode(status)}).")
    finally:
        for child in children:
            child.terminate()
        for child in children:
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == "__main__":
    main()
