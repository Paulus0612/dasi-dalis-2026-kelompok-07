from copy import deepcopy

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.model.main import EXPERIMENTS_PATH, app


VALID_INPUT = {
    "umur_bulan": 12,
    "jenis_kelamin": "Perempuan",
    "kecamatan": "Tarutung",
    "bb_kg": 9.5,
    "tb_cm": 75.0,
    "jenis_makanan_dalam_24_jam_terakhir": "ASI + MPASI",
    "frekuensi_makan_dalam_24_jam_terakhir": 4,
    "sumber_air": "Air PDAM",
    "pengelolaan_air_dimasak": "Ya",
    "cuci_tangan": "Ya",
    "imunisasi_rotavirus": "Sudah",
    "td": "90/60",
    "rr": 28.0,
    "suhu": 37.0,
    "spo2": 98.0,
}


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_predict_valid_input(client):
    response = client.post("/predict", json=VALID_INPUT)

    assert response.status_code == 200
    result = response.json()
    assert set(result) == {"peluang_diare", "kelas", "catatan"}
    assert 0.0 <= result["peluang_diare"] <= 1.0
    assert result["kelas"] in {"Berisiko diare", "Risiko rendah"}
    assert result["catatan"] == "Alat bantu skrining, bukan diagnosis"


def test_predict_accepts_missing_nullable_features(client):
    payload = deepcopy(VALID_INPUT)
    payload.update(
        {
            "kecamatan": None,
            "td": None,
            "rr": None,
            "suhu": None,
            "spo2": None,
        }
    )

    response = client.post("/predict", json=payload)

    assert response.status_code == 200


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("umur_bulan", -1),
        ("umur_bulan", 60),
        ("bb_kg", 0),
        ("tb_cm", -1),
        ("frekuensi_makan_dalam_24_jam_terakhir", -1),
    ],
)
def test_predict_rejects_out_of_range_input(client, field, value):
    payload = deepcopy(VALID_INPUT)
    payload[field] = value

    response = client.post("/predict", json=payload)

    assert response.status_code == 422


def test_predict_rejects_missing_required_field(client):
    payload = deepcopy(VALID_INPUT)
    del payload["jenis_kelamin"]

    response = client.post("/predict", json=payload)

    assert response.status_code == 422


def test_predict_rejects_unknown_field(client):
    payload = {**VALID_INPUT, "kolom_tidak_dikenal": "nilai"}

    response = client.post("/predict", json=payload)

    assert response.status_code == 422


def test_model_info_returns_saved_model_and_experiment_metrics(client):
    response = client.get("/model-info")

    assert response.status_code == 200
    result = response.json()
    experiments = pd.read_csv(EXPERIMENTS_PATH)
    best_row = experiments[
        (experiments["model"] == result["nama_model"])
        & experiments["is_best_for_model"].astype(bool)
    ].iloc[0]
    assert result["nama_model"] == "RandomForestClassifier"
    assert len(result["fitur"]) == 15
    assert "frekuensi_bab_24_jam" not in result["fitur"]
    assert "bentuk_feses" not in result["fitur"]
    assert result["metrik"]["Diare"]["recall"]["rata_rata"] == pytest.approx(
        best_row["mean_test_recall_diare"]
    )
