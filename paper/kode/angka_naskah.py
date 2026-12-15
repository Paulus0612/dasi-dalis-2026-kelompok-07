#!/usr/bin/env python3
"""Generate aggregate journal tables and an age-group chart from the final dataset."""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import math
import os
import statistics
import sys
import tempfile
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[2]
INPUT_PATH = ROOT_DIR / "data" / "processed" / "dataset_diare_balita_final_clean.csv"
SCHEMA_PATH = ROOT_DIR / "app" / "preprocessing" / "schema.yaml"
OUTPUT_DIR = ROOT_DIR / "paper" / "figures"
MODEL_METRICS_PATH = ROOT_DIR / "models" / "metrics" / "metrik_oof.json"
MODEL_METADATA_PATH = ROOT_DIR / "models" / "metrics" / "metadata_model.json"
NESTED_CV_PATH = ROOT_DIR / "models" / "metrics" / "nested_cv.json"
BH_ALPHA = 0.05
OUTPUT_PATHS = (
    OUTPUT_DIR / "tab-01-karakteristik.csv",
    OUTPUT_DIR / "tab-02-faktor-vs-status.csv",
    OUTPUT_DIR / "fig-02-diare-per-kelompok-umur.png",
)

PRIVACY_THRESHOLD = 5
STATUS_LABELS = ("Diare", "Tidak Diare")
ANALYSIS_COLUMNS = (
    "Umur (bulan)",
    "Jenis Kelamin",
    "Kabupaten",
    "Status Diare",
    "Sumber Air",
    "Pengelolaan Air (Dimasak)",
    "Cuci tangan",
    "Imunisasi Rotavirus",
    "Jenis makanan dalam 24 jam terakhir",
)
FACTOR_COLUMNS = (
    "Sumber Air",
    "Pengelolaan Air (Dimasak)",
    "Cuci tangan",
    "Imunisasi Rotavirus",
    "Jenis makanan dalam 24 jam terakhir",
)
AGE_BANDS = (
    ("0–5 bulan", 0, 5),
    ("6–11 bulan", 6, 11),
    ("12–23 bulan", 12, 23),
    ("24–35 bulan", 24, 35),
    ("36–47 bulan", 36, 47),
    ("48–59 bulan", 48, 59),
)

TAB1_COLUMNS = (
    "jenis_baris",
    "variabel",
    "kategori",
    "jumlah_observasi",
    "penyebut_persentase",
    "persentase",
    "jumlah_missing_values",
    "statistik",
    "nilai_statistik",
    "catatan",
    "sha256_dataset_input",
    "schema_version",
)
TAB2_COLUMNS = (
    "jenis_baris",
    "variabel",
    "kategori",
    "jumlah_observasi_valid",
    "jumlah_diare",
    "jumlah_tidak_diare",
    "jumlah_target_tidak_valid",
    "penyebut_persentase",
    "persentase_diare",
    "persentase_tidak_diare",
    "jumlah_missing_values",
    "metode_uji",
    "statistik_uji",
    "p_value",
    "p_value_bh",
    "jumlah_uji_bh",
    "keputusan_bh",
    "cramers_v",
    "n_uji_valid",
    "minimum_expected_frequency",
    "proporsi_expected_di_bawah_5",
    "status_inferensial",
    "catatan",
    "sha256_dataset_input",
    "schema_version",
)


def load_dependencies() -> tuple[Any, Any, Any, Any, Any]:
    try:
        import pandas as pd
        import yaml
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import scipy
        from scipy import stats
    except ImportError as exc:
        raise RuntimeError(
            "Dependensi statistik belum tersedia pada interpreter ini. "
            "Diperlukan pandas, PyYAML, matplotlib, dan scipy; "
            "tidak ada dependensi yang dipasang oleh skrip."
        ) from exc
    return pd, yaml, plt, scipy, stats


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_model_results() -> tuple[dict[str, Any], dict[str, Any]]:
    dataset_hash = sha256_file(INPUT_PATH)
    results: list[tuple[str, dict[str, Any]]] = []
    for label, path in (
        ("metrik OOF", MODEL_METRICS_PATH),
        ("metadata model", MODEL_METADATA_PATH),
    ):
        if not path.is_file():
            raise FileNotFoundError(f"Artefak {label} tidak ditemukan: {path}")
        with path.open("r", encoding="utf-8") as metrics_file:
            results.append((label, json.load(metrics_file)))

    for label, result in results:
        if result.get("dataset_sha256") != dataset_hash:
            raise ValueError(
                f"Hash dataset pada {label} tidak cocok dengan CSV final "
                f"(SHA-256: {dataset_hash})."
            )

    metrics, metadata = results[0][1], results[1][1]
    if metrics.get("best_model_name") != metadata.get("best_model_name"):
        raise ValueError(
            "Nama model terbaik pada metrik OOF dan metadata tidak konsisten."
        )
    return metrics, metadata


def load_nested_results(dataset_hash: str, metadata: dict[str, Any]) -> dict[str, Any]:
    """Read nested CV independently from the repeated CV and OOF results."""
    with NESTED_CV_PATH.open("r", encoding="utf-8") as source:
        nested = json.load(source)
    if nested.get("dataset_sha256") != dataset_hash:
        raise ValueError("Hash dataset pada nested CV tidak cocok dengan CSV final.")
    models = nested["metrics_by_model"]
    if set(models) != set(metadata["best_metrics_by_model"]):
        raise ValueError("Daftar model nested CV dan metadata berbeda.")
    n_splits = nested["outer_cv"]["n_splits"]
    for model in models.values():
        folds = model["outer_folds"]
        if n_splits < 2 or sorted(f["fold"] for f in folds) != list(range(1, n_splits + 1)):
            raise ValueError("Lipatan luar nested CV tidak lengkap.")
        # The stored summaries use population SD (ddof=0).
        for key in ("f1_macro", "Diare", "Tidak Diare"):
            if key == "f1_macro":
                summaries = [(model[key], [f["metrics"][key] for f in folds])]
            else:
                summaries = [
                    (summary, [f["metrics"][key][metric] for f in folds])
                    for metric, summary in model[key].items()
                ]
            for summary, values in summaries:
                if not all(math.isfinite(v) and 0 <= v <= 1 for v in values):
                    raise ValueError("Nilai metrik nested CV tidak valid.")
                if not (math.isclose(summary["mean"], statistics.mean(values), abs_tol=1e-9)
                        and math.isclose(summary["std"], statistics.pstdev(values), abs_tol=1e-9)):
                    raise ValueError("Ringkasan nested CV tidak cocok dengan lipatan luar.")
    return nested


def validate_model_counts(frame: Any, metrics: dict[str, Any], metadata: dict[str, Any]) -> None:
    """Check aggregate target totals and metrics derivable from the OOF matrix."""
    counts = {label: int(frame["Status Diare"].eq(label).sum()) for label in STATUS_LABELS}
    if sum(counts.values()) != len(frame):
        raise ValueError("Label target kosong atau tidak dikenal.")
    if metadata.get("n_rows") != len(frame) or metadata.get("class_counts") != counts:
        raise ValueError("Jumlah pencatatan/kelas pada metadata model tidak cocok.")
    confusion = metrics["confusion_matrix"]
    matrix = confusion["matrix"]
    if (confusion["labels"] != list(STATUS_LABELS) or len(matrix) != 2
            or any(len(row) != 2 for row in matrix)
            or any(type(v) is not int or v < 0 for row in matrix for v in row)):
        raise ValueError("Kontrak confusion matrix OOF tidak valid.")
    if [sum(row) for row in matrix] != [counts[label] for label in STATUS_LABELS]:
        raise ValueError("Total confusion matrix OOF tidak cocok dengan kelas dataset.")
    for i, label in enumerate(STATUS_LABELS):
        tp = matrix[i][i]
        actual = sum(matrix[i])
        predicted = sum(row[i] for row in matrix)
        expected = {
            "recall": tp / actual if actual else 0.0,
            "precision": tp / predicted if predicted else 0.0,
            "f1": 2 * tp / (actual + predicted) if actual + predicted else 0.0,
        }
        for metric, value in expected.items():
            if not math.isclose(metrics["metrics_per_class"][label][metric], value, abs_tol=1e-9):
                raise ValueError("Metrik OOF tidak cocok dengan confusion matrix.")


def format_indonesian_number(value: int | float) -> str:
    return f"{float(value):.4f}".replace(".", ",")


def format_model_tables(metrics: dict[str, Any]) -> str:
    matrix = metrics["confusion_matrix"]["matrix"]
    if has_small_positive(value for row in matrix for value in row):
        return "Tabel 3 dan 4 OOF tidak dilaporkan untuk menjaga kerahasiaan sel kecil."
    lines = [
        f"Tabel 3. Metrik OOF {metrics['best_model_name']}",
        "Kelas | Recall | Precision | F1 | ROC-AUC | Average precision",
    ]
    for class_name in ("Diare", "Tidak Diare"):
        class_metrics = metrics["metrics_per_class"][class_name]
        lines.append(
            f"{class_name} | "
            + " | ".join(
                format_indonesian_number(class_metrics[metric])
                for metric in (
                    "recall",
                    "precision",
                    "f1",
                    "roc_auc",
                    "average_precision",
                )
            )
        )

    lines.extend(
        (
            "Tabel 4. Confusion matrix OOF",
            "Kelas aktual | Prediksi Diare | Prediksi Tidak Diare",
            "Aktual Diare | "
            + " | ".join(format_indonesian_number(value) for value in matrix[0]),
            "Aktual Tidak Diare | "
            + " | ".join(format_indonesian_number(value) for value in matrix[1]),
        )
    )
    return "\n".join(lines)


def format_validation_tables(metadata: dict[str, Any], nested: dict[str, Any]) -> str:
    """Summaries for manuscript; never mix folds with OOF metrics."""
    def pair(summary: dict[str, Any]) -> str:
        return (format_indonesian_number(summary["mean"]) + " ± "
                + format_indonesian_number(summary["std"]))

    lines = ["Repeated CV: rata-rata ± SD; baseline bukan kandidat model terbaik",
             "Model | F1 macro | Recall Diare | Recall Tidak Diare"]
    for group in ("baseline_metrics_by_model", "best_metrics_by_model"):
        for name, values in metadata[group].items():
            lines.append(" | ".join((name, pair(values["f1_macro"]),
                                    pair(values["Diare"]["recall"]),
                                    pair(values["Tidak Diare"]["recall"]))))
    lines.extend(["Nested CV: rata-rata ± SD lipatan luar",
                  "Model | F1 macro | Recall Tidak Diare | Precision Tidak Diare | F1 Tidak Diare | ROC-AUC Tidak Diare | PR-AUC Tidak Diare"])
    for name, values in nested["metrics_by_model"].items():
        minority = values["Tidak Diare"]
        lines.append(" | ".join([name, pair(values["f1_macro"])] + [
            pair(minority[key]) for key in ("recall", "precision", "f1", "roc_auc", "pr_auc")
        ]))
    return "\n".join(lines)


def missing_mask(series: Any) -> Any:
    """Treat empty and whitespace-only CSV fields as missing, not literal tokens."""
    return series.isna() | series.astype("string").str.fullmatch(r"\s*", na=False)


def suppress_categories(counts: Any, threshold: int) -> set[Any]:
    """Suppress small categories and one complementary category when needed."""
    if counts.empty:
        return set()
    primary = {
        key for key, value in counts.items() if 0 < int(value) < threshold
    }
    if not primary:
        return set()
    suppressed = set(primary)
    candidates = [
        (key, int(value))
        for key, value in counts.items()
        if key not in primary and int(value) > 0
    ]
    if candidates:
        complementary = max(candidates, key=lambda item: item[1])[0]
        suppressed.add(complementary)
    return suppressed


def visible_count(value: int) -> int | str:
    if 0 < value < PRIVACY_THRESHOLD:
        return "SUPPRESSED (<5)"
    return int(value)


def has_small_positive(values: Any, threshold: int = PRIVACY_THRESHOLD) -> bool:
    return any(0 < int(value) < threshold for value in values)


def ordered_age_categories(categories: Any) -> list[str]:
    order = [label for label, _, _ in AGE_BANDS]
    order.extend(
        (
            "60 bulan (NEEDS CONFIRMATION)",
            ">60 bulan (perlu verifikasi)",
            "Umur tidak valid",
            "Umur missing",
        )
    )
    present = set(categories)
    return [label for label in order if label in present]


def add_metadata(record: dict[str, Any], dataset_hash: str, schema_version: str) -> dict[str, Any]:
    record["sha256_dataset_input"] = dataset_hash
    record["schema_version"] = schema_version
    return record


def read_schema(yaml: Any) -> dict[str, Any]:
    with SCHEMA_PATH.open("r", encoding="utf-8") as schema_file:
        schema = yaml.safe_load(schema_file)
    if not isinstance(schema, dict):
        raise ValueError(f"Schema tidak berbentuk mapping: {SCHEMA_PATH}")
    required_keys = ("schema_version", "required_original_columns", "reserved_derived_columns")
    missing_keys = [key for key in required_keys if key not in schema]
    if missing_keys:
        raise ValueError(f"Schema tidak lengkap; kunci hilang: {missing_keys}")
    return schema


def age_groups(pd: Any, age: Any) -> tuple[Any, Any, Any]:
    numeric = pd.to_numeric(age, errors="coerce")
    missing = missing_mask(age)
    valid = numeric.notna() & numeric.ge(0) & numeric.mod(1).eq(0)
    invalid = ~missing & ~valid

    labels = pd.Series(pd.NA, index=age.index, dtype="string")
    for label, lower, upper in AGE_BANDS:
        labels.loc[valid & numeric.between(lower, upper)] = label
    labels.loc[valid & numeric.eq(60)] = "60 bulan (NEEDS CONFIRMATION)"
    labels.loc[valid & numeric.gt(60)] = ">60 bulan (perlu verifikasi)"
    labels.loc[invalid] = "Umur tidak valid"
    labels.loc[missing] = "Umur missing"
    return labels, numeric.where(valid), valid


def category_counts(series: Any) -> Any:
    return series.loc[~missing_mask(series)].value_counts(dropna=True).sort_index()


def characteristic_rows(
    pd: Any,
    frame: Any,
    dataset_hash: str,
    schema_version: str,
    age_labels: Any,
    age_numeric: Any,
    age_valid: Any,
    canonical_column_count: int,
) -> Any:
    rows: list[dict[str, Any]] = []
    total = int(len(frame))
    protected_variables: set[str] = {
        variable
        for variable in ANALYSIS_COLUMNS
        if 0 < int(missing_mask(frame[variable]).sum()) < PRIVACY_THRESHOLD
    }

    def append(record: dict[str, Any]) -> None:
        rows.append(add_metadata(record, dataset_hash, schema_version))

    append(
        {
            "jenis_baris": "ringkasan",
            "variabel": "Jumlah observasi",
            "kategori": "Seluruh pencatatan",
            "jumlah_observasi": total,
            "penyebut_persentase": total,
            "catatan": "Satu baris adalah satu observasi/pencatatan, bukan bukti individu unik.",
        }
    )
    append(
        {
            "jenis_baris": "validasi_schema",
            "variabel": "Jumlah kolom aktual",
            "kategori": "CSV input dibanding schema canonical",
            "jumlah_observasi": int(len(frame.columns)),
            "statistik": "jumlah_kolom_canonical",
            "nilai_statistik": canonical_column_count,
            "catatan": (
                "Kolom aktual dan canonical cocok."
                if len(frame.columns) == canonical_column_count
                else (
                    "Schema mismatch; kolom aktual dipakai tanpa mengubah preprocessing."
                )
            ),
        }
    )

    for variable in ("Status Diare", "Jenis Kelamin", "Kabupaten"):
        series = frame[variable]
        counts = category_counts(series)
        withhold_distribution = (
            bool(suppress_categories(counts, PRIVACY_THRESHOLD))
            or variable in protected_variables
        )
        if withhold_distribution:
            protected_variables.add(variable)
            append(
                {
                    "jenis_baris": "distribusi_kategori",
                    "variabel": variable,
                    "kategori": "Distribusi disembunyikan untuk privasi",
                    "jumlah_observasi": None,
                    "penyebut_persentase": None,
                    "persentase": None,
                    "jumlah_missing_values": "SUPPRESSED (privasi)",
                    "catatan": (
                        "Seluruh distribusi disembunyikan karena terdapat nilai "
                        "di bawah ambang; tidak ada jumlah atau penyebut yang diterbitkan."
                    ),
                }
            )
            continue

        valid_series = series.loc[~missing_mask(series)]
        denominator = int(len(valid_series))
        missing_total = int(missing_mask(series).sum())
        for category, count in counts.items():
            append(
                {
                    "jenis_baris": "distribusi_kategori",
                    "variabel": variable,
                    "kategori": str(category),
                    "jumlah_observasi": int(count),
                    "penyebut_persentase": denominator,
                    "persentase": 100.0 * int(count) / denominator if denominator else None,
                    "jumlah_missing_values": visible_count(missing_total),
                    "catatan": "Persentase menggunakan penyebut kategori valid pada variabel.",
                }
            )

    age_denominator = total
    age_counts = age_labels.value_counts(dropna=False).sort_index()
    age_counts = age_counts.loc[age_counts.index.notna()]
    age_values = age_numeric.loc[age_valid]
    age_valid_count = int(age_values.count())
    age_missing_count = int(missing_mask(frame["Umur (bulan)"]).sum())
    age_suppressed = (
        bool(suppress_categories(age_counts, PRIVACY_THRESHOLD))
        or 0 < age_valid_count < PRIVACY_THRESHOLD
        or 0 < age_missing_count < PRIVACY_THRESHOLD
    )
    if age_suppressed:
        protected_variables.add("Umur (bulan)")
        append(
            {
                "jenis_baris": "distribusi_kelompok_umur",
                "variabel": "Umur (bulan)",
                "kategori": "Distribusi disembunyikan untuk privasi",
                "jumlah_observasi": None,
                "penyebut_persentase": None,
                "persentase": None,
                "jumlah_missing_values": "SUPPRESSED (privasi)",
                "catatan": (
                    "Distribusi dan statistik umur disembunyikan karena terdapat "
                    "nilai di bawah ambang; tidak ada jumlah turunan yang diterbitkan."
                ),
            }
        )
        append(
            {
                "jenis_baris": "statistik_numerik",
                "variabel": "Umur (bulan)",
                "kategori": "Statistik disembunyikan untuk privasi",
                "jumlah_observasi": None,
                "jumlah_missing_values": "SUPPRESSED (privasi)",
                "statistik": None,
                "nilai_statistik": None,
                "catatan": "Tidak ada statistik turunan umur yang diterbitkan.",
            }
        )
    else:
        for category, count in age_counts.items():
            append(
                {
                    "jenis_baris": "distribusi_kelompok_umur",
                    "variabel": "Umur (bulan)",
                    "kategori": str(category),
                    "jumlah_observasi": int(count),
                    "penyebut_persentase": age_denominator,
                    "persentase": (
                        100.0 * int(count) / age_denominator if age_denominator else None
                    ),
                    "jumlah_missing_values": visible_count(age_missing_count),
                    "catatan": (
                        "Umur 60 bulan perlu konfirmasi; umur tidak valid dan missing dipisahkan."
                    ),
                }
            )
        age_statistics = (
            ("jumlah_valid", age_valid_count),
            ("median", age_values.median()),
            ("Q1", age_values.quantile(0.25)),
            ("Q3", age_values.quantile(0.75)),
            ("IQR", age_values.quantile(0.75) - age_values.quantile(0.25)),
        )
        for statistic, value in age_statistics:
            append(
                {
                    "jenis_baris": "statistik_numerik",
                    "variabel": "Umur (bulan)",
                    "kategori": "Nilai nonnegatif integer; termasuk umur di atas 60",
                    "jumlah_observasi": age_valid_count,
                    "penyebut_persentase": None,
                    "jumlah_missing_values": visible_count(age_missing_count),
                    "statistik": statistic,
                    "nilai_statistik": value,
                    "catatan": (
                        "Umur 60 bulan tetap dihitung; interpretasi cakupan NEEDS CONFIRMATION."
                    ),
                }
            )

    for variable in ANALYSIS_COLUMNS:
        missing_total = int(missing_mask(frame[variable]).sum())
        missing_display = (
            "SUPPRESSED (privasi)"
            if variable in protected_variables
            else visible_count(missing_total)
        )
        append(
            {
                "jenis_baris": "missing_values",
                "variabel": variable,
                "kategori": "Missing",
            "jumlah_observasi": missing_display,
            "jumlah_missing_values": missing_display,
            "catatan": (
                "Jumlah missing disembunyikan bersama distribusi terkait."
                if variable in protected_variables
                else "Nilai missing ditampilkan hanya jika nol atau memenuhi ambang."
            ),
            }
        )

    return pd.DataFrame(rows, columns=TAB1_COLUMNS)


def normalized_factor(variable: str, series: Any) -> Any:
    normalized = series.copy()
    if variable == "Sumber Air":
        normalized = normalized.replace({"Sumur": "Air sumur", "PDAM": "Air PDAM"})
    return normalized


def run_association_test(stats: Any, table: Any) -> dict[str, Any]:
    if table.empty or table.shape[0] < 2 or table.shape[1] != 2:
        return {
            "metode_uji": "Tidak dilakukan",
            "statistik_uji": None,
            "p_value": None,
            "minimum_expected_frequency": None,
            "proporsi_expected_di_bawah_5": None,
            "status_inferensial": "Tidak cukup kategori/status untuk pengujian.",
        }
    if (table.sum(axis=0) == 0).any():
        return {
            "metode_uji": "Tidak dilakukan",
            "statistik_uji": None,
            "p_value": None,
            "minimum_expected_frequency": None,
            "proporsi_expected_di_bawah_5": None,
            "status_inferensial": "Kedua kategori Status Diare tidak tersedia.",
        }

    chi_result = stats.chi2_contingency(table.to_numpy(), correction=False)
    expected = chi_result.expected_freq
    small_expected_share = float((expected < 5).sum() / expected.size)
    expected_minimum = float(expected.min())
    chi_assumptions_met = expected_minimum >= 1 and small_expected_share <= 0.20

    if chi_assumptions_met:
        method = "Chi-square Pearson"
        statistic = float(chi_result.statistic)
        p_value = float(chi_result.pvalue)
    elif table.shape == (2, 2):
        fisher_result = stats.fisher_exact(table.to_numpy(), alternative="two-sided")
        method = "Fisher Exact (2x2)"
        statistic = float(fisher_result.statistic)
        p_value = float(fisher_result.pvalue)
    else:
        monte_carlo_type = getattr(stats, "MonteCarloMethod", None)
        if monte_carlo_type is None:
            return {
                "metode_uji": "Tidak dilakukan",
                "statistik_uji": None,
                "p_value": None,
                "minimum_expected_frequency": expected_minimum,
                "proporsi_expected_di_bawah_5": small_expected_share,
                "status_inferensial": (
                    "Expected frequency tidak memadai; metode exact/Monte Carlo "
                    "tidak tersedia pada versi SciPy ini."
                ),
            }
        try:
            monte_carlo = monte_carlo_type(
                n_resamples=10_000,
                rng=__import__("numpy").random.default_rng(42),
            )
            exact_result = stats.chi2_contingency(
                table.to_numpy(), correction=False, method=monte_carlo
            )
        except (TypeError, ValueError, AttributeError) as exc:
            return {
                "metode_uji": "Tidak dilakukan",
                "statistik_uji": None,
                "p_value": None,
                "minimum_expected_frequency": expected_minimum,
                "proporsi_expected_di_bawah_5": small_expected_share,
                "status_inferensial": f"Metode Monte Carlo tidak berhasil: {exc}",
            }
        method = "Chi-square dengan p-value Monte Carlo"
        statistic = float(exact_result.statistic)
        p_value = float(exact_result.pvalue)

    return {
        "metode_uji": method,
        "statistik_uji": statistic,
        "p_value": p_value,
        "minimum_expected_frequency": expected_minimum,
        "proporsi_expected_di_bawah_5": small_expected_share,
        "status_inferensial": (
            "BELUM TERVERIFIKASI: independensi antarobservasi belum dipastikan. "
            "Hasil hanya asosiasi, bukan sebab-akibat."
        ),
    }


def benjamini_hochberg(p_values: list[float | None]) -> list[float | None]:
    """BH for a fixed planned family; unavailable tests have internal p=1.

    Unavailable/private tests contribute to m but their values are never released.
    The correction is independent of the actual p-values of withheld tables.
    """
    if not p_values:
        return []
    numeric = []
    for p in p_values:
        if p is None:
            numeric.append(1.0)
        else:
            value = float(p)
            if not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError("p-value harus terhingga dan berada pada interval [0,1].")
            numeric.append(value)
    order = sorted(range(len(numeric)), key=numeric.__getitem__)
    adjusted: list[float | None] = [None] * len(numeric)
    running = 1.0
    for rank in range(len(order), 0, -1):
        index = order[rank - 1]
        running = min(running, numeric[index] * len(order) / rank)
        if p_values[index] is not None:
            adjusted[index] = running
    return adjusted


def factor_rows(
    pd: Any,
    stats: Any,
    frame: Any,
    dataset_hash: str,
    schema_version: str,
) -> Any:
    rows: list[dict[str, Any]] = []
    target = frame["Status Diare"]
    target_valid = target.isin(STATUS_LABELS)

    def append(record: dict[str, Any]) -> None:
        rows.append(add_metadata(record, dataset_hash, schema_version))

    invalid_target_count = int((~target_valid).sum())
    for variable in FACTOR_COLUMNS:
        factor = normalized_factor(variable, frame[variable])
        factor_valid = ~missing_mask(factor)
        usable = factor_valid & target_valid
        table = pd.crosstab(factor.loc[usable], target.loc[usable])
        table = table.reindex(columns=list(STATUS_LABELS), fill_value=0)
        category_missing = int(missing_mask(factor).sum())
        invalid_target_by_category = (
            factor.loc[factor_valid & ~target_valid].value_counts(dropna=True).to_dict()
        )
        class_totals = target.loc[target_valid].value_counts().reindex(STATUS_LABELS, fill_value=0)
        excluded_by_class = class_totals - table.sum(axis=0)
        has_suppression = (
            bool((table.to_numpy() < PRIVACY_THRESHOLD).any())
            or has_small_positive(excluded_by_class.values)
            or 0 < category_missing < PRIVACY_THRESHOLD
            or 0 < invalid_target_count < PRIVACY_THRESHOLD
            or has_small_positive(invalid_target_by_category.values())
        )

        if has_suppression:
            append(
                {
                    "jenis_baris": "kategori",
                    "variabel": variable,
                    "kategori": "Distribusi disembunyikan untuk privasi",
                    "catatan": (
                        "Seluruh tabel faktor disembunyikan karena terdapat nilai "
                        "di bawah ambang; jumlah, persentase, penyebut, dan uji tidak diterbitkan."
                    ),
                }
            )
            append(
                {
                    "jenis_baris": "missing_summary",
                    "variabel": variable,
                    "kategori": "Nilai faktor missing",
                    "jumlah_missing_values": "SUPPRESSED (privasi)",
                    "catatan": (
                        "Missing dan kategori faktor disembunyikan bersama untuk "
                        "mencegah rekonstruksi melalui penyebut."
                    ),
                }
            )
            append(
                {
                    "jenis_baris": "uji_asosiasi",
                    "variabel": variable,
                    "kategori": "Uji disembunyikan untuk privasi",
                    "metode_uji": "Tidak dipublikasikan",
                    "status_inferensial": (
                        "Tabel disembunyikan karena terdapat nilai di bawah ambang; "
                        "independensi antarobservasi belum tervalidasi."
                    ),
                    "catatan": (
                        "Tidak ada statistik, p-value, ukuran sampel, atau expected "
                        "frequency yang diterbitkan."
                    ),
                }
            )
            continue

        for category in table.index:
            diare = int(table.loc[category, "Diare"])
            tidak_diare = int(table.loc[category, "Tidak Diare"])
            denominator = diare + tidak_diare
            append(
                {
                    "jenis_baris": "kategori",
                    "variabel": variable,
                    "kategori": str(category),
                    "jumlah_observasi_valid": denominator,
                    "jumlah_diare": diare,
                    "jumlah_tidak_diare": tidak_diare,
                    "jumlah_target_tidak_valid": int(
                        invalid_target_by_category.get(category, 0)
                    ),
                    "penyebut_persentase": denominator,
                    "persentase_diare": (
                        100.0 * diare / denominator if denominator else None
                    ),
                    "persentase_tidak_diare": (
                        100.0 * tidak_diare / denominator if denominator else None
                    ),
                    "jumlah_missing_values": category_missing,
                    "catatan": (
                        "Persentase dihitung dalam kategori; denominator = "
                        "Diare + Tidak Diare valid."
                    ),
                }
            )

        append(
            {
                "jenis_baris": "missing_summary",
                "variabel": variable,
                "kategori": "Nilai faktor missing",
                "jumlah_missing_values": category_missing,
                "catatan": "Nilai missing bukan kategori valid dan tidak masuk tabel silang.",
            }
        )

        test = run_association_test(stats, table)
        append(
            {
                "jenis_baris": "uji_asosiasi",
                "variabel": variable,
                "kategori": "Keseluruhan tabel",
                "metode_uji": test["metode_uji"],
                "statistik_uji": test["statistik_uji"],
                "p_value": test["p_value"],
                "cramers_v": (
                    math.sqrt(float(stats.chi2_contingency(table.to_numpy(), correction=False).statistic)
                              / (int(table.to_numpy().sum()) * min(table.shape[0] - 1, table.shape[1] - 1)))
                    if test["p_value"] is not None else None
                ),
                "n_uji_valid": int(table.to_numpy().sum()),
                "minimum_expected_frequency": test["minimum_expected_frequency"],
                "proporsi_expected_di_bawah_5": test["proporsi_expected_di_bawah_5"],
                "status_inferensial": test["status_inferensial"],
                "catatan": (
                    "Uji asosiasi tidak membuktikan sebab-akibat; keputusan BH "
                    "bersifat eksploratif karena independensi belum dipastikan."
                ),
            }
        )
    # Exactly one omnibus test for each of the five planned factors.
    tests = [row for row in rows if row["jenis_baris"] == "uji_asosiasi"]
    if [row["variabel"] for row in tests] != list(FACTOR_COLUMNS):
        raise ValueError("Keluarga uji asosiasi tidak lengkap atau tidak unik.")
    adjusted = benjamini_hochberg([row.get("p_value") for row in tests])
    for row, p_bh in zip(tests, adjusted):
        if p_bh is None:
            continue
        row["p_value_bh"] = p_bh
        row["jumlah_uji_bh"] = len(FACTOR_COLUMNS)
        row["keputusan_bh"] = (
            "p_BH <= 0,05 (eksploratif)" if p_bh <= BH_ALPHA else "p_BH > 0,05"
        )
        row["catatan"] += (
            " BH mencakup lima faktor yang direncanakan; uji tidak tersedia/"
            "tidak dilaporkan dihitung sebagai p=1 secara internal, tanpa "
            "mempublikasikan p-value atau ukuran efeknya."
        )
    return pd.DataFrame(rows, columns=TAB2_COLUMNS)


def age_plot(
    pd: Any,
    plt: Any,
    frame: Any,
    age_labels: Any,
    dataset_hash: str,
    schema_version: str,
    output_path: Path,
) -> None:
    age_status = pd.DataFrame(
        {
            "kelompok_umur": age_labels,
            "Status Diare": frame["Status Diare"],
        }
    )
    valid_plot = age_status["Status Diare"].isin(STATUS_LABELS)
    table = pd.crosstab(
        age_status.loc[valid_plot, "kelompok_umur"],
        age_status.loc[valid_plot, "Status Diare"],
    ).reindex(columns=list(STATUS_LABELS), fill_value=0)
    ordered = ordered_age_categories(table.index)
    table = table.reindex(index=ordered)
    age_counts = age_labels.value_counts(dropna=True)
    invalid_status_count = int((~frame["Status Diare"].isin(STATUS_LABELS)).sum())
    withhold_plot = (
        has_small_positive(age_counts)
        or has_small_positive(table.to_numpy().ravel())
        or 0 < invalid_status_count < PRIVACY_THRESHOLD
    )

    fig, axis = plt.subplots(figsize=(7.5 / 2.54, 6.0 / 2.54))
    fig.subplots_adjust(left=0.26, right=0.98, bottom=0.22, top=0.76)
    fig.suptitle("Status diare menurut kelompok umur", fontsize=8, y=0.98)

    if withhold_plot:
        axis.set_axis_off()
        axis.text(
            0.5,
            0.5,
            "Grafik disembunyikan sesuai ambang privasi.",
            ha="center",
            va="center",
            transform=axis.transAxes,
            fontsize=8,
        )
    elif not table.empty:
        axis.set_axisbelow(True)
        axis.yaxis.grid(True, color="#d0d0d0", linewidth=0.4)
        visible = list(table.index)
        positions = list(range(len(visible)))
        width = 0.36
        diare_values = [int(table.loc[category, "Diare"]) for category in visible]
        tidak_values = [int(table.loc[category, "Tidak Diare"]) for category in visible]
        axis.bar(
            [position - width / 2 for position in positions],
            diare_values,
            width,
            label="Diare",
            color="#4d4d4d",
            edgecolor="black",
            linewidth=0.5,
        )
        axis.bar(
            [position + width / 2 for position in positions],
            tidak_values,
            width,
            label="Tidak Diare",
            color="#c7c7c7",
            edgecolor="black",
            linewidth=0.5,
            hatch="//",
        )
        axis.set_xticks(positions)
        labels = []
        for category in visible:
            if category in [label for label, _, _ in AGE_BANDS]:
                labels.append(category.replace(" bulan", ""))
            elif category == "60 bulan (NEEDS CONFIRMATION)":
                labels.append("60*")
            elif category == ">60 bulan (perlu verifikasi)":
                labels.append(">60")
            elif category == "Umur tidak valid":
                labels.append("Invalid")
            elif category == "Umur missing":
                labels.append("Missing")
            else:
                labels.append(str(category))
        rotation = 30 if len(labels) > 7 else 0
        axis.set_xticklabels(
            labels,
            rotation=rotation,
            ha="right" if rotation else "center",
        )
        handles, legend_labels = axis.get_legend_handles_labels()
        fig.legend(
            handles,
            legend_labels,
            frameon=False,
            fontsize=8,
            ncol=2,
            loc="upper center",
            bbox_to_anchor=(0.5, 0.93),
        )
        axis.set_xlabel("Kelompok umur (bulan)", fontsize=8, labelpad=5)
        axis.set_ylabel("Jumlah observasi", fontsize=8)
        axis.tick_params(axis="both", labelsize=8)
    else:
        axis.set_axis_off()
        axis.text(
            0.5,
            0.5,
            "Tidak ada kelompok umur yang dapat ditampilkan.",
            ha="center",
            va="center",
            transform=axis.transAxes,
            fontsize=8,
        )

    fig.savefig(
        output_path,
        dpi=300,
        format="png",
        metadata={
            "Title": "Status diare menurut kelompok umur",
            "Description": (
                f"Dataset SHA-256={dataset_hash}; schema_version={schema_version}"
            ),
        },
    )
    plt.close(fig)


def log_aggregate_summary(
    pd: Any,
    frame: Any,
    schema: dict[str, Any],
    dataset_hash: str,
    age_labels: Any,
) -> None:
    actual_columns = len(frame.columns)
    canonical_columns = len(schema["required_original_columns"]) + len(
        schema["reserved_derived_columns"]
    )
    logging.info("Jumlah observasi/pencatatan: %d", len(frame))
    logging.info("Jumlah kolom aktual: %d", actual_columns)
    logging.info("SHA-256 dataset: %s", dataset_hash)
    logging.info("Schema version: %s", schema["schema_version"])
    if actual_columns != canonical_columns:
        logging.warning(
            "Schema mismatch: artefak memiliki %d kolom; schema canonical menetapkan %d "
            "(%d sumber + %d turunan). Pipeline preprocessing tidak diubah.",
            actual_columns,
            canonical_columns,
            len(schema["required_original_columns"]),
            len(schema["reserved_derived_columns"]),
        )

    logging.info("Rincian distribusi hanya tersedia dalam artefak agregat setelah pemeriksaan privasi.")


def generate(args: argparse.Namespace) -> None:
    pd, yaml, plt, scipy, stats = load_dependencies()
    if not INPUT_PATH.is_file():
        raise FileNotFoundError(f"Dataset input tidak ditemukan: {INPUT_PATH}")
    model_metrics, model_metadata = load_model_results()
    if not SCHEMA_PATH.is_file():
        raise FileNotFoundError(f"Schema canonical tidak ditemukan: {SCHEMA_PATH}")
    existing = [path for path in OUTPUT_PATHS if path.exists()]
    if existing and not args.overwrite:
        raise FileExistsError(
            "Output sudah ada; gunakan --overwrite untuk menggantinya: "
            + ", ".join(str(path.relative_to(ROOT_DIR)) for path in existing)
        )

    schema = read_schema(yaml)
    frame = pd.read_csv(
        INPUT_PATH,
        dtype="string",
        keep_default_na=False,
        na_values=[""],
    )
    for column in frame.columns:
        frame[column] = frame[column].mask(missing_mask(frame[column]), pd.NA)

    missing_required = [column for column in ANALYSIS_COLUMNS if column not in frame.columns]
    if missing_required:
        raise ValueError(f"Kolom analisis wajib tidak ditemukan: {missing_required}")
    missing_schema_columns = [
        column for column in schema["required_original_columns"] if column not in frame.columns
    ]
    if missing_schema_columns:
        logging.warning(
            "Kolom sumber schema yang tidak tersedia pada CSV: %s",
            ", ".join(missing_schema_columns),
        )

    dataset_hash = sha256_file(INPUT_PATH)
    if dataset_hash != model_metrics["dataset_sha256"]:
        raise ValueError("Dataset berubah selama pembacaan.")
    validate_model_counts(frame, model_metrics, model_metadata)
    nested = load_nested_results(dataset_hash, model_metadata)
    age_labels, age_numeric, age_valid = age_groups(pd, frame["Umur (bulan)"])
    log_aggregate_summary(pd, frame, schema, dataset_hash, age_labels)
    canonical_columns = len(schema["required_original_columns"]) + len(
        schema["reserved_derived_columns"]
    )
    invalid_target = (
        ~missing_mask(frame["Status Diare"])
        & ~frame["Status Diare"].isin(STATUS_LABELS)
    )
    invalid_target_count = int(invalid_target.sum())
    if invalid_target_count:
        logging.warning(
            "Label Status Diare nonstandar tidak dimasukkan ke uji; jumlah=%s.",
            visible_count(invalid_target_count),
        )

    tab1 = characteristic_rows(
        pd,
        frame,
        dataset_hash,
        str(schema["schema_version"]),
        age_labels,
        age_numeric,
        age_valid,
        canonical_columns,
    )
    tab2 = factor_rows(
        pd,
        stats,
        frame,
        dataset_hash,
        str(schema["schema_version"]),
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="angka-naskah-", dir=OUTPUT_DIR) as temporary_dir:
        temporary = Path(temporary_dir)
        temp_tab1 = temporary / OUTPUT_PATHS[0].name
        temp_tab2 = temporary / OUTPUT_PATHS[1].name
        temp_figure = temporary / OUTPUT_PATHS[2].name
        tab1.to_csv(temp_tab1, index=False, encoding="utf-8")
        tab2.to_csv(temp_tab2, index=False, encoding="utf-8")
        age_plot(
            pd,
            plt,
            frame,
            age_labels,
            dataset_hash,
            str(schema["schema_version"]),
            temp_figure,
        )
        if sha256_file(INPUT_PATH) != dataset_hash:
            raise ValueError("Dataset berubah sebelum publikasi artefak.")
        for temp_path, final_path in zip(
            (temp_tab1, temp_tab2, temp_figure), OUTPUT_PATHS
        ):
            os.replace(temp_path, final_path)

    logging.info("CSV karakteristik: %s", OUTPUT_PATHS[0].relative_to(ROOT_DIR))
    logging.info("CSV faktor vs status: %s", OUTPUT_PATHS[1].relative_to(ROOT_DIR))
    logging.info("Grafik kelompok umur: %s", OUTPUT_PATHS[2].relative_to(ROOT_DIR))
    logging.info("SciPy version: %s", scipy.__version__)
    logging.info(
        "Model terpilih: %s; Python %s; scikit-learn %s; pandas %s",
        model_metadata["best_model_name"],
        model_metadata["python_version"],
        model_metadata["sklearn_version"],
        model_metadata["pandas_version"],
    )
    print(format_model_tables(model_metrics))
    print(format_validation_tables(model_metadata, nested))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace the three output artifacts if they already exist.",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        generate(args)
    except (FileNotFoundError, FileExistsError, ValueError, RuntimeError, KeyError, TypeError) as exc:
        logging.error("%s", exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
