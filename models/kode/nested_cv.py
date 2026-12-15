import json

import numpy as np
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline

if __package__:
    from .latih_model import RANDOM_STATE, SCORING, model_grids
    from .umum import (
        DATA_PATH,
        METRICS_DIR,
        TARGET_MAPPING,
        build_preprocessor,
        load_dataset,
        sha256_file,
    )
else:
    from latih_model import RANDOM_STATE, SCORING, model_grids
    from umum import (
        DATA_PATH,
        METRICS_DIR,
        TARGET_MAPPING,
        build_preprocessor,
        load_dataset,
        sha256_file,
    )


N_OUTER_SPLITS = 5
N_INNER_SPLITS = 5


def fold_metrics(target, prediction, probabilities, classes) -> dict[str, object]:
    result: dict[str, object] = {
        "f1_macro": float(
            f1_score(target, prediction, average="macro", zero_division=0)
        )
    }
    for label_name, label in TARGET_MAPPING.items():
        actual_class = np.asarray(target) == label
        predicted_class = prediction == label
        class_index = list(classes).index(label)
        class_probability = probabilities[:, class_index]
        class_metrics = {
            "recall": float(
                recall_score(actual_class, predicted_class, zero_division=0)
            ),
            "precision": float(
                precision_score(actual_class, predicted_class, zero_division=0)
            ),
            "f1": float(f1_score(actual_class, predicted_class, zero_division=0)),
            "roc_auc": float(roc_auc_score(actual_class, class_probability)),
        }
        if label_name == "Tidak Diare":
            class_metrics["pr_auc"] = float(
                average_precision_score(actual_class, class_probability)
            )
        result[label_name] = class_metrics
    return result


def summarize(values: list[float]) -> dict[str, float]:
    return {
        "mean": float(np.mean(values)),
        "std": float(np.std(values)),
    }


def summarize_folds(folds: list[dict[str, object]]) -> dict[str, object]:
    summary: dict[str, object] = {
        "f1_macro": summarize(
            [float(fold["metrics"]["f1_macro"]) for fold in folds]
        )
    }
    for label_name in TARGET_MAPPING:
        metrics = folds[0]["metrics"][label_name]
        summary[label_name] = {
            metric: summarize(
                [float(fold["metrics"][label_name][metric]) for fold in folds]
            )
            for metric in metrics
        }
    summary["outer_folds"] = folds
    return summary


def main() -> None:
    _, features, target = load_dataset()
    dataset_sha256 = sha256_file(DATA_PATH)
    outer_splitter = StratifiedKFold(
        n_splits=N_OUTER_SPLITS, shuffle=True, random_state=RANDOM_STATE
    )
    outer_splits = list(outer_splitter.split(features, target))
    inner_splitter = StratifiedKFold(
        n_splits=N_INNER_SPLITS, shuffle=True, random_state=RANDOM_STATE
    )
    results: dict[str, object] = {}

    for model_name, (classifier, parameter_grid) in model_grids().items():
        fold_results = []
        for fold_number, (train_indices, test_indices) in enumerate(
            outer_splits, start=1
        ):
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
                cv=inner_splitter,
                n_jobs=-1,
                return_train_score=False,
                error_score="raise",
            )
            train_features = features.iloc[train_indices]
            train_target = target.iloc[train_indices]
            test_features = features.iloc[test_indices]
            test_target = target.iloc[test_indices]
            search.fit(train_features, train_target)
            best_estimator = search.best_estimator_
            probabilities = best_estimator.predict_proba(test_features)
            prediction = best_estimator.predict(test_features)
            fold_results.append(
                {
                    "fold": fold_number,
                    "best_params": search.best_params_,
                    "metrics": fold_metrics(
                        test_target.to_numpy(),
                        prediction,
                        probabilities,
                        best_estimator.classes_,
                    ),
                }
            )
        results[model_name] = summarize_folds(fold_results)
        macro = results[model_name]["f1_macro"]
        print(f"{model_name}: F1 macro {macro['mean']:.4f} ± {macro['std']:.4f}")

    payload = {
        "dataset_sha256": dataset_sha256,
        "outer_cv": {
            "splitter": "StratifiedKFold",
            "n_splits": N_OUTER_SPLITS,
            "shuffle": True,
            "random_state": RANDOM_STATE,
        },
        "inner_cv": {
            "splitter": "StratifiedKFold",
            "n_splits": N_INNER_SPLITS,
            "shuffle": True,
            "random_state": RANDOM_STATE,
            "scoring": sorted(SCORING),
            "refit": "f1_macro",
        },
        "metrics_by_model": results,
    }
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    output_path = METRICS_DIR / "nested_cv.json"
    with output_path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)
        file.write("\n")
    print(f"Hasil nested CV: {output_path}")


if __name__ == "__main__":
    main()
