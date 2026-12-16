import csv
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd

from etl.load.load import (
    PROJECT_ROOT,
    _normalize_category,
    load_star_schema,
    load_to_sqlite,
)


DESTINATION_TYPES = {
    "ID BALITA": "string",
    "Umur (bulan)": "Int64",
    "BB (kg)": "Float64",
}


def make_dataframe(identifiers, ages, weights):
    return pd.DataFrame(
        {
            "ID BALITA": pd.Series(identifiers, dtype="string"),
            "Umur (bulan)": pd.Series(ages, dtype="Int64"),
            "BB (kg)": pd.Series(weights, dtype="Float64"),
        }
    )


class SQLiteLoadTests(unittest.TestCase):
    def test_normalizes_food_and_water_categories(self):
        food_mappings = {
            "ASI + pisang": "ASI + MPASI",
            "Nasi lembek + ikan": "Nasi/bubur + lauk",
            "Nasi + sayur bayam": "Nasi/bubur + lauk",
            "Nasi tim + sayur": "Nasi/bubur + lauk",
            "Bubur ayam": "Nasi/bubur + lauk",
            "Nasi + tempe": "Nasi/bubur + lauk",
            "Roti + susu formula": "Susu formula + MPASI",
            "Bubur susu": "Susu formula + MPASI",
            "ASI eksklusif": "ASI",
        }
        for source, expected in food_mappings.items():
            self.assertEqual(
                _normalize_category(
                    "Jenis makanan dalam 24 jam terakhir",
                    source,
                ),
                expected,
            )

        for canonical in (
            "ASI + MPASI",
            "Nasi/bubur + lauk",
            "Susu formula + MPASI",
            "ASI",
        ):
            self.assertEqual(
                _normalize_category(
                    "Jenis makanan dalam 24 jam terakhir",
                    canonical,
                ),
                canonical,
            )

        self.assertEqual(
            _normalize_category("Sumber Air", "Sumur"),
            "Air Sumur",
        )
        self.assertEqual(
            _normalize_category("Sumber Air", "Air Sumur"),
            "Air Sumur",
        )
        self.assertEqual(
            _normalize_category("Sumber Air", "Air sumur"),
            "Air Sumur",
        )
        self.assertEqual(
            _normalize_category("Sumber Air", "Air sumur terlindungi"),
            "Air Sumur",
        )
        self.assertEqual(
            _normalize_category("Sumber Air", "Air Sumur terlindungi"),
            "Air Sumur",
        )
        self.assertEqual(
            _normalize_category("Sumber Air", "PDAM"),
            "PDAM",
        )

    def test_replace_load_preserves_ids_and_missing_values(self):
        with TemporaryDirectory() as temporary_directory:
            database_path = Path(temporary_directory) / "warehouse.db"
            previous = make_dataframe(["old"], [10], [7.2])
            load_to_sqlite(
                previous,
                database_path,
                "dataset_balita",
                "ID BALITA",
                DESTINATION_TYPES,
            )
            dataframe = make_dataframe(["001", "002"], [12, 14], [8.5, pd.NA])

            result = load_to_sqlite(
                dataframe,
                database_path,
                "dataset_balita",
                "ID BALITA",
                DESTINATION_TYPES,
            )

            with closing(sqlite3.connect(database_path)) as connection:
                rows = connection.execute(
                    'SELECT "ID BALITA", "Umur (bulan)", "BB (kg)" '
                    'FROM "dataset_balita" ORDER BY "ID BALITA"'
                ).fetchall()
            self.assertEqual(result["rows_loaded"], 2)
            self.assertEqual(result["previous_rows_replaced"], 1)
            self.assertEqual(rows, [("001", 12, 8.5), ("002", 14, None)])

    def test_failed_replace_keeps_previous_table_intact(self):
        with TemporaryDirectory() as temporary_directory:
            database_path = Path(temporary_directory) / "warehouse.db"
            original = make_dataframe(["old"], [10], [7.2])
            load_to_sqlite(
                original,
                database_path,
                "dataset_balita",
                "ID BALITA",
                DESTINATION_TYPES,
            )
            duplicate_ids = make_dataframe(
                ["duplicate", "duplicate"], [11, 12], [7.3, 7.4]
            )

            with self.assertRaises(sqlite3.IntegrityError):
                load_to_sqlite(
                    duplicate_ids,
                    database_path,
                    "dataset_balita",
                    "ID BALITA",
                    DESTINATION_TYPES,
                )

            with closing(sqlite3.connect(database_path)) as connection:
                rows = connection.execute(
                    'SELECT "ID BALITA", "Umur (bulan)", "BB (kg)" '
                    'FROM "dataset_balita"'
                ).fetchall()
                staging_tables = connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' "
                    "AND name LIKE '__etl_staging_%'"
                ).fetchall()
            self.assertEqual(rows, [("old", 10, 7.2)])
            self.assertEqual(staging_tables, [])

    def test_rejects_unsafe_table_name(self):
        dataframe = make_dataframe(["001"], [12], [8.5])
        with TemporaryDirectory() as temporary_directory:
            with self.assertRaisesRegex(ValueError, "Invalid SQLite identifier"):
                load_to_sqlite(
                    dataframe,
                    Path(temporary_directory) / "warehouse.db",
                    "table; DROP TABLE data",
                    "ID BALITA",
                    DESTINATION_TYPES,
                )

    def test_reload_uses_last_dashboard_upload_unless_source_is_explicit(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            upload = root / "warehouse.csv"
            other = root / "explicit.csv"
            db = root / "warehouse.db"
            fixture = PROJECT_ROOT / "data/processed/dataset_diare_balita_final_clean.csv"
            with fixture.open(encoding="utf-8-sig", newline="") as file:
                header = next(csv.reader(file))
            for path, status in ((upload, "Diare"), (other, "Tidak Diare")):
                with path.open("w", encoding="utf-8", newline="") as file:
                    writer = csv.DictWriter(file, fieldnames=header)
                    writer.writeheader()
                    writer.writerow({"ID BALITA": "TEST-01", "Status Diare": status})

            with patch("etl.load.load.WAREHOUSE_CSV", upload):
                for source, expected in ((other, 0), (None, 1)):
                    load_star_schema(source_path=source, database_path=db)
                    with closing(sqlite3.connect(db)) as conn:
                        rows = conn.execute("SELECT status_diare FROM Fact_ObservasiBalita").fetchall()
                    self.assertEqual(rows, [(expected,)])

    def test_star_schema_integrity_and_warehouse_queries(self):
        processed_csv = (
            PROJECT_ROOT / "data" / "processed"
            / "dataset_diare_balita_final_clean.csv"
        )
        query_dir = PROJECT_ROOT / "warehouse" / "queries"
        query_paths = sorted(query_dir.glob("[0-9][0-9]_*.sql"))
        with processed_csv.open("r", encoding="utf-8-sig", newline="") as file:
            expected_rows = sum(1 for _ in csv.DictReader(file))
        self.assertEqual(len(query_paths), 5)

        with TemporaryDirectory() as temporary_directory:
            database_path = Path(temporary_directory) / "warehouse.db"
            result = load_star_schema(processed_csv, database_path)

            with closing(sqlite3.connect(database_path)) as connection:
                self.assertEqual(
                    connection.execute("PRAGMA foreign_key_check").fetchall(),
                    [],
                )
                fact_count = connection.execute(
                    "SELECT COUNT(*) FROM Fact_ObservasiBalita"
                ).fetchone()[0]
                unknown_date_count = connection.execute(
                    """
                    SELECT COUNT(*)
                    FROM Fact_ObservasiBalita AS f
                    JOIN Dim_Waktu AS w ON w.waktu_key = f.waktu_key
                    WHERE w.tanggal = 'Tidak diketahui'
                    """
                ).fetchone()[0]
                for query_path in query_paths:
                    with query_path.open("r", encoding="utf-8") as query_file:
                        cursor = connection.execute(query_file.read())
                    self.assertIsNotNone(cursor.description, query_path.name)
                    cursor.fetchall()

            self.assertEqual(result["rows_loaded"], expected_rows)
            self.assertEqual(fact_count, expected_rows)
            self.assertEqual(unknown_date_count, 121)
