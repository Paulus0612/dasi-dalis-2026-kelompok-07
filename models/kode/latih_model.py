import inspect
import json
import platform
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import (
    GridSearchCV,
    RepeatedStratifiedKFold,
    cross_validate,
)
from sklearn.pipeline import Pipeline

if __package__:
    from .umum import (
        DATA_PATH,
        EXPERIMENTS_DIR,
        FEATURE_COLUMNS,
        METRICS_DIR,
        TARGET_MAPPING,
        TRAINED_DIR,
        build_preprocessor,
        load_dataset,
        sha256_file,
    )
else:
    from umum import (
        DATA_PATH,
        EXPERIMENTS_DIR,
        FEATURE_COLUMNS,
        METRICS_DIR,
        TARGET_MAPPING,
        TRAINED_DIR,
        build_preprocessor,
        load_dataset,
        sha256_file,
    )


RANDOM_STATE = 42
N_SPLITS = 5
N_REPEATS = 10
DEFAULT_THRESHOLD = 0.5


def make_class_scorer(class_label: int, metric: str):
    def scorer(estimator, features, target):
        prediction = estimator.predict(features)
        class_index = list(estimator.classes_).index(class_label)
        positive_target = np.asarray(target) == class_label
        positive_prediction = prediction == class_label

        if metric == "recall":
            return recall_score(positive_target, positive_prediction, zero_division=0)
        if metric == "precision":
            return precision_score(
                positive_target, positive_prediction, zero_division=0
            )
        if metric == "f1":
            return f1_score(positive_target, positive_prediction, zero_division=0)
        if metric == "roc_auc":
            probability = estimator.predict_proba(features)[:, class_index]
            return roc_auc_score(positive_target, probability)
        raise ValueError(f"Metrik tidak didukung: {metric}")

    return scorer


def macro_f1_scorer(estimator, features, target):
    return f1_score(target, estimator.predict(features), average="macro", zero_division=0)


SCORING = {
    f"{metric}_{label_name}": make_class_scorer(class_label, metric)
    for label_name, class_label in (("diare", 1), ("tidak_diare", 0))
    for metric in ("recall", "precision", "f1", "roc_auc")
}
SCORING["f1_macro"] = macro_f1_scorer


def model_grids() -> dict[str, tuple[object, dict[str, list[object]]]]:
    logistic_regression_grid = (
        {"classifier__alpha": [10.0, 1.0, 0.1]}
        if "alpha" in inspect.signature(LogisticRegression).parameters
        else {"classifier__C": [0.1, 1.0, 10.0]}
    )
    return {
        "LogisticRegression": (
            LogisticRegression(class_weight="balanced", max_iter=2000),
            logistic_regression_grid,
        ),
        "RandomForestClassifier": (
            RandomForestClassifier(
                class_weight="balanced",
                random_state=RANDOM_STATE,
                n_jobs=1,
            ),
            {
                "classifier__n_estimators": [200],
                "classifier__max_depth": [None, 10],
                "classifier__min_samples_leaf": [1, 3],
            },
        ),
        "HistGradientBoostingClassifier": (
            HistGradientBoostingClassifier(random_state=RANDOM_STATE),
            {
                "classifier__max_iter": [100, 200],
                "classifier__max_leaf_nodes": [15, 31],
            },
        ),
    }


def metric_columns() -> list[str]:
    return [
        "mean_test_f1_macro",
        "std_test_f1_macro",
        *[
            name
            for label in ("diare", "tidak_diare")
            for metric in ("recall", "precision", "f1", "roc_auc")
            for name in (f"mean_test_{metric}_{label}", f"std_test_{metric}_{label}")
        ],
    ]


def summarize_best_row(row: pd.Series) -> dict[str, object]:
    summary: dict[str, object] = {
        "f1_macro": {
            "mean": float(row["mean_test_f1_macro"]),
            "std": float(row["std_test_f1_macro"]),
        }
    }
    for label_name, label_display in (
        ("diare", "Diare"),
        ("tidak_diare", "Tidak Diare"),
    ):
        summary[label_display] = {
            metric: {
                "mean": float(row[f"mean_test_{metric}_{label_name}"]),
                "std": float(row[f"std_test_{metric}_{label_name}"]),
            }
            for metric in ("recall", "precision", "f1", "roc_auc")
        }
    return summary


def evaluate_baselines(
    features: pd.DataFrame,
    target: pd.Series,
    splitter: RepeatedStratifiedKFold,
) -> pd.DataFrame:
    baselines = {
        "DummyClassifier_most_frequent": DummyClassifier(strategy="most_frequent"),
        "DummyClassifier_stratified": DummyClassifier(
            strategy="stratified", random_state=RANDOM_STATE
        ),
    }
    rows = []
    for model_name, classifier in baselines.items():
        pipeline = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("classifier", classifier),
            ]
        )
        scores = cross_validate(
            pipeline,
            features,
            target,
            scoring=SCORING,
            cv=splitter,
            n_jobs=-1,
            error_score="raise",
        )
        row: dict[str, object] = {
            "model": model_name,
            "params": json.dumps(
                {
                    "classifier__strategy": classifier.strategy,
                    **(
                        {"classifier__random_state": RANDOM_STATE}
                        if classifier.strategy == "stratified"
                        else {}
                    ),
                },
                sort_keys=True,
            ),
            "is_best_for_model": False,
            "is_baseline": True,
        }
        for metric in SCORING:
            row[f"mean_test_{metric}"] = float(np.mean(scores[f"test_{metric}"]))
            row[f"std_test_{metric}"] = float(np.std(scores[f"test_{metric}"]))
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    data, features, target = load_dataset()
    dataset_sha256 = sha256_file(DATA_PATH)
    splitter = RepeatedStratifiedKFold(
        n_splits=N_SPLITS, n_repeats=N_REPEATS, random_state=RANDOM_STATE
    )
    print(f"Jumlah baris: {len(data)}")
    print(
        "Distribusi target: "
        + json.dumps(
            {
                label: int((target == encoded).sum())
                for label, encoded in TARGET_MAPPING.items()
            },
            ensure_ascii=False,
        )
    )
    print(
        f"Validasi: RepeatedStratifiedKFold {N_SPLITS} lipatan x "
        f"{N_REPEATS} ulangan, random_state={RANDOM_STATE}"
    )

    all_results: list[pd.DataFrame] = []
    best_model_name = ""
    best_search: GridSearchCV | None = None
    best_selection_score = float("-inf")

    for model_name, (classifier, parameter_grid) in model_grids().items():
        pipeline = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("classifier", classifier),
            ]
        )
        search = GridSearchCV(
            estimator=pipeline,
            param_grid=parameter_grid,
            scoring=SCORING,
            refit="f1_macro",
            cv=splitter,
            n_jobs=-1,
            return_train_score=False,
            error_score="raise",
        )
        search.fit(features, target)

        result = pd.DataFrame(search.cv_results_)
        result.insert(0, "model", model_name)
        result["params"] = result["params"].map(
            lambda parameters: json.dumps(parameters, sort_keys=True)
        )
        result["is_best_for_model"] = False
        result["is_baseline"] = False
        best_index = result["rank_test_f1_macro"].idxmin()
        result.loc[best_index, "is_best_for_model"] = True
        all_results.append(
            result[
                [
                    "model",
                    "params",
                    "is_best_for_model",
                    "is_baseline",
                    *metric_columns(),
                ]
            ]
        )

        best_row = result.loc[result["is_best_for_model"]].iloc[0]
        print(f"\n{model_name}")
        print(f"  parameter terbaik: {json.dumps(search.best_params_, sort_keys=True)}")
        print(f"  F1 macro: {search.best_score_:.4f}")
        for label_name, label_display in (
            ("diare", "Diare"),
            ("tidak_diare", "Tidak Diare"),
        ):
            for metric in ("recall", "precision", "f1", "roc_auc"):
                mean = best_row[f"mean_test_{metric}_{label_name}"]
                std = best_row[f"std_test_{metric}_{label_name}"]
                print(f"  {label_display} {metric}: {mean:.4f} ± {std:.4f}")

        if search.best_score_ > best_selection_score:
            best_model_name = model_name
            best_search = search
            best_selection_score = search.best_score_

    baseline_results = evaluate_baselines(features, target, splitter)
    all_results.append(
        baseline_results[
            [
                "model",
                "params",
                "is_best_for_model",
                "is_baseline",
                *metric_columns(),
            ]
        ]
    )

    EXPERIMENTS_DIR.mkdir(parents=True, exist_ok=True)
    experiments = pd.concat(all_results, ignore_index=True)
    experiments.to_csv(EXPERIMENTS_DIR / "eksperimen.csv", index=False)
    best_metrics_by_model = {
        model_name: summarize_best_row(
            model_rows.loc[model_rows["is_best_for_model"]].iloc[0]
        )
        for model_name, model_rows in experiments.loc[
            ~experiments["is_baseline"]
        ].groupby("model", sort=False)
    }
    baseline_metrics_by_model = {
        model_name: summarize_best_row(model_rows.iloc[0])
        for model_name, model_rows in experiments.loc[
            experiments["is_baseline"]
        ].groupby("model", sort=False)
    }

    if best_search is None:
        raise RuntimeError("GridSearchCV tidak menghasilkan model terbaik.")
    TRAINED_DIR.mkdir(parents=True, exist_ok=True)
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    trained_at_utc = datetime.now(timezone.utc).isoformat()
    metadata = {
        "dataset_sha256": dataset_sha256,
        "n_rows": int(len(data)),
        "class_counts": {
            label: int((target == encoded).sum())
            for label, encoded in TARGET_MAPPING.items()
        },
        "sklearn_version": sklearn.__version__,
        "pandas_version": pd.__version__,
        "python_version": platform.python_version(),
        "random_state": RANDOM_STATE,
        "n_splits": N_SPLITS,
        "n_repeats": N_REPEATS,
        "trained_at_utc": trained_at_utc,
    }
    artifact = {
        "model": best_search.best_estimator_,
        "features": list(FEATURE_COLUMNS),
        "threshold": DEFAULT_THRESHOLD,
        "class_mapping": TARGET_MAPPING,
        "best_model_name": best_model_name,
        "best_params": best_search.best_params_,
        "selection_metric": "f1_macro",
        **metadata,
    }
    model_path = TRAINED_DIR / "best_model.joblib"
    joblib.dump(artifact, model_path)
    metadata_path = METRICS_DIR / "metadata_model.json"
    with metadata_path.open("w", encoding="utf-8") as file:
        json.dump(
            {
                **metadata,
                "best_model_name": best_model_name,
                "best_metrics_by_model": best_metrics_by_model,
                "baseline_metrics_by_model": baseline_metrics_by_model,
            },
            file,
            ensure_ascii=False,
            indent=2,
        )
        file.write("\n")
    print(f"\nModel terbaik: {best_model_name} (F1 macro={best_selection_score:.4f})")
    print(f"Hasil eksperimen: {EXPERIMENTS_DIR / 'eksperimen.csv'}")
    print(f"Artefak model: {model_path}")
    print(f"Metadata model: {metadata_path}")
    print(f"SHA-256 dataset: {dataset_sha256}")
    print(f"Fitur tersimpan: {len(artifact['features'])}; ambang: {DEFAULT_THRESHOLD:.2f}")


if __name__ == "__main__":
    main()
