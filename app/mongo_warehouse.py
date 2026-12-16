"""MongoDB is authoritative. Publish validated SQLite snapshots for the Go queries."""

import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from time import monotonic

from pymongo import MongoClient, timeout
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern

from etl.load.load import STAR_SCHEMA_PATH, STAR_SCHEMA_TABLES, load_star_schema

DATABASE = "dasi_dalis_07"
FACT = STAR_SCHEMA_TABLES[0]
CACHE_SECONDS = 10


def read_source(path: Path):
    """Use one consistent read-only transaction and retain the original keys."""
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as sql:
        sql.row_factory = sqlite3.Row
        sql.execute("BEGIN")
        if sql.execute("PRAGMA quick_check").fetchone()[0] != "ok" or sql.execute(
            "PRAGMA foreign_key_check"
        ).fetchone():
            raise ValueError("Warehouse sumber tidak valid.")
        return {
            name: [{"_id": row[0], **dict(row)} for row in sql.execute(f'SELECT * FROM "{name}"')]
            for name in STAR_SCHEMA_TABLES
        }


def write_snapshot(path: Path, tables):
    """Rebuild only the query cache. Validate keys and joins before replacing it."""
    with TemporaryDirectory(dir=path.parent) as staging:
        temporary = Path(staging) / "snapshot.db"
        with closing(sqlite3.connect(temporary)) as sql:
            sql.execute("PRAGMA foreign_keys=ON")
            sql.executescript(STAR_SCHEMA_PATH.read_text(encoding="utf-8"))
            for name in reversed(STAR_SCHEMA_TABLES):
                columns = [row[1] for row in sql.execute(f'PRAGMA table_info("{name}")')]
                if any(row.get(columns[0]) != row["_id"] for row in tables[name]):
                    raise ValueError("Kunci dokumen MongoDB tidak sesuai dengan skema.")
                placeholders = ",".join(":" + col for col in columns)
                sql.executemany(f'INSERT INTO "{name}" VALUES ({placeholders})', tables[name])
            sql.commit()
        temporary.replace(path)


class MongoWarehouse:
    def __init__(self, db, cache: Path):
        self.db = db
        self.cache = cache
        self.lock = Lock()
        self.valid_until = 0.0

    @classmethod
    def from_env(cls, cache: Path):
        uri = os.environ["MONGODB_URI"].strip()
        if not uri.startswith("mongodb+srv://"):
            raise ValueError("Gunakan URI SRV dari MongoDB Atlas.")
        client = MongoClient(uri, tls=True, serverSelectionTimeoutMS=10000, maxPoolSize=5)
        return cls(client[DATABASE], cache)

    def _publish(self, tables, *, initial):
        def commit(session):
            for name in STAR_SCHEMA_TABLES:
                collection = self.db[name]
                if initial:
                    if collection.find_one({}, {"_id": 1}, session=session) is not None:
                        raise ValueError("Impor dibatalkan. Koleksi Atlas sudah berisi data.")
                else:
                    collection.delete_many({}, session=session)
                if tables[name]:
                    collection.insert_many(tables[name], session=session)

        with timeout(50), self.db.client.start_session() as session:
            session.with_transaction(
                commit, read_concern=ReadConcern("snapshot"),
                write_concern=WriteConcern("majority"),
            )
        self.valid_until = 0

    def initialize(self, source: Path | None = None):
        """Explicit first migration only. Never replace a populated warehouse."""
        tables = read_source(source) if source else {name: [] for name in STAR_SCHEMA_TABLES}
        if source and not tables[FACT]:
            raise ValueError("Warehouse sumber kosong.")
        with TemporaryDirectory() as staging:
            write_snapshot(Path(staging) / "verify.db", tables)
        existing = set(self.db.list_collection_names())
        if existing.difference(STAR_SCHEMA_TABLES):
            raise ValueError("Nama database sudah dipakai aplikasi lain.")
        for name in existing:
            if self.db[name].find_one({}, {"_id": 1}) is not None:
                raise ValueError("Impor dibatalkan. Koleksi Atlas sudah berisi data.")
        for name in STAR_SCHEMA_TABLES:
            if name not in existing:
                self.db.create_collection(name)
        self.db["Dim_Balita"].create_index("id_balita", unique=True)
        for key in ("balita_key", "wilayah_key", "waktu_key", "faktor_key"):
            self.db[FACT].create_index(key)
        if source:
            self._publish(tables, initial=True)
        for name, rows in tables.items():
            if self.db[name].count_documents({}) != len(rows):
                raise ValueError("Jumlah dokumen Atlas berbeda dari sumber.")
        return {name: len(rows) for name, rows in tables.items()}

    def refresh(self):
        with self.lock:
            if monotonic() < self.valid_until and self.cache.is_file():
                return
            with timeout(18), self.db.client.start_session(snapshot=True) as session:
                tables = {
                    name: list(self.db[name].find({}, session=session, batch_size=10000))
                    for name in STAR_SCHEMA_TABLES
                }
            if not tables[FACT] and not set(STAR_SCHEMA_TABLES).issubset(self.db.list_collection_names()):
                raise ValueError("Koleksi warehouse Atlas belum disiapkan.")
            write_snapshot(self.cache, tables)
            self.valid_until = monotonic() + CACHE_SECONDS

    def load_csv(self, path: Path):
        with self.lock, TemporaryDirectory() as staging:
            source = Path(staging) / "upload.db"
            result = load_star_schema(source_path=path, database_path=source)
            self._publish(read_source(source), initial=False)
            return result
