import json

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import (
    RepeatedStratifiedKFold,
    StratifiedKFold,
    cross_val_predict,
)

if __package__:
    from .umum import (
        DATA_PATH,
        EVALUATION_DIR,
        METRICS_DIR,
        TARGET_MAPPING,
        TRAINED_DIR,
        load_dataset,
        sha256_file,
    )
else:
    from umum import (
        DATA_PATH,
        EVALUATION_DIR,
        METRICS_DIR,
        TARGET_MAPPING,
        TRAINED_DIR,
        load_dataset,
        sha256_file,
    )


N_SPLITS = 5
N_REPEATS = 10
RANDOM_STATE = 42
PERMUTATION_REPEATS = 20


def main() -> None:
    data, features, target = load_dataset()
    artifact_path = TRAINED_DIR / "best_model.joblib"
    if not artifact_path.is_file():
        raise FileNotFoundError(
            f"Model terbaik tidak ditemukan. Jalankan latih_model.py terlebih dahulu: "
            f"{artifact_path}"
        )
    artifact = joblib.load(artifact_path)
    dataset_sha256 = sha256_file(DATA_PATH)
    if artifact.get("dataset_sha256") != dataset_sha256:
        raise ValueError(
            "Hash dataset pada artefak model tidak cocok dengan CSV saat ini. "
            "Latih ulang model sebelum evaluasi."
        )
    model = artifact["model"]
    threshold = float(artifact["threshold"])
    classes = list(model.classes_)
    positive_index = classes.index(TARGET_MAPPING["Diare"])

    splitter = RepeatedStratifiedKFold(
        n_splits=N_SPLITS, n_repeats=N_REPEATS, random_state=RANDOM_STATE
    )
    repeated_splits = list(splitter.split(features, target))
    probability_sum = np.zeros((len(features), len(classes)), dtype=float)
    for repeat in range(N_REPEATS):
        folds = repeated_splits[repeat * N_SPLITS : (repeat + 1) * N_SPLITS]
        repeat_probabilities = cross_val_predict(
            model,
            features,
            target,
            cv=folds,
            method="predict_proba",
            n_jobs=-1,
        )
        probability_sum += repeat_probabilities

    mean_probabilities = probability_sum / N_REPEATS
    predicted = (mean_probabilities[:, positive_index] >= threshold).astype("int64")
    actual = target.to_numpy()
    label_ids = [TARGET_MAPPING["Diare"], TARGET_MAPPING["Tidak Diare"]]
    matrix = confusion_matrix(actual, predicted, labels=label_ids)

    EVALUATION_DIR.mkdir(parents=True, exist_ok=True)
    matrix_frame = pd.DataFrame(
        matrix,
        index=["Aktual Diare", "Aktual Tidak Diare"],
        columns=["Prediksi Diare", "Prediksi Tidak Diare"],
    )
    matrix_frame.to_csv(EVALUATION_DIR / "confusion_matrix.csv", index=True)

    metrics_rows = []
    for label, label_name in (
        (TARGET_MAPPING["Diare"], "Diare"),
        (TARGET_MAPPING["Tidak Diare"], "Tidak Diare"),
    ):
        actual_class = actual == label
        predicted_class = predicted == label
        class_index = classes.index(label)
        metrics_rows.append(
            {
                "kelas": label_name,
                "recall": recall_score(actual_class, predicted_class, zero_division=0),
                "precision": precision_score(
                    actual_class, predicted_class, zero_division=0
                ),
                "f1": f1_score(actual_class, predicted_class, zero_division=0),
                "roc_auc": roc_auc_score(
                    actual_class, mean_probabilities[:, class_index]
                ),
                "average_precision": average_precision_score(
                    actual_class, mean_probabilities[:, class_index]
                ),
            }
        )
    metrics = pd.DataFrame(metrics_rows)
    metrics.to_csv(EVALUATION_DIR / "metrik_oof.csv", index=False)
    metrics_payload = {
        "best_model_name": artifact["best_model_name"],
        "metrics_per_class": {
            row["kelas"]: {
                metric: float(row[metric])
                for metric in (
                    "recall",
                    "precision",
                    "f1",
                    "roc_auc",
                    "average_precision",
                )
            }
            for row in metrics_rows
        },
        "confusion_matrix": {
            "labels": ["Diare", "Tidak Diare"],
            "matrix": matrix.tolist(),
        },
        "threshold": threshold,
        "dataset_sha256": dataset_sha256,
    }
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    metrics_json_path = METRICS_DIR / "metrik_oof.json"
    with metrics_json_path.open("w", encoding="utf-8") as file:
        json.dump(metrics_payload, file, ensure_ascii=False, indent=2)
        file.write("\n")

    permutation_splitter = StratifiedKFold(
        n_splits=N_SPLITS, shuffle=True, random_state=RANDOM_STATE
    )
    permutation_scores = {column: [] for column in features.columns}
    for fold_number, (train_indices, test_indices) in enumerate(
        permutation_splitter.split(features, target), start=1
    ):
        fold_model = clone(model)
        fold_model.fit(features.iloc[train_indices], target.iloc[train_indices])
        importance = permutation_importance(
            fold_model,
            features.iloc[test_indices],
            target.iloc[test_indices],
            scoring="f1_macro",
            n_repeats=PERMUTATION_REPEATS,
            random_state=RANDOM_STATE + fold_number,
            n_jobs=-1,
        )
        for column, scores in zip(features.columns, importance.importances):
            permutation_scores[column].append(scores)
    permutation_rows = [
        {
            "feature": column,
            "importance_mean": float(np.mean(np.concatenate(fold_scores))),
            "importance_std": float(np.std(np.concatenate(fold_scores))),
            "n_splits": N_SPLITS,
            "n_repeats_per_split": PERMUTATION_REPEATS,
            "scoring": "f1_macro",
        }
        for column, fold_scores in permutation_scores.items()
    ]
    permutation_frame = pd.DataFrame(permutation_rows).sort_values(
        "importance_mean", ascending=False
    )
    permutation_path = EVALUATION_DIR / "permutation_importance.csv"
    permutation_frame.to_csv(permutation_path, index=False)

    misclassified_positions = np.flatnonzero(predicted != actual)
    errors = features.iloc[misclassified_positions].copy()
    errors.insert(0, "Nomor Baris Dataset", misclassified_positions + 2)
    errors["Status Diare Aktual"] = [
        "Diare" if label == 1 else "Tidak Diare" for label in actual[misclassified_positions]
    ]
    errors["Status Diare Prediksi"] = [
        "Diare" if label == 1 else "Tidak Diare"
        for label in predicted[misclassified_positions]
    ]
    errors["Probabilitas Diare"] = mean_probabilities[
        misclassified_positions, positive_index
    ]
    errors.to_csv(EVALUATION_DIR / "salah_tebak.csv", index=False)

    print(f"Model: {artifact['best_model_name']}")
    print(f"Evaluasi: cross_val_predict, RepeatedStratifiedKFold {N_SPLITS}x{N_REPEATS}")
    print(f"Ambang Diare: {threshold:.2f}")
    print("\nConfusion matrix (baris=aktual, kolom=prediksi):")
    print(matrix_frame.to_string())
    print("\nMetrik agregat dari probabilitas out-of-fold:")
    print(metrics.to_string(index=False, float_format=lambda value: f"{value:.4f}"))
    print("\nJSON metrik OOF:")
    print(json.dumps(metrics_payload, ensure_ascii=False, indent=2))
    print(f"\nJumlah salah tebak: {len(errors)}")
    print(f"Permutation importance: {permutation_path}")
    print(f"Artefak evaluasi: {EVALUATION_DIR}; metrik JSON: {metrics_json_path}")
    if "ID BALITA" in errors.columns:
        raise AssertionError("ID BALITA tidak boleh masuk daftar salah tebak.")


if __name__ == "__main__":
    main()
