from contextlib import asynccontextmanager
import os
from pathlib import Path
from typing import Annotated

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.preprocessing.uploads import router as uploads_router
from models.kode.umum import FEATURE_COLUMNS


ROOT_DIR = Path(__file__).resolve().parents[2]
MODEL_PATH = ROOT_DIR / "models" / "trained" / "best_model.joblib"
EXPERIMENTS_PATH = ROOT_DIR / "models" / "experiments" / "eksperimen.csv"
FEATURE_FIELD_MAP = {
    "umur_bulan": "Umur (bulan)",
    "jenis_kelamin": "Jenis Kelamin",
    "kecamatan": "Kecamatan",
    "bb_kg": "BB (kg)",
    "tb_cm": "TB (cm)",
    "jenis_makanan_dalam_24_jam_terakhir": "Jenis makanan dalam 24 jam terakhir",
    "frekuensi_makan_dalam_24_jam_terakhir": "Frekuensi makan dalam 24 jam terakhir",
    "sumber_air": "Sumber Air",
    "pengelolaan_air_dimasak": "Pengelolaan Air (Dimasak)",
    "cuci_tangan": "Cuci tangan",
    "imunisasi_rotavirus": "Imunisasi Rotavirus",
    "td": "TD",
    "rr": "RR",
    "suhu": "Suhu",
    "spo2": "SpO2",
}
METRICS = ("recall", "precision", "f1", "roc_auc")
LABEL_METRICS = {"Diare": "diare", "Tidak Diare": "tidak_diare"}


class PredictionInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    umur_bulan: Annotated[int, Field(ge=0, le=59)]
    jenis_kelamin: str
    kecamatan: str | None = None
    bb_kg: Annotated[float, Field(gt=0)]
    tb_cm: Annotated[float, Field(gt=0)]
    jenis_makanan_dalam_24_jam_terakhir: str
    frekuensi_makan_dalam_24_jam_terakhir: Annotated[int, Field(ge=0)]
    sumber_air: str
    pengelolaan_air_dimasak: str
    cuci_tangan: str
    imunisasi_rotavirus: str
    td: str | None = None
    rr: float | None = None
    suhu: float | None = None
    spo2: float | None = None


def load_model_info() -> tuple[dict, dict[str, object]]:
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(f"Model tidak ditemukan: {MODEL_PATH}")
    if not EXPERIMENTS_PATH.is_file():
        raise FileNotFoundError(f"Hasil eksperimen tidak ditemukan: {EXPERIMENTS_PATH}")

    artifact = joblib.load(MODEL_PATH)
    if artifact["features"] != list(FEATURE_COLUMNS):
        raise ValueError("Fitur dalam model tidak cocok dengan fitur API.")
    if set(FEATURE_FIELD_MAP.values()) != set(artifact["features"]):
        raise ValueError("Pemetaan field API tidak mencakup fitur model.")

    experiments = pd.read_csv(EXPERIMENTS_PATH)
    best_model_rows = experiments[
        (experiments["model"] == artifact["best_model_name"])
        & experiments["is_best_for_model"].astype(bool)
    ]
    if len(best_model_rows) != 1:
        raise ValueError(
            "Hasil eksperimen harus memiliki tepat satu baris terbaik untuk model "
            f"{artifact['best_model_name']}."
        )

    row = best_model_rows.iloc[0]
    metrics: dict[str, object] = {
        "f1_macro": {
            "rata_rata": float(row["mean_test_f1_macro"]),
            "simpangan_baku": float(row["std_test_f1_macro"]),
        }
    }
    for label, suffix in LABEL_METRICS.items():
        metrics[label] = {
            metric: {
                "rata_rata": float(row[f"mean_test_{metric}_{suffix}"]),
                "simpangan_baku": float(row[f"std_test_{metric}_{suffix}"]),
            }
            for metric in METRICS
        }

    return artifact, metrics


@asynccontextmanager
async def lifespan(app: FastAPI):
    artifact, metrics = load_model_info()
    app.state.model_artifact = artifact
    app.state.model_metrics = metrics
    store = None
    try:
        if os.environ.get("WAREHOUSE_BACKEND") == "mongodb":
            from app.mongo_warehouse import MongoWarehouse
            try:
                store = MongoWarehouse.from_env(Path(os.environ["WAREHOUSE_DB"]))
                store.refresh()
            except Exception as exc:
                raise RuntimeError(f"MongoDB belum siap ({type(exc).__name__}).") from None
        app.state.mongo = store
        yield
    finally:
        if store is not None:
            store.db.client.close()


app = FastAPI(title="DA DS Model Service", version="0.1.0", lifespan=lifespan)
app.include_router(uploads_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/internal/warehouse/refresh", include_in_schema=False)
def refresh_warehouse(request: Request):
    store = request.app.state.mongo
    if store is None:
        raise HTTPException(404)
    try:
        store.refresh()
    except Exception:
        raise HTTPException(503, "Warehouse MongoDB tidak tersedia.") from None
    return {"status": "ok"}


@app.post("/predict")
def predict(payload: PredictionInput, request: Request) -> dict[str, str | float]:
    artifact = request.app.state.model_artifact
    row = payload.model_dump()
    model_input = pd.DataFrame(
        [{FEATURE_FIELD_MAP[field]: value for field, value in row.items()}],
        columns=artifact["features"],
    )
    model = artifact["model"]
    positive_index = list(model.classes_).index(1)
    probability = float(model.predict_proba(model_input)[0, positive_index])
    risk_class = (
        "Berisiko diare"
        if probability >= float(artifact["threshold"])
        else "Risiko rendah"
    )
    return {
        "peluang_diare": probability,
        "kelas": risk_class,
        "catatan": "Alat bantu skrining, bukan diagnosis",
    }


@app.get("/model-info")
def model_info(request: Request) -> dict[str, object]:
    artifact = request.app.state.model_artifact
    return {
        "nama_model": artifact["best_model_name"],
        "fitur": [field for field, column in FEATURE_FIELD_MAP.items() if column in artifact["features"]],
        "metrik": request.app.state.model_metrics,
    }
