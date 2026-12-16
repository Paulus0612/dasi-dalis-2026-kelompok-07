"""Load validated preprocessing output into SQLite."""

from __future__ import annotations

import csv
import math
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Mapping
from uuid import uuid4

import yaml

if TYPE_CHECKING:
    import pandas as pd


SQLITE_TYPES = {
    "string": "TEXT",
    "Int64": "INTEGER",
    "Float64": "REAL",
    "boolean": "INTEGER",
    "datetime64[ns]": "TEXT",
}
TABLE_NAME_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
PROJECT_ROOT = Path(__file__).resolve().parents[2]
WAREHOUSE_CSV = PROJECT_ROOT / "data" / "processed" / "warehouse.csv"
CONFIG_PATH = PROJECT_ROOT / "etl" / "config" / "config.yaml"
STAR_SCHEMA_PATH = PROJECT_ROOT / "warehouse" / "ddl" / "schema.sql"
STAR_SCHEMA_TABLES = (
    "Fact_ObservasiBalita",
    "Dim_Balita",
    "Dim_Wilayah",
    "Dim_Waktu",
    "Dim_FaktorKesehatan",
)
UNKNOWN_DATE = "Tidak diketahui"
MONTH_NAMES = {
    "januari": 1,
    "februari": 2,
    "maret": 3,
    "april": 4,
    "mei": 5,
    "juni": 6,
    "juli": 7,
    "agustus": 8,
    "september": 9,
    "oktober": 10,
    "november": 11,
    "desember": 12,
}
FOOD_CATEGORY_MAPPINGS = {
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
WATER_CATEGORY_MAPPINGS = {
    "Sumur": "Air Sumur",
    "Air sumur": "Air Sumur",
    "Air sumur terlindungi": "Air Sumur",
    "Air Sumur terlindungi": "Air Sumur",
}


def _normalize_category(column: str, value: str | None) -> str | None:
    value = _optional_text(value)
    if value is None:
        return None
    if column == "Jenis makanan dalam 24 jam terakhir":
        return FOOD_CATEGORY_MAPPINGS.get(value, value)
    if column == "Sumber Air":
        return WATER_CATEGORY_MAPPINGS.get(value, value)
    return value


def _quote_identifier(identifier: str) -> str:
    if not TABLE_NAME_PATTERN.fullmatch(identifier):
        raise ValueError(f"Invalid SQLite identifier: {identifier!r}")
    return f'"{identifier}"'


def _quote_column(column: str) -> str:
    if not column or "\x00" in column:
        raise ValueError(f"Invalid SQLite column name: {column!r}")
    escaped_column = column.replace('"', '""')
    return f'"{escaped_column}"'


def _sqlite_value(value: object, pandas_module) -> object:
    if pandas_module.isna(value):
        return None
    if isinstance(value, pandas_module.Timestamp):
        return value.isoformat()
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("SQLite load does not accept non-finite numeric values.")
    if isinstance(value, (str, int, float, bytes)):
        return value
    return str(value)


def load_to_sqlite(
    dataframe: pd.DataFrame,
    database_path: str | Path,
    table_name: str,
    identifier_column: str,
    destination_types: Mapping[str, str],
    mode: str = "replace",
) -> dict[str, int | str]:
    """Atomically replace a table with the supplied validated DataFrame."""
    import pandas as pd

    if mode != "replace":
        raise ValueError(f"Unsupported SQLite load mode: {mode!r}")
    if dataframe.empty:
        raise ValueError("Refusing to load an empty DataFrame.")
    if dataframe.columns.duplicated().any():
        raise ValueError("Cannot load a DataFrame with duplicate column names.")
    if list(dataframe.columns) != list(destination_types):
        raise ValueError("DataFrame columns do not match the destination schema.")
    if identifier_column not in dataframe.columns:
        raise ValueError(f"Identifier column is missing: {identifier_column}")

    quoted_table = _quote_identifier(table_name)
    quoted_columns = [_quote_column(column) for column in dataframe.columns]
    definitions = []
    for column in dataframe.columns:
        dtype = destination_types[column]
        sqlite_type = SQLITE_TYPES.get(dtype)
        if sqlite_type is None:
            raise ValueError(f"Unsupported destination dtype for {column}: {dtype}")
        constraints = " NOT NULL PRIMARY KEY" if column == identifier_column else ""
        definitions.append(
            f"{_quote_column(column)} {sqlite_type}{constraints}"
        )

    database = Path(database_path).expanduser().resolve()
    database.parent.mkdir(parents=True, exist_ok=True)
    staging_name = f"__etl_staging_{uuid4().hex}"
    quoted_staging = _quote_identifier(staging_name)
    placeholders = ", ".join("?" for _ in dataframe.columns)
    insert_sql = (
        f"INSERT INTO {quoted_staging} ({', '.join(quoted_columns)}) "
        f"VALUES ({placeholders})"
    )
    rows = [
        tuple(_sqlite_value(value, pd) for value in row)
        for row in dataframe.itertuples(index=False, name=None)
    ]

    connection = sqlite3.connect(database)
    try:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            f"CREATE TABLE {quoted_staging} ({', '.join(definitions)})"
        )
        connection.executemany(insert_sql, rows)
        existing = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (table_name,),
        ).fetchone()
        previous_rows = (
            connection.execute(f"SELECT COUNT(*) FROM {quoted_table}").fetchone()[0]
            if existing
            else 0
        )
        connection.execute(f"DROP TABLE IF EXISTS {quoted_table}")
        connection.execute(
            f"ALTER TABLE {quoted_staging} RENAME TO {quoted_table}"
        )
        connection.commit()
        return {
            "table": table_name,
            "rows_loaded": len(rows),
            "previous_rows_replaced": int(previous_rows),
        }
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def _optional_number(
    value: str | None,
    column: str,
    row_number: int,
    *,
    integer: bool = False,
) -> int | float | None:
    value = _optional_text(value)
    if value is None:
        return None
    try:
        number = float(value)
    except ValueError as error:
        raise ValueError(
            f"Invalid numeric value for {column} at CSV row {row_number}: {value!r}"
        ) from error
    if not math.isfinite(number):
        raise ValueError(
            f"Non-finite numeric value for {column} at CSV row {row_number}."
        )
    if integer:
        if not number.is_integer():
            raise ValueError(
                f"Expected an integer for {column} at CSV row {row_number}: {value!r}"
            )
        return int(number)
    return number


def _parse_diagnosis_date(
    value: str | None, row_number: int
) -> tuple[str | None, int | None, int | None]:
    value = _optional_text(value)
    if value is None:
        return UNKNOWN_DATE, None, None

    month_number = MONTH_NAMES.get(value.casefold())
    if month_number is not None:
        return None, month_number, None

    try:
        parsed_date = datetime.strptime(value, "%d/%m/%Y").date()
    except ValueError as error:
        raise ValueError(
            f"Invalid Tgl Diagnosa at CSV row {row_number}: {value!r}"
        ) from error
    return parsed_date.isoformat(), parsed_date.month, parsed_date.year


def load_star_schema(
    source_path: str | Path | None = None,
    database_path: str | Path | None = None,
) -> dict[str, int | str]:
    """Load the configured processed CSV into the SQLite star schema."""
    with CONFIG_PATH.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)
    if not isinstance(config, Mapping):
        raise ValueError(f"Expected YAML mapping in {CONFIG_PATH}")

    output_config = config.get("output", {})
    warehouse_config = config.get("warehouse", {})
    configured_source = output_config.get("processed")
    configured_database = warehouse_config.get("database")
    configured_tables = warehouse_config.get("tables")
    if not configured_source or not configured_database:
        raise ValueError("Processed CSV and warehouse database paths must be configured.")
    if configured_tables != list(STAR_SCHEMA_TABLES):
        raise ValueError(
            "warehouse.tables must list the star-schema tables in load order: "
            + ", ".join(STAR_SCHEMA_TABLES)
        )

    # A dashboard import has its own CSV. Keep the model's training data intact.
    if source_path is None and WAREHOUSE_CSV.is_file():
        source_path = WAREHOUSE_CSV
    source = Path(source_path or configured_source).expanduser()
    database = Path(database_path or configured_database).expanduser()
    if not source.is_absolute():
        source = PROJECT_ROOT / source
    if not database.is_absolute():
        database = PROJECT_ROOT / database
    source = source.resolve()
    database = database.resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Processed CSV not found: {source}")
    if not STAR_SCHEMA_PATH.is_file():
        raise FileNotFoundError(f"Star schema DDL not found: {STAR_SCHEMA_PATH}")

    required_columns = {
        "ID BALITA",
        "Jenis Kelamin",
        "Kabupaten",
        "Kecamatan",
        "Tgl Diagnosa",
        "Sumber Air",
        "Pengelolaan Air (Dimasak)",
        "Cuci tangan",
        "Imunisasi Rotavirus",
        "Jenis makanan dalam 24 jam terakhir",
        "Umur (bulan)",
        "BB (kg)",
        "TB (cm)",
        "Frekuensi makan dalam 24 jam terakhir",
        "Frekuensi BAB 24 jam",
        "Bentuk feses",
        "TD",
        "RR",
        "Suhu",
        "SpO2",
        "Status Diare",
    }

    balita_values: dict[tuple[str | None, ...], None] = {}
    wilayah_values: dict[tuple[str | None, ...], None] = {}
    waktu_values: dict[tuple[str | int | None, ...], None] = {}
    faktor_values: dict[tuple[str | None, ...], None] = {}
    records: list[dict[str, object]] = []

    with source.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames is None:
            raise ValueError(f"CSV has no header: {source}")
        missing_columns = required_columns.difference(reader.fieldnames)
        if missing_columns:
            raise ValueError(
                "CSV is missing required columns: "
                + ", ".join(sorted(missing_columns))
            )

        for row_number, row in enumerate(reader, start=2):
            id_balita = _optional_text(row["ID BALITA"])
            if id_balita is None:
                raise ValueError(f"ID BALITA is empty at CSV row {row_number}.")

            balita = (id_balita, _optional_text(row["Jenis Kelamin"]))
            wilayah = (
                _optional_text(row["Kabupaten"]),
                _optional_text(row["Kecamatan"]),
            )
            waktu = _parse_diagnosis_date(row["Tgl Diagnosa"], row_number)
            faktor = (
                _normalize_category("Sumber Air", row["Sumber Air"]),
                _optional_text(row["Pengelolaan Air (Dimasak)"]),
                _optional_text(row["Cuci tangan"]),
                _optional_text(row["Imunisasi Rotavirus"]),
                _normalize_category(
                    "Jenis makanan dalam 24 jam terakhir",
                    row["Jenis makanan dalam 24 jam terakhir"],
                ),
            )
            status = _optional_text(row["Status Diare"])
            if status == "Diare":
                status_diare = 1
            elif status == "Tidak Diare":
                status_diare = 0
            else:
                raise ValueError(
                    f"Invalid Status Diare at CSV row {row_number}: {status!r}"
                )

            balita_values.setdefault(balita, None)
            wilayah_values.setdefault(wilayah, None)
            waktu_values.setdefault(waktu, None)
            faktor_values.setdefault(faktor, None)
            records.append(
                {
                    "balita": balita,
                    "wilayah": wilayah,
                    "waktu": waktu,
                    "faktor": faktor,
                    "umur_bulan": _optional_number(
                        row["Umur (bulan)"], "Umur (bulan)", row_number, integer=True
                    ),
                    "bb_kg": _optional_number(row["BB (kg)"], "BB (kg)", row_number),
                    "tb_cm": _optional_number(row["TB (cm)"], "TB (cm)", row_number),
                    "frekuensi_makan": _optional_number(
                        row["Frekuensi makan dalam 24 jam terakhir"],
                        "Frekuensi makan dalam 24 jam terakhir",
                        row_number,
                        integer=True,
                    ),
                    "frekuensi_bab": _optional_number(
                        row["Frekuensi BAB 24 jam"],
                        "Frekuensi BAB 24 jam",
                        row_number,
                        integer=True,
                    ),
                    "bentuk_feses": _optional_text(row["Bentuk feses"]),
                    "td": _optional_text(row["TD"]),
                    "rr": _optional_number(row["RR"], "RR", row_number),
                    "suhu": _optional_number(row["Suhu"], "Suhu", row_number),
                    "spo2": _optional_number(row["SpO2"], "SpO2", row_number),
                    "status_diare": status_diare,
                }
            )

    if not records:
        raise ValueError(f"Refusing to load an empty CSV: {source}")

    with STAR_SCHEMA_PATH.open("r", encoding="utf-8") as file:
        schema_sql = file.read()
    database.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database)
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        connection.executescript(
            """
            BEGIN;
            """
            + "".join(
                f"DROP TABLE IF EXISTS {_quote_identifier(table_name)};\n"
                for table_name in configured_tables
            )
            + schema_sql
        )
        connection.executemany(
            "INSERT INTO Dim_Balita (id_balita, jenis_kelamin) VALUES (?, ?)",
            balita_values,
        )
        connection.executemany(
            "INSERT INTO Dim_Wilayah (kabupaten, kecamatan) VALUES (?, ?)",
            wilayah_values,
        )
        connection.executemany(
            "INSERT INTO Dim_Waktu (tanggal, bulan, tahun) VALUES (?, ?, ?)",
            waktu_values,
        )
        connection.executemany(
            """
            INSERT INTO Dim_FaktorKesehatan (
                sumber_air, pengelolaan_air, cuci_tangan,
                imunisasi_rotavirus, jenis_makanan
            ) VALUES (?, ?, ?, ?, ?)
            """,
            faktor_values,
        )

        balita_keys = {
            (id_balita, jenis_kelamin): key
            for key, id_balita, jenis_kelamin in connection.execute(
                "SELECT balita_key, id_balita, jenis_kelamin FROM Dim_Balita"
            )
        }
        wilayah_keys = {
            (kabupaten, kecamatan): key
            for key, kabupaten, kecamatan in connection.execute(
                "SELECT wilayah_key, kabupaten, kecamatan FROM Dim_Wilayah"
            )
        }
        waktu_keys = {
            (tanggal, bulan, tahun): key
            for key, tanggal, bulan, tahun in connection.execute(
                "SELECT waktu_key, tanggal, bulan, tahun FROM Dim_Waktu"
            )
        }
        faktor_keys = {
            (
                sumber_air,
                pengelolaan_air,
                cuci_tangan,
                imunisasi_rotavirus,
                jenis_makanan,
            ): key
            for (
                key,
                sumber_air,
                pengelolaan_air,
                cuci_tangan,
                imunisasi_rotavirus,
                jenis_makanan,
            ) in connection.execute(
                """
                SELECT faktor_key, sumber_air, pengelolaan_air,
                       cuci_tangan, imunisasi_rotavirus, jenis_makanan
                FROM Dim_FaktorKesehatan
                """
            )
        }
        connection.executemany(
            """
            INSERT INTO Fact_ObservasiBalita (
                balita_key, wilayah_key, waktu_key, faktor_key,
                umur_bulan, bb_kg, tb_cm, frekuensi_makan, frekuensi_bab,
                bentuk_feses, td, rr, suhu, spo2, status_diare
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    balita_keys[record["balita"]],
                    wilayah_keys[record["wilayah"]],
                    waktu_keys[record["waktu"]],
                    faktor_keys[record["faktor"]],
                    record["umur_bulan"],
                    record["bb_kg"],
                    record["tb_cm"],
                    record["frekuensi_makan"],
                    record["frekuensi_bab"],
                    record["bentuk_feses"],
                    record["td"],
                    record["rr"],
                    record["suhu"],
                    record["spo2"],
                    record["status_diare"],
                )
                for record in records
            ],
        )

        violations = connection.execute("PRAGMA foreign_key_check").fetchall()
        if violations:
            raise sqlite3.IntegrityError(f"Foreign key violations: {violations!r}")
        connection.commit()
        return {
            "database": str(database),
            "table": "Fact_ObservasiBalita",
            "rows_loaded": len(records),
            "balita": len(balita_values),
            "wilayah": len(wilayah_values),
            "waktu": len(waktu_values),
            "faktor_kesehatan": len(faktor_values),
        }
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def main() -> None:
    result = load_star_schema()
    print(f"SQLite warehouse: {result['database']}")
    print(f"Fact_ObservasiBalita: {result['rows_loaded']} rows loaded")
    print(
        "Dimensions: "
        f"Dim_Balita={result['balita']}, "
        f"Dim_Wilayah={result['wilayah']}, "
        f"Dim_Waktu={result['waktu']}, "
        f"Dim_FaktorKesehatan={result['faktor_kesehatan']}"
    )


if __name__ == "__main__":
    main()
