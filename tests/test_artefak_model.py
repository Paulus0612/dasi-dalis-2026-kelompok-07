import json
import statistics

import joblib
import pandas as pd
import pytest

from models.kode import evaluasi
from models.kode.umum import (
    DATA_PATH,
    EVALUATION_DIR,
    EXPERIMENTS_DIR,
    FEATURE_COLUMNS,
    METRICS_DIR,
    TRAINED_DIR,
    sha256_file,
)


EXPERIMENTS_PATH = EXPERIMENTS_DIR / "eksperimen.csv"
ARTIFACT_PATH = TRAINED_DIR / "best_model.joblib"
MODEL_METADATA_PATH = METRICS_DIR / "metadata_model.json"
OOF_METRICS_PATH = METRICS_DIR / "metrik_oof.json"
OOF_METRICS_CSV_PATH = EVALUATION_DIR / "metrik_oof.csv"
CONFUSION_MATRIX_CSV_PATH = EVALUATION_DIR / "confusion_matrix.csv"
NESTED_CV_PATH = METRICS_DIR / "nested_cv.json"
PERMUTATION_IMPORTANCE_PATH = EVALUATION_DIR / "permutation_importance.csv"
METADATA_KEYS = (
    "dataset_sha256",
    "n_rows",
    "class_counts",
    "sklearn_version",
    "pandas_version",
    "python_version",
    "random_state",
    "n_splits",
    "n_repeats",
    "trained_at_utc",
)


def load_experiments() -> pd.DataFrame:
    return pd.read_csv(EXPERIMENTS_PATH)


def test_experiment_has_one_best_row_per_model():
    experiments = load_experiments()
    model_experiments = experiments.loc[~experiments["is_baseline"]]
    baseline_experiments = experiments.loc[experiments["is_baseline"]]

    best_counts = model_experiments.groupby("model", sort=False)[
        "is_best_for_model"
    ].sum()

    assert len(best_counts) == model_experiments["model"].nunique()
    assert best_counts.eq(1).all()
    assert set(baseline_experiments["model"]) == {
        "DummyClassifier_most_frequent",
        "DummyClassifier_stratified",
    }
    assert not baseline_experiments["is_best_for_model"].any()


def test_artifact_model_has_highest_mean_macro_f1():
    experiments = load_experiments()
    artifact = joblib.load(ARTIFACT_PATH)
    best_scores = (
        experiments.loc[~experiments["is_baseline"] & experiments["is_best_for_model"]]
        .groupby("model", sort=False)["mean_test_f1_macro"]
        .first()
    )

    assert artifact["best_model_name"] == best_scores.idxmax()


def test_artifact_dataset_hash_matches_final_csv():
    artifact = joblib.load(ARTIFACT_PATH)

    assert artifact["dataset_sha256"] == sha256_file(DATA_PATH)


def test_evaluation_rejects_artifact_from_different_dataset(monkeypatch):
    monkeypatch.setattr(
        evaluasi.joblib,
        "load",
        lambda _: {"dataset_sha256": "hash-yang-berbeda"},
    )

    with pytest.raises(ValueError, match="Hash dataset pada artefak model"):
        evaluasi.main()


def test_metric_metadata_matches_artifact_and_experiments():
    artifact = joblib.load(ARTIFACT_PATH)
    metadata = json.loads(MODEL_METADATA_PATH.read_text(encoding="utf-8"))
    experiments = load_experiments()
    model_experiments = experiments.loc[~experiments["is_baseline"]]
    selected_rows = model_experiments.loc[model_experiments["is_best_for_model"]]

    for key in METADATA_KEYS:
        assert metadata[key] == artifact[key]

    assert metadata["best_model_name"] == artifact["best_model_name"]
    assert set(metadata["best_metrics_by_model"]) == set(model_experiments["model"])
    assert set(metadata["baseline_metrics_by_model"]) == set(
        experiments.loc[experiments["is_baseline"], "model"]
    )
    for row in selected_rows.to_dict(orient="records"):
        model_metrics = metadata["best_metrics_by_model"][row["model"]]
        assert model_metrics["f1_macro"]["mean"] == pytest.approx(
            row["mean_test_f1_macro"]
        )
        assert model_metrics["f1_macro"]["std"] == pytest.approx(
            row["std_test_f1_macro"]
        )
        for class_name, suffix in (("Diare", "diare"), ("Tidak Diare", "tidak_diare")):
            for metric in ("recall", "precision", "f1", "roc_auc"):
                assert model_metrics[class_name][metric]["mean"] == pytest.approx(
                    row[f"mean_test_{metric}_{suffix}"]
                )
                assert model_metrics[class_name][metric]["std"] == pytest.approx(
                    row[f"std_test_{metric}_{suffix}"]
                )

    oof_metrics = json.loads(OOF_METRICS_PATH.read_text(encoding="utf-8"))
    assert oof_metrics["dataset_sha256"] == artifact["dataset_sha256"]
    assert oof_metrics["best_model_name"] == artifact["best_model_name"]
    assert oof_metrics["threshold"] == artifact["threshold"]
    assert set(oof_metrics["metrics_per_class"]) == {"Diare", "Tidak Diare"}
    assert all(
        "average_precision" in class_metrics
        for class_metrics in oof_metrics["metrics_per_class"].values()
    )
    oof_csv = pd.read_csv(OOF_METRICS_CSV_PATH).set_index("kelas")
    for class_name, class_metrics in oof_metrics["metrics_per_class"].items():
        for metric, value in class_metrics.items():
            assert value == pytest.approx(oof_csv.loc[class_name, metric])

    confusion_matrix_csv = pd.read_csv(CONFUSION_MATRIX_CSV_PATH, index_col=0)
    assert oof_metrics["confusion_matrix"]["labels"] == ["Diare", "Tidak Diare"]
    assert oof_metrics["confusion_matrix"]["matrix"] == confusion_matrix_csv.to_numpy().tolist()
    assert sum(map(sum, oof_metrics["confusion_matrix"]["matrix"])) == artifact["n_rows"]


def test_nested_cv_artifact_is_valid():
    artifact = joblib.load(ARTIFACT_PATH)
    nested = json.loads(NESTED_CV_PATH.read_text(encoding="utf-8"))
    experiment_models = set(
        load_experiments().loc[lambda rows: ~rows["is_baseline"], "model"]
    )

    assert nested["dataset_sha256"] == artifact["dataset_sha256"]
    assert nested["outer_cv"]["splitter"] == "StratifiedKFold"
    assert nested["outer_cv"]["n_splits"] == 5
    assert nested["outer_cv"]["shuffle"] is True
    assert nested["outer_cv"]["random_state"] == 42
    assert nested["inner_cv"]["refit"] == "f1_macro"
    assert nested["inner_cv"]["n_splits"] == 5
    assert nested["inner_cv"]["scoring"]
    assert set(nested["metrics_by_model"]) == experiment_models
    for model_metrics in nested["metrics_by_model"].values():
        assert len(model_metrics["outer_folds"]) == 5
        assert set(model_metrics["f1_macro"]) == {"mean", "std"}
        assert set(model_metrics["Diare"]) == {
            "recall",
            "precision",
            "f1",
            "roc_auc",
        }
        assert set(model_metrics["Tidak Diare"]) == {
            "recall",
            "precision",
            "f1",
            "roc_auc",
            "pr_auc",
        }
        for fold in model_metrics["outer_folds"]:
            assert fold["best_params"]
            assert set(fold["metrics"]) == {
                "f1_macro",
                "Diare",
                "Tidak Diare",
            }
        for metric in ("f1_macro",):
            fold_values = [
                fold["metrics"][metric] for fold in model_metrics["outer_folds"]
            ]
            assert model_metrics[metric]["mean"] == pytest.approx(
                statistics.mean(fold_values)
            )
            assert model_metrics[metric]["std"] == pytest.approx(
                statistics.pstdev(fold_values)
            )
        for class_name in ("Diare", "Tidak Diare"):
            for metric, summary in model_metrics[class_name].items():
                fold_values = [
                    fold["metrics"][class_name][metric]
                    for fold in model_metrics["outer_folds"]
                ]
                assert summary["mean"] == pytest.approx(statistics.mean(fold_values))
                assert summary["std"] == pytest.approx(statistics.pstdev(fold_values))


def test_permutation_importance_uses_five_folds_and_twenty_repeats():
    importance = pd.read_csv(PERMUTATION_IMPORTANCE_PATH)

    assert set(importance["feature"]) == set(FEATURE_COLUMNS)
    assert importance["feature"].is_unique
    assert importance["n_splits"].eq(5).all()
    assert importance["n_repeats_per_split"].eq(20).all()
    assert importance["scoring"].eq("f1_macro").all()
