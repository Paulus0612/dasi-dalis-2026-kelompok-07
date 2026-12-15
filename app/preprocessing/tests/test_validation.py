"""Synthetic unit tests for Phase 3.9 Data Validation."""

from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path
from collections import Counter

import pandas as pd
import yaml

from app.preprocessing.cleaning import clean_representations
from app.preprocessing.integrity import verify_integrity
from app.preprocessing.outlier_handling import ISSUE_COLUMNS
from app.preprocessing.standardization import standardize_categories
from app.preprocessing.transformation import (
    default_month_dictionary,
    default_target_mapping,
    transform_to_canonical_schema,
)
from app.preprocessing.validation import (
    InvalidBaselineProfileError,
    InvalidIssueInputError,
    InvalidRequiredRulesError,
    InvalidValidationSchemaError,
    default_required_rules,
    validate_output,
)


PACKAGE_PATH = Path(__file__).resolve().parents[1]
with (PACKAGE_PATH / "schema.yaml").open("r", encoding="utf-8") as file:
    SCHEMA = yaml.safe_load(file)
with (PACKAGE_PATH / "category_dictionary.yaml").open("r", encoding="utf-8") as file:
    CATEGORY_DICTIONARY = yaml.safe_load(file)

PRIMARY_COLUMNS = [item["canonical_name"] for item in SCHEMA["attributes"]]
DERIVED_COLUMNS = list(SCHEMA["reserved_derived_columns"])
COLUMNS = PRIMARY_COLUMNS + DERIVED_COLUMNS


def _baseline(rows: int = 1) -> dict:
    return {
        "row_count": rows,
        "primary_column_count": 21,
        "primary_missing": 10,
        "primary_filled": rows * 21 - 10,
        "primary_complete_rows": rows - 1,
    }


def _frame(row_count: int = 1) -> pd.DataFrame:
    rows = []
    for position in range(row_count):
        rows.append({
            "id_balita": "0001" if position == 0 else "000%d" % (position + 1),
            "umur_bulan": 12,
            "jenis_kelamin": "Laki-laki",
            "kabupaten": "Toba",
            "kecamatan": "Synthetics",
            "bb_kg": 9.5,
            "tb_cm": 76.0,
            "jenis_makanan_24_jam_terakhir": "ASI",
            "frekuensi_makan_24_jam_terakhir": 4,
            "sumber_air": "Air PDAM",
            "pengelolaan_air_dimasak": "Ya",
            "cuci_tangan": "Ya",
            "imunisasi_rotavirus": "Sudah",
            "frekuensi_bab_24_jam": 3,
            "bentuk_feses": "Cair",
            "tgl_diagnosa": "01/02/2024",
            "td": "90/60",
            "rr": 24,
            "suhu": 37.0,
            "spo2": 98,
            "status_diare_label": "Diare",
            "tanggal_lengkap": pd.Timestamp("2024-02-01"),
            "tahun": 2024,
            "bulan": 2,
            "presisi_waktu": "Tanggal lengkap",
            "status_diare": 1,
        })
    frame = pd.DataFrame(rows)
    for attribute in SCHEMA["attributes"]:
        column = attribute["canonical_name"]
        dtype = attribute["expected_destination_dtype"]
        if dtype == "string":
            frame[column] = frame[column].astype("string")
        elif dtype == "Int64":
            frame[column] = pd.array(frame[column], dtype="Int64")
        elif dtype == "Float64":
            frame[column] = pd.array(frame[column], dtype="Float64")
    frame["tanggal_lengkap"] = pd.to_datetime(frame["tanggal_lengkap"])
    frame["tahun"] = frame["tahun"].astype("Int64")
    frame["bulan"] = frame["bulan"].astype("Int64")
    frame["presisi_waktu"] = frame["presisi_waktu"].astype("string")
    frame["status_diare"] = frame["status_diare"].astype("Int64")
    frame["rr"] = frame["rr"].astype("Int64")
    return frame[COLUMNS]


def _verified_issues() -> list[dict]:
    return [{
        "row_position": None,
        "column_name": "Kabupaten",
        "rule_identifier": "integrity.geographic_verified",
        "issue_type": "geographic_reference_verified",
        "severity": "PASS",
        "review_status": "verified",
    }]


def _upstream_bundle(
    dataframe: pd.DataFrame,
    additional_issues: list[dict] | None = None,
) -> dict:
    source = pd.DataFrame({
        attribute["original_name"]: dataframe[attribute["canonical_name"]].tolist()
        for attribute in SCHEMA["attributes"]
    })
    locations = source[["Kabupaten", "Kecamatan"]].dropna().drop_duplicates()
    location_reference = list(
        locations.itertuples(index=False, name=None)
    )
    integrity = verify_integrity(source, "ID BALITA", location_reference or None)
    cleaned, cleaning = clean_representations(
        source,
        True,
        True,
        {"TD": "."},
        SCHEMA,
    )
    standardized, standardization = standardize_categories(
        cleaned,
        CATEGORY_DICTIONARY,
    )
    outlier_issues = pd.DataFrame(columns=ISSUE_COLUMNS)
    outlier_report = {
        "execution_status": "success",
        "rows_before": len(source),
        "rows_after": len(source),
        "columns_before": len(source.columns),
        "columns_after": len(source.columns),
        "column_count": len(source.columns),
        "rows_removed": 0,
        "columns_removed": 0,
        "data_retention_percentage": 100.0,
        "total_issue_events": 0,
        "issue_counts_by_type": {},
        "blocking_issue_count": 0,
        "warning_issue_count": 0,
        "quality_status": "PASS",
    }
    transformation_issues: list[dict] = []
    _, transformation_report = transform_to_canonical_schema(
        standardized,
        SCHEMA,
        "%d/%m/%Y",
        default_month_dictionary(),
        default_target_mapping(),
        transformation_issues,
    )

    extras = [
        issue for issue in (additional_issues or [])
        if issue.get("severity") != "PASS"
        and issue.get("issue_type") != "geographic_reference_verified"
    ]
    for issue in extras:
        if issue.get("issue_type") == "statistical_outlier":
            outlier_issues = pd.concat(
                [outlier_issues, pd.DataFrame([issue], columns=ISSUE_COLUMNS)],
                ignore_index=True,
            )
        elif not any(
            row.get("issue_type") == issue.get("issue_type")
            and row.get("row_position") == issue.get("row_position")
            and row.get("column_name") == issue.get("column_name")
            for row in transformation_issues
        ):
            transformation_issues.append(issue)

    _sync_issue_report(outlier_report, outlier_issues.to_dict(orient="records"), "outlier")
    _sync_issue_report(
        transformation_report,
        transformation_issues,
        "transformation",
    )
    return {
        "integrity_report": integrity,
        "cleaning_report": cleaning,
        "standardization_report": standardization,
        "outlier_issues": outlier_issues,
        "outlier_report": outlier_report,
        "transformation_issues": transformation_issues,
        "transformation_report": transformation_report,
    }


def _sync_issue_report(report: dict, issues: list[dict], stage: str) -> None:
    by_type = Counter(issue["issue_type"] for issue in issues)
    blocking = sum(issue["severity"] == "FAIL" for issue in issues)
    warning = sum(issue["severity"] == "WARNING" for issue in issues)
    status = "FAIL" if blocking else "WARNING" if warning else "PASS"
    if stage == "outlier":
        report["total_issue_events"] = len(issues)
        report["issue_counts_by_type"] = dict(by_type)
        report["blocking_issue_count"] = blocking
        report["warning_issue_count"] = warning
        report["quality_status"] = status
    else:
        report["issue_counts_by_type"] = dict(by_type)
        report["issue_counts_by_column"] = dict(
            Counter(issue["column_name"] for issue in issues)
        )
        report["blocking_issue_count"] = blocking
        report["warning_issue_count"] = warning
        report["conversion_error_count"] = blocking
        report["pending_decision_issue_count"] = warning
        report["quality_status"] = status


class ValidateOutputTests(unittest.TestCase):
    def setUp(self) -> None:
        self.schema = copy.deepcopy(SCHEMA)
        self.rules = default_required_rules()
        self.baseline = _baseline()
        self.frame = _frame()

    def _run(self, frame=None, rules=None, issues=None, baseline=None):
        candidate = frame if frame is not None else self.frame
        if (
            candidate.empty
            or candidate.columns.has_duplicates
            or list(candidate.columns) != COLUMNS
        ):
            upstream = _upstream_bundle(self.frame)
        else:
            if issues is not None and not isinstance(issues, (list, tuple)):
                upstream = issues
            else:
                upstream = _upstream_bundle(candidate, issues)
        return validate_output(
            candidate,
            self.schema,
            rules if rules is not None else self.rules,
            upstream,
            baseline if baseline is not None else _baseline(len(candidate)),
        )

    def test_valid_input_returns_pass(self) -> None:
        report = self._run()
        self.assertEqual(report["quality_gate"], "PASS")
        self.assertEqual(report["execution_status"], "success")
        self.assertEqual(report["baseline_provenance"], "not verified")
        self.assertFalse(report["export_eligibility"]["final_export_eligible"])

    def test_warning_scenario_with_outlier(self) -> None:
        issues = _verified_issues() + [{
            "row_position": 0,
            "column_name": "Suhu",
            "rule_identifier": "iqr",
            "issue_type": "statistical_outlier",
            "severity": "WARNING",
            "review_status": "pending_review",
        }]
        report = self._run(issues=issues)
        self.assertEqual(report["quality_gate"], "WARNING")
        self.assertEqual(report["baseline_provenance"], "not verified")
        self.assertFalse(report["export_eligibility"]["candidate_export_eligible"])
        self.assertFalse(report["export_eligibility"]["final_export_eligible"])

    def test_upstream_fail_is_not_hidden_by_execution_success(self) -> None:
        issues = _verified_issues() + [{
            "row_position": None,
            "column_name": "Tgl Diagnosa",
            "rule_identifier": "conversion",
            "issue_type": "conversion_error",
            "severity": "FAIL",
            "review_status": "unresolved",
        }]
        report = self._run(issues=issues)
        self.assertEqual(report["quality_gate"], "FAIL")
        self.assertFalse(report["export_eligibility"]["candidate_export_eligible"])

    def test_upstream_aggregate_fail_without_row_issues_still_blocks(self) -> None:
        report = self._run(issues={
            "transformation_report": {
                "quality_status": "FAIL",
                "conversion_error_count": 1,
                "blocking_issue_count": 1,
                "pending_decision_issue_count": 0,
            },
        })
        self.assertEqual(report["quality_gate"], "FAIL")
        self.assertFalse(report["export_eligibility"]["candidate_export_eligible"])

    def test_upstream_issue_without_supported_resolution_is_rejected(self) -> None:
        issues = [{
            "row_position": None,
            "column_name": "Tgl Diagnosa",
            "rule_identifier": "conversion",
            "issue_type": "conversion_error",
            "severity": "FAIL",
            "review_status": "resolved",
        }]
        report = self._run(issues=issues)
        self.assertEqual(report["quality_gate"], "FAIL")
        self.assertTrue(any(
            issue["issue_type"] == "upstream_report_invalid"
            for issue in report["blocking_issues"]
        ))

    def test_actual_outlier_report_supports_nullable_row_positions(self) -> None:
        upstream = _upstream_bundle(self.frame)
        outlier_rows = [
            {
                "row_position": 0,
                "column_name": "bb_kg",
                "rule_identifier": "synthetic.outlier",
                "issue_type": "statistical_outlier",
                "severity": "WARNING",
                "review_status": "pending_review",
            },
            {
                "row_position": None,
                "column_name": "RR",
                "rule_identifier": "synthetic.pending_rule",
                "issue_type": "clinical_rule_pending",
                "severity": "WARNING",
                "review_status": "pending_decision",
            },
        ]
        upstream["outlier_issues"] = pd.DataFrame(
            outlier_rows,
            columns=ISSUE_COLUMNS,
        )
        _sync_issue_report(upstream["outlier_report"], outlier_rows, "outlier")

        report = self._run(issues=upstream)

        self.assertEqual(report["quality_gate"], "WARNING")
        self.assertFalse(any(
            issue["issue_type"] == "upstream_report_invalid"
            for issue in report["blocking_issues"]
        ))

    def test_integrity_report_metrics_must_match_canonical_data(self) -> None:
        upstream = _upstream_bundle(self.frame)
        upstream["integrity_report"]["identifier_uniqueness"][
            "unique_non_missing_ids"
        ] = 0

        report = self._run(issues=upstream)

        self.assertEqual(report["quality_gate"], "FAIL")
        self.assertIn(
            "upstream_report_invalid",
            report["blocking_issue_summary"]["issue_types"],
        )

    def test_transformation_report_status_must_match_issue_severity(self) -> None:
        upstream = _upstream_bundle(self.frame)
        issue = {
            "row_position": 0,
            "column_name": "rr",
            "rule_identifier": "synthetic.rr.pending",
            "issue_type": "fractional_rr_dtype_decision_pending",
            "severity": "WARNING",
            "review_status": "pending_decision",
        }
        upstream["transformation_issues"].append(issue)
        _sync_issue_report(
            upstream["transformation_report"],
            upstream["transformation_issues"],
            "transformation",
        )
        upstream["transformation_report"]["quality_status"] = "PASS"

        report = self._run(issues=upstream)

        self.assertEqual(report["quality_gate"], "FAIL")
        self.assertIn(
            "upstream_report_invalid",
            report["blocking_issue_summary"]["issue_types"],
        )

    def test_missing_schema_attribute_is_rejected_as_configuration_error(self) -> None:
        self.schema["attributes"].pop()
        with self.assertRaises(InvalidValidationSchemaError):
            self._run()

    def test_duplicate_canonical_column_is_rejected(self) -> None:
        self.schema["attributes"][1]["canonical_name"] = "id_balita"
        with self.assertRaises(InvalidValidationSchemaError):
            self._run()

    def test_invalid_required_rules_is_rejected(self) -> None:
        rules = copy.deepcopy(self.rules)
        rules["positive"] = ["Suhu"]
        with self.assertRaises(InvalidRequiredRulesError):
            self._run(rules=rules)

    def test_missing_baseline_profile_is_rejected(self) -> None:
        with self.assertRaises(InvalidBaselineProfileError):
            self._run(baseline={})

    def test_profiling_overview_is_accepted_as_baseline(self) -> None:
        report = self._run(baseline={
            "dataset_overview": {
                "row_count": 1,
                "column_count": 21,
                "total_missing_cells": 10,
                "filled_cells": 11,
                "complete_row_count": 0,
            },
        })
        self.assertEqual(report["before_after_primary_metrics"]["before"]["primary_filled"], 11)

    def test_invalid_issue_input_is_rejected(self) -> None:
        with self.assertRaises(InvalidIssueInputError):
            self._run(issues="invalid")

    def test_missing_canonical_column_is_fail(self) -> None:
        frame = self.frame.drop(columns=["umur_bulan"])
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")

    def test_extra_canonical_column_is_fail(self) -> None:
        frame = self.frame.copy()
        frame["extra"] = 1
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")

    def test_wrong_column_order_is_fail(self) -> None:
        frame = self.frame[COLUMNS[::-1]]
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")

    def test_duplicate_column_names_are_fail(self) -> None:
        frame = pd.concat([self.frame, self.frame[["rr"]]], axis=1)
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")

    def test_wrong_primary_dtype_is_fail(self) -> None:
        frame = self.frame.copy()
        frame["umur_bulan"] = frame["umur_bulan"].astype("float64")
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")

    def test_missing_identifier_is_fail(self) -> None:
        frame = self.frame.copy()
        frame.loc[0, "id_balita"] = pd.NA
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")

    def test_blank_identifier_is_fail(self) -> None:
        frame = self.frame.copy()
        frame.loc[0, "id_balita"] = "   "
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")
        self.assertIn(
            "blank_identifier",
            [issue["issue_type"] for issue in report["blocking_issues"]],
        )

    def test_numeric_identifier_is_fail(self) -> None:
        frame = self.frame.copy()
        frame["id_balita"] = pd.array([7], dtype="Int64")
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")

    def test_duplicate_identifier_is_fail(self) -> None:
        frame = _frame(2)
        frame.loc[1, "id_balita"] = "0001"
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")

    def test_missing_required_attribute_is_fail(self) -> None:
        frame = self.frame.copy()
        frame.loc[0, "bb_kg"] = pd.NA
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")

    def test_allowed_clinical_missing_is_not_fail(self) -> None:
        frame = self.frame.copy()
        frame.loc[0, "td"] = pd.NA
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "PASS")

    def test_technical_domain_violation_is_fail(self) -> None:
        frame = self.frame.copy()
        frame.loc[0, "spo2"] = pd.array([101], dtype="Int64")[0]
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")

    def test_unknown_target_is_fail(self) -> None:
        frame = self.frame.copy()
        frame.loc[0, "status_diare_label"] = "Tidak diketahui"
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")

    def test_missing_target_is_fail(self) -> None:
        frame = self.frame.copy()
        frame.loc[0, "status_diare"] = pd.NA
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")
        self.assertIn(
            "missing_target",
            [issue["issue_type"] for issue in report["blocking_issues"]],
        )

    def test_invalid_binary_target_is_fail(self) -> None:
        frame = self.frame.copy()
        frame.loc[0, "status_diare"] = pd.array([2], dtype="Int64")[0]
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")

    def test_target_label_mapping_conflict_is_fail(self) -> None:
        frame = self.frame.copy()
        frame.loc[0, "status_diare"] = 0
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")

    def test_month_only_temporal_consistency_passes(self) -> None:
        frame = self.frame.copy()
        frame.loc[0, "tgl_diagnosa"] = "Juli"
        frame.loc[0, "tanggal_lengkap"] = pd.NaT
        frame.loc[0, "tahun"] = pd.NA
        frame.loc[0, "bulan"] = 7
        frame.loc[0, "presisi_waktu"] = "Bulan saja"
        report = self._run(frame=frame)
        self.assertNotIn(
            "temporal_consistency",
            [issue["issue_type"] for issue in report["blocking_issues"]],
        )

    def test_fabricated_date_is_fail(self) -> None:
        frame = self.frame.copy()
        frame.loc[0, "tahun"] = 2025
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")

    def test_invalid_source_date_issue_propagates(self) -> None:
        frame = self.frame.copy()
        frame.loc[0, "tgl_diagnosa"] = "31/02/2024"
        frame.loc[0, "tanggal_lengkap"] = pd.NaT
        frame.loc[0, "tahun"] = pd.NA
        frame.loc[0, "bulan"] = pd.NA
        frame.loc[0, "presisi_waktu"] = "Tidak diketahui"
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")

    def test_fractional_rr_pending_is_warning_only(self) -> None:
        frame = self.frame.copy()
        frame["rr"] = frame["rr"].astype("Float64")
        frame.loc[0, "rr"] = 24.5
        issues = _verified_issues() + [{
            "row_position": 0,
            "column_name": "rr",
            "rule_identifier": "rr.pending",
            "issue_type": "fractional_rr_dtype_decision_pending",
            "severity": "WARNING",
            "review_status": "pending_decision",
        }]
        report = self._run(frame=frame, issues=issues)
        self.assertEqual(report["quality_gate"], "WARNING")

    def test_unknown_category_is_warning(self) -> None:
        frame = self.frame.copy()
        frame.loc[0, "bentuk_feses"] = "Unknown"
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "WARNING")

    def test_unstandardized_water_alias_is_fail(self) -> None:
        frame = self.frame.copy()
        frame.loc[0, "sumber_air"] = "Sumur"
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "FAIL")

    def test_before_after_denominator_is_primary_21_columns(self) -> None:
        report = self._run()
        metrics = report["before_after_primary_metrics"]
        self.assertEqual(metrics["before"]["primary_column_count"], 21)
        self.assertEqual(metrics["after"]["primary_column_count"], 21)

    def test_retention_and_identifier_metrics_are_computable(self) -> None:
        report = self._run(frame=_frame(2))
        self.assertEqual(report["retention"]["numerator"], 2)
        self.assertEqual(report["identifier_uniqueness"]["denominator"], 2)

    def test_zero_denominator_is_not_computable(self) -> None:
        frame = self.frame.iloc[0:0].copy()
        frame = _frame(1).drop(index=0)
        with self.assertRaises(InvalidValidationSchemaError):
            self._run(frame=frame)

    def test_dataset_size_must_match_declared_baseline(self) -> None:
        report = self._run(frame=_frame(3), baseline=_baseline(rows=10))
        self.assertEqual(report["quality_gate"], "FAIL")
        self.assertEqual(report["retention"]["numerator"], 3)
        self.assertEqual(report["retention"]["denominator"], 10)

    def test_new_dataset_size_passes_with_matching_baseline(self) -> None:
        report = self._run(frame=_frame(3), baseline=_baseline(rows=3))
        self.assertEqual(report["quality_gate"], "PASS")
        self.assertEqual(report["retention"]["percentage"], 100.0)

    def test_public_report_is_strict_json(self) -> None:
        report = self._run()
        json.dumps(report, allow_nan=False)

    def test_input_dataframe_is_not_mutated(self) -> None:
        frame = self.frame.copy(deep=True)
        original = frame.copy(deep=True)
        self._run(frame=frame)
        pd.testing.assert_frame_equal(frame, original)

    def test_public_report_has_no_patient_value(self) -> None:
        report = self._run()
        rendered = json.dumps(report, ensure_ascii=False)
        self.assertNotIn("0001", rendered)
        self.assertNotIn("Synthetics", rendered)

    def test_temporal_rejects_missing_precision_and_disagreeing_source(self) -> None:
        for column, value in (
            ("presisi_waktu", pd.NA),
            ("tgl_diagnosa", "1/02/2024"),
            ("tgl_diagnosa", "02/02/2024"),
            ("tgl_diagnosa", pd.NA),
            ("tgl_diagnosa", "11/04/2262"),
            ("tahun", 2023),
            ("bulan", 3),
            ("tanggal_lengkap", pd.Timestamp("2024-02-01 00:00:00.000000001")),
        ):
            with self.subTest(column=column, value=value):
                frame = self.frame.copy()
                frame.loc[0, column] = value
                report = self._run(frame=frame)
                self.assertEqual(report["quality_gate"], "FAIL")
                self.assertIn("temporal_consistency", report["blocking_issue_summary"]["issue_types"])

    def test_duplicate_identifier_target_and_derived_columns_fail_cleanly(self) -> None:
        for name in ("id_balita", "status_diare_label", "status_diare", "tanggal_lengkap"):
            with self.subTest(name=name):
                frame = pd.concat([self.frame, self.frame[[name]]], axis=1)
                report = self._run(frame=frame)
                self.assertEqual(report["quality_gate"], "FAIL")
                self.assertFalse(report["export_eligibility"]["candidate_export_eligible"])
                self.assertEqual(report["completeness_26_columns"]["status"], "not computable")

    def test_baseline_rejects_nonintegral_and_impossible_counts(self) -> None:
        for change in (
            {"row_count": True}, {"row_count": 1.0}, {"row_count": "1"}, {"row_count": 0},
            {"primary_column_count": 20}, {"primary_missing": -1}, {"primary_filled": 12},
            {"primary_complete_rows": 1}, {"primary_complete_rows": 1.0},
        ):
            with self.subTest(change=change), self.assertRaises(InvalidBaselineProfileError):
                self._run(baseline={**_baseline(), **change})

    def test_identifier_group_metrics_and_trim_collision_preserve_values(self) -> None:
        frame = _frame(5)
        frame["id_balita"] = pd.array(["SYN-A", "SYN-A", " SYN-A", pd.NA, " "], dtype="string")
        original = frame.copy()
        report = self._run(frame=frame)
        stats = report["identifier_uniqueness"]
        self.assertEqual(report["quality_gate"], "FAIL")
        self.assertEqual(stats["unique_valid_ids"], 2)
        self.assertEqual(stats["valid_id_count"], 3)
        self.assertEqual(stats["percentage"], 2 / 3 * 100)
        self.assertEqual(stats["duplicate_occurrences_after_first"], 1)
        self.assertEqual(stats["rows_belonging_to_duplicate_groups"], 2)
        self.assertEqual(stats["potential_trim_collision_group_count"], 1)
        self.assertEqual(stats["missing_count"], 1)
        self.assertEqual(stats["blank_count"], 1)
        pd.testing.assert_frame_equal(frame, original)

    def test_invalid_nested_upstream_counts_and_metrics_block_cleanly(self) -> None:
        for stage, key, value in (
            ("integrity_report", "identifier_uniqueness", None),
            ("integrity_report", "aggregate_issue_summary", {"issues": None, "issue_count": 0}),
            ("cleaning_report", "rows_before", True),
            ("standardization_report", "pending_mapping_observation_count", False),
            ("outlier_report", "blocking_issue_count", False),
            ("transformation_report", "conversion_error_count", 0.0),
        ):
            with self.subTest(stage=stage, key=key):
                upstream = _upstream_bundle(self.frame)
                upstream[stage][key] = value
                report = self._run(issues=upstream)
                self.assertEqual(report["quality_gate"], "FAIL")
                self.assertIn("upstream_report_invalid", report["blocking_issue_summary"]["issue_types"])

    def test_missing_optional_locations_warn_when_no_complete_pairs_exist(self) -> None:
        frame = self.frame.copy()
        frame.loc[0, ["kabupaten", "kecamatan"]] = pd.NA
        report = self._run(frame=frame)
        self.assertEqual(report["quality_gate"], "WARNING")
        self.assertIn("geographic_reference_unavailable", report["warning_issue_summary"]["issue_types"])


if __name__ == "__main__":
    unittest.main()
