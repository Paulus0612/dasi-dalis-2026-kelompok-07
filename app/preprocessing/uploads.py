import csv
from datetime import date
from io import BytesIO, StringIO
from pathlib import Path
from typing import Any, Mapping
from zipfile import BadZipFile, ZipFile
from uuid import uuid4

import pandas as pd
import yaml
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.preprocessing import clean_representations, standardize_categories
from app.preprocessing.cleaning import DataCleaningError
from app.preprocessing.standardization import DataStandardizationError
from etl.load.load import WAREHOUSE_CSV, load_star_schema


router = APIRouter(prefix="/api/data-management")
FORMATS = {"csv", "xlsx", "xls", "xlsm", "xlsb"}
MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_WORKBOOK_BYTES = 64 * 1024 * 1024
MAX_ROWS = 10_000


def load_preprocessing_config() -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    project_root = Path(__file__).resolve().parents[2]
    config_paths = (
        project_root / "app" / "preprocessing" / "schema.yaml",
        project_root / "app" / "preprocessing" / "category_dictionary.yaml",
    )
    configs: list[Mapping[str, Any]] = []
    for config_path in config_paths:
        with config_path.open("r", encoding="utf-8") as config_file:
            config = yaml.safe_load(config_file)
        if not isinstance(config, Mapping):
            raise ValueError(f"Konfigurasi preprocessing tidak valid: {config_path}")
        configs.append(config)
    return configs[0], configs[1]


def preprocess_dataframe(
    table: pd.DataFrame,
    schema: Mapping[str, Any],
    category_dictionary: Mapping[str, Any],
) -> dict[str, Any]:
    try:
        cleaned_table, _ = clean_representations(
            table,
            trim_strings=True,
            empty_to_missing=True,
            placeholder_rules={"TD": ["."]},
            schema=schema,
        )
        standardized_table, _ = standardize_categories(
            cleaned_table,
            category_dictionary,
        )
    except (DataCleaningError, DataStandardizationError) as exc:
        raise ValueError(f"Data gagal diproses: {exc}") from exc
    if len(standardized_table) != len(table):
        raise ValueError("Preprocessing mengubah jumlah baris data.")
    return {"dataframe": standardized_table}


def read_table(contents: bytearray, file_format: str, preferred_sheet: str) -> pd.DataFrame:
    if file_format == "csv":
        source = StringIO(contents.decode("utf-8-sig"), newline="")
        dialect = csv.Sniffer().sniff(source.readline(), delimiters=",;\t")
        source.seek(0)
        reader = csv.reader(source, dialect, strict=True)
        header = next(reader, [])
        rows = []
        for row in reader:
            if not any(cell.strip() for cell in row):
                continue
            if len(row) != len(header):
                raise ValueError(f"Jumlah kolom CSV tidak sesuai pada baris {reader.line_num}.")
            if len(rows) == MAX_ROWS:
                raise ValueError("Maksimal 10.000 baris data per file.")
            rows.append(row)
        return pd.DataFrame(rows, columns=header, dtype=object)

    source = BytesIO(contents)
    if file_format != "xls":
        with ZipFile(source) as workbook:
            if sum(entry.file_size for entry in workbook.infolist()) > MAX_WORKBOOK_BYTES:
                raise ValueError("Ukuran workbook setelah dibuka melebihi batas.")
        source.seek(0)

    with pd.ExcelFile(source, engine="calamine") as workbook:
        sheet_name = preferred_sheet if preferred_sheet in workbook.sheet_names else 0
        table = workbook.parse(
            sheet_name, header=None, nrows=MAX_ROWS + 2, dtype=object, keep_default_na=False
        )
    if table.empty:
        raise ValueError("Sheet Excel kosong.")
    rows = table.iloc[1:].copy()
    rows.columns = table.iloc[0].tolist()
    return rows


def cell_text(value: object) -> str:
    if pd.isna(value):
        return ""
    if isinstance(value, date):
        return value.strftime("%d/%m/%Y")
    return str(value)


def process_upload(contents: bytearray, file_format: str) -> dict:
    from python_calamine import CalamineError

    schema, category_dictionary = load_preprocessing_config()
    try:
        table = read_table(contents, file_format, schema["required_sheet"])
    except UnicodeDecodeError as exc:
        raise ValueError("Simpan file CSV dalam format UTF-8 sebelum mengunggahnya.") from exc
    except (csv.Error, CalamineError, BadZipFile) as exc:
        raise ValueError("File tidak dapat dibaca. Periksa format dan isi file yang dipilih.") from exc

    expected = schema["required_original_columns"]
    table.columns = [str(column).strip() for column in table.columns]
    if table.columns.has_duplicates:
        raise ValueError("Nama kolom tidak boleh berulang.")
    missing = [column for column in expected if column not in table.columns]
    if missing:
        raise ValueError("Kolom wajib belum lengkap: " + ", ".join(missing))
    if len(table.columns) != len(expected):
        raise ValueError("File harus berisi 21 kolom sesuai schema dataset proyek.")
    if len(table) > MAX_ROWS:
        raise ValueError("Maksimal 10.000 baris data per file.")

    table = table.loc[:, expected].map(
        lambda value: pd.NA if isinstance(value, str) and not value.strip() else value
    ).dropna(how="all").reset_index(drop=True)
    if table.empty:
        raise ValueError("File tidak berisi baris data.")

    result = preprocess_dataframe(table, schema, category_dictionary)
    rows = [
        [cell_text(value) for value in row]
        for row in result["dataframe"].itertuples(index=False, name=None)
    ]
    return {"columns": expected, "rows": rows}


@router.post("/preprocess")
async def preprocess_upload(request: Request, format: str) -> JSONResponse:
    format = format.lower().strip().lstrip(".")
    if format not in FORMATS:
        raise HTTPException(415, "Gunakan file CSV, XLSX, XLS, XLSM, atau XLSB.")

    contents = bytearray()
    async for chunk in request.stream():
        if len(contents) + len(chunk) > MAX_FILE_BYTES:
            raise HTTPException(413, "Ukuran file maksimal 10 MB.")
        contents.extend(chunk)
    if not contents:
        raise HTTPException(422, "File yang dipilih kosong.")

    try:
        result = await run_in_threadpool(process_upload, contents, format)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return JSONResponse(result, headers={"Cache-Control": "no-store"})


@router.post("/load")
async def load_upload(request: Request, format: str) -> JSONResponse:
    format = format.lower().strip().lstrip(".")
    if format not in FORMATS:
        raise HTTPException(415, "Gunakan file CSV, XLSX, XLS, XLSM, atau XLSB.")

    contents = bytearray()
    async for chunk in request.stream():
        if len(contents) + len(chunk) > MAX_FILE_BYTES:
            raise HTTPException(413, "Ukuran file maksimal 10 MB.")
        contents.extend(chunk)
    if not contents:
        raise HTTPException(422, "File yang dipilih kosong.")

    try:
        result = await run_in_threadpool(process_upload, contents, format)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    project_root = Path(__file__).resolve().parents[2]
    processed_dir = WAREHOUSE_CSV.parent
    processed_dir.mkdir(parents=True, exist_ok=True)
    staged_path = processed_dir / f".upload-{uuid4().hex}.csv"

    dataframe = pd.DataFrame(result["rows"], columns=result["columns"], dtype=object)
    store = getattr(request.app.state, "mongo", None)
    try:
        dataframe.to_csv(staged_path, index=False, encoding="utf-8-sig")
        if store is not None:
            load_result = await run_in_threadpool(store.load_csv, staged_path)
        else:
            load_result = load_star_schema(
                source_path=staged_path,
                database_path=project_root / "data" / "warehouse.db",
            )
            staged_path.replace(WAREHOUSE_CSV)
    except Exception as exc:
        if store is not None:
            raise HTTPException(422, "Impor MongoDB gagal. Periksa data dan koneksi Atlas.") from None
        raise HTTPException(422, f"Dataset tidak dapat dimuat ke warehouse: {exc}") from exc
    finally:
        staged_path.unlink(missing_ok=True)

    return JSONResponse(
        {
            "rows_loaded": int(load_result["rows_loaded"]),
            "message": "Dataset berhasil diproses dan dimuat ke warehouse.",
        },
        headers={"Cache-Control": "no-store"},
    )
