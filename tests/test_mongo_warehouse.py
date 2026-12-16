from contextlib import closing
import sqlite3
from unittest.mock import MagicMock

import pytest

from app.mongo_warehouse import FACT, MongoWarehouse, read_source, write_snapshot
from etl.load.load import STAR_SCHEMA_PATH, STAR_SCHEMA_TABLES


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "source.db"
    with closing(sqlite3.connect(path)) as db:
        db.executescript(STAR_SCHEMA_PATH.read_text(encoding="utf-8"))
        db.executescript("""
            INSERT INTO Dim_Balita VALUES (1, 'TEST-01', 'L');
            INSERT INTO Dim_Wilayah VALUES (2, 'Contoh', NULL);
            INSERT INTO Dim_Waktu VALUES (3, NULL, 8, NULL);
            INSERT INTO Dim_FaktorKesehatan(faktor_key) VALUES (4);
            INSERT INTO Fact_ObservasiBalita(
              observasi_key,balita_key,wilayah_key,waktu_key,faktor_key,status_diare,bb_kg
            ) VALUES (5,1,2,3,4,1,7.5);
        """)
    return path


def test_round_trip_and_invalid_join_do_not_overwrite_cache(tmp_path, source):
    tables = read_source(source)
    assert tables[FACT][0]["_id"] == 5
    cache = tmp_path / "cache.db"
    write_snapshot(cache, tables)
    assert read_source(cache) == tables
    tables[FACT][0]["balita_key"] = 88
    with pytest.raises(sqlite3.IntegrityError):
        write_snapshot(cache, tables)
    assert read_source(cache) == read_source(source)


def test_initial_load_refuses_existing_data(tmp_path, source):
    db = MagicMock()
    db.list_collection_names.return_value = [FACT]
    db[FACT].find_one.return_value = {"_id": 42}
    with pytest.raises(ValueError, match="berisi data"):
        MongoWarehouse(db, tmp_path / "cache.db").initialize(source)
    db[FACT].delete_many.assert_not_called()
    db[FACT].insert_many.assert_not_called()


def test_snapshot_reloads_after_cache_expiry(tmp_path, source):
    db = MagicMock()
    tables = read_source(source)
    collections = {name: MagicMock() for name in STAR_SCHEMA_TABLES}
    db.__getitem__.side_effect = collections.__getitem__
    for name, collection in collections.items():
        collection.find.return_value = tables[name]
    store = MongoWarehouse(db, tmp_path / "cache.db")
    store.refresh()
    tables[FACT][0]["bb_kg"] = 8.5
    store.refresh()
    assert read_source(store.cache)[FACT][0]["bb_kg"] == 7.5
    store.valid_until = 0
    store.refresh()
    assert read_source(store.cache)[FACT][0]["bb_kg"] == 8.5
