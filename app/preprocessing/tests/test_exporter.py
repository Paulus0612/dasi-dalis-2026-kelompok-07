"""Synthetic acceptance tests for versioned export."""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from threading import Event
from unittest.mock import patch

import pandas as pd
from openpyxl import load_workbook as read_xlsx

from app.preprocessing import (
    ExportCleanupError,
    ExportGateError,
    ExportPathError,
    ExportSerializationError,
    ExportWriteError,
    RoundTripValidationError,
    VersionConflictError,
    classify_columns,
    clean_representations,
    export_versioned_dataset,
    flag_outliers_and_invalid_values,
    load_workbook,
    profile_dataset,
    standardize_categories,
    transform_to_canonical_schema,
    validate_output,
    verify_integrity,
)
from app.preprocessing import exporter, outlier_handling
from app.preprocessing.outlier_handling import default_domain_rules
from app.preprocessing.tests.test_loader import _write_workbook
from app.preprocessing.tests.test_validation import (
    CATEGORY_DICTIONARY,
    PRIMARY_COLUMNS,
    SCHEMA,
    _frame,
)
from app.preprocessing.transformation import default_month_dictionary, default_target_mapping
from app.preprocessing.validation import dataframe_fingerprint, default_required_rules

NUMERIC = [
    attribute["original_name"] for attribute in SCHEMA["attributes"]
    if attribute["expected_destination_dtype"] in {"Int64", "Float64"}
]
HASH = hashlib.sha256(b"synthetic source metadata").hexdigest()
LOCATION = [("Toba", "Synthetics")]


def source_frame(ids: tuple[str, ...] = ("0001",)) -> pd.DataFrame:
    source = _frame(len(ids))[PRIMARY_COLUMNS].copy()
    source.columns = SCHEMA["required_original_columns"]
    source["ID BALITA"] = pd.array(ids, dtype="string")
    return source


def validated(
    source: pd.DataFrame,
    *,
    live_outlier: bool = False,
    location_reference: list[tuple[str, str]] | None = LOCATION,
):
    classify_columns(source, SCHEMA, CATEGORY_DICTIONARY)
    baseline = profile_dataset(source, SCHEMA, NUMERIC, category_dictionary=CATEGORY_DICTIONARY)
    integrity = verify_integrity(source, "ID BALITA", location_reference)
    cleaned, cleaning = clean_representations(source, True, True, {"TD": "."}, SCHEMA)
    standardized, standardization = standardize_categories(cleaned, CATEGORY_DICTIONARY)
    rules = default_domain_rules()
    if not live_outlier:
        # An isolated hypothetical rule fixture allows testing final publication.
        # Integration and official regression always use the approved rules.
        rules["numeric_columns"]["Suhu"]["clinical_limits_pending"] = False
        rules["composite_columns"]["TD"]["clinical_limits_pending"] = False
    with patch.object(outlier_handling, "_APPROVED_DOMAIN_RULES", rules):
        outlier_issues, outlier = flag_outliers_and_invalid_values(standardized, rules)
    conversion_issues = []
    canonical, transformation = transform_to_canonical_schema(
        standardized, SCHEMA, "%d/%m/%Y", default_month_dictionary(), default_target_mapping(),
        conversion_issues,
    )
    bundle = {
        "integrity_report": integrity, "cleaning_report": cleaning,
        "standardization_report": standardization, "outlier_report": outlier,
        "outlier_issues": outlier_issues, "transformation_report": transformation,
        "transformation_issues": conversion_issues,
    }
    return canonical, validate_output(canonical, SCHEMA, default_required_rules(), bundle, baseline), bundle


class ExportTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.paths = {key: self.root / value for key, value in exporter._OUTPUT_DIRECTORIES.items()}
        root_patch = patch.object(exporter, "_APPROVED_ROOT", self.root)
        root_patch.start()
        self.addCleanup(root_patch.stop)
        self.data, self.report, self.upstream = validated(source_frame())
        self.assertEqual(self.report["quality_gate"], "PASS")
        self.assertEqual(self.report["baseline_provenance"], "verified")

    def publish(self, data=None, report=None, version="1", paths=None, source_hash=HASH):
        return export_versioned_dataset(
            self.data if data is None else data,
            self.report if report is None else report,
            version, self.paths if paths is None else paths, source_hash, "synthetic-config", "test-suite",
        )

    def assert_clean(self, *, expect_artifacts=False) -> None:
        self.assertFalse(list(self.root.rglob(".preprocessing-*")))
        if not expect_artifacts:
            self.assertFalse([path for directory in self.paths.values()
                              if directory.exists() for path in directory.iterdir()])

    def test_pass_publishes_five_artifacts_and_completion_manifest(self) -> None:
        publication_order = []
        original_link = os.link

        def link(source, destination):
            publication_order.append(destination.name)
            original_link(source, destination)

        with patch.object(exporter.os, "link", side_effect=link):
            result = self.publish()
        self.assertEqual(result["execution_status"], "success")
        self.assertEqual(result["export_errors"], [])
        self.assertEqual(result["export_classification"], "final")
        self.assertEqual(result["round_trip_by_format"], {"csv": True, "xlsx": True})
        self.assertEqual(set(result["artifact_paths"]), {"csv", "xlsx", "audit", "quality_report", "manifest"})
        self.assertTrue(all("_candidate" not in path for path in result["artifact_paths"].values()))
        self.assertEqual(publication_order[-1], "preprocessing_manifest_v1.json")
        self.assertTrue(result["export_eligibility"]["final_export_eligible"])
        self.assert_clean(expect_artifacts=True)

    def test_warning_is_candidate_only_and_uses_live_upstream(self) -> None:
        data, report, _ = validated(source_frame(), live_outlier=True)
        self.assertEqual(report["quality_gate"], "WARNING")
        self.assertEqual(report["upstream_issue_summary"]["issue_counts_by_type"], {"clinical_rule_pending": 2})
        result = self.publish(data, report)
        self.assertTrue(result["candidate_only"])
        self.assertTrue(result["candidate_export_eligible"])
        self.assertFalse(result["final_export_eligible"])
        self.assertTrue(all("_candidate_v1." in path for path in result["artifact_paths"].values()))
        self.assertEqual(result["manifest"]["export_classification"], "candidate")
        with self.assertRaises(VersionConflictError):
            self.publish()
        self.assert_clean(expect_artifacts=True)

    def test_fail_target_blocks_export(self) -> None:
        source = source_frame()
        source["Status Diare"] = "SYNTHETIC-UNKNOWN"
        data, report, _ = validated(source)
        self.assertEqual(report["quality_gate"], "FAIL")
        with self.assertRaises(ExportGateError):
            self.publish(data, report)
        self.assert_clean()

    def test_malformed_gate_and_contradictory_eligibility_are_rejected(self) -> None:
        for value in (None, "UNKNOWN", []):
            with self.subTest(value=value), self.assertRaises(ExportGateError):
                report = dict(self.report, quality_gate=value)
                if value is None:
                    del report["quality_gate"]
                self.publish(report=report)
        for key in ("export_eligible", "candidate_export_eligible", "final_export_eligible"):
            with self.subTest(key=key), self.assertRaises(ExportGateError):
                report = copy.deepcopy(self.report)
                report["export_eligibility"][key] = False
                self.publish(report=report)
        self.assert_clean()

    def test_changed_frame_row_order_report_or_signature_is_rejected(self) -> None:
        data, report, _ = validated(source_frame(("0001", "000007")))
        with self.assertRaises(ExportGateError):
            self.publish(data.iloc[::-1], report)
        changed = data.copy()
        changed.loc[0, "bb_kg"] = 9.75
        forged = dict(report, dataframe_fingerprint=dataframe_fingerprint(changed))
        for candidate, signed in ((changed, report), (changed, forged), (data, dict(report, validation_binding_signature="0"*64))):
            with self.assertRaises(ExportGateError):
                self.publish(candidate, signed)
        self.assert_clean()

    def test_binding_covers_gate_and_nested_aggregate_metadata(self) -> None:
        data, report, _ = validated(source_frame(), live_outlier=True)
        promoted = dict(report, quality_gate="PASS", export_eligibility=self.report["export_eligibility"])
        with self.assertRaises(ExportGateError):
            self.publish(data, promoted)
        for parent, field in (
            ("retention", "percentage"), ("completeness_26_columns", "overall_missing"),
            ("warning_issue_summary", "count"), ("blocking_issue_summary", "count"),
            ("before_after_primary_metrics", "after"), ("upstream_issue_summary", "warning_count"),
        ):
            with self.subTest(parent=parent):
                modified = copy.deepcopy(report)
                modified[parent][field] = 12345
                with self.assertRaises(ExportGateError):
                    self.publish(data, modified)
        self.assert_clean()

    def test_legacy_aggregate_without_linked_source_cannot_export(self) -> None:
        report = validate_output(self.data, SCHEMA, default_required_rules(), self.upstream, {
            "row_count": 1, "primary_column_count": 21, "primary_missing": 0,
            "primary_filled": 21, "primary_complete_rows": 1,
        })
        self.assertEqual(report["baseline_provenance"], "not verified")
        self.assertFalse(any(report["export_eligibility"].values()))
        with self.assertRaisesRegex(ExportGateError, "linked source"):
            self.publish(report=report)
        self.assert_clean()

    def test_baseline_and_canonical_must_share_provenance(self) -> None:
        wrong_source = source_frame(("0002",))
        other_profile = profile_dataset(wrong_source, SCHEMA, NUMERIC, category_dictionary=CATEGORY_DICTIONARY)
        mismatched = validate_output(
            self.data, SCHEMA, default_required_rules(), self.upstream, other_profile,
        )
        self.assertEqual(mismatched["quality_gate"], "FAIL")
        self.assertIn("baseline_provenance_mismatch", mismatched["blocking_issue_summary"]["issue_types"])
        actual_profile = profile_dataset(source_frame(), SCHEMA, NUMERIC, category_dictionary=CATEGORY_DICTIONARY)
        modified = self.data.copy()
        modified.loc[0, "bb_kg"] = 10.0
        mismatched = validate_output(modified, SCHEMA, default_required_rules(), self.upstream, actual_profile)
        self.assertEqual(mismatched["quality_gate"], "FAIL")
        fake_counts = copy.deepcopy(actual_profile)
        fake_counts["dataset_overview"].update(total_missing_cells=1, filled_cells=20,
                                               complete_row_count=0, row_count_with_missing_values=1)
        mismatched = validate_output(self.data, SCHEMA, default_required_rules(), self.upstream, fake_counts)
        self.assertIn("baseline_missing_mismatch", mismatched["blocking_issue_summary"]["issue_types"])

    def test_removing_clinical_warnings_from_upstream_blocks_export(self) -> None:
        source = source_frame()
        data, original, bundle = validated(source, live_outlier=True)
        self.assertEqual(original["quality_gate"], "WARNING")
        bundle["outlier_issues"] = bundle["outlier_issues"].iloc[:0]
        bundle["outlier_report"].update(
            total_issue_events=0, issue_counts_by_type={}, warning_issue_count=0, quality_status="PASS",
        )
        profile = profile_dataset(source, SCHEMA, NUMERIC, category_dictionary=CATEGORY_DICTIONARY)
        report = validate_output(data, SCHEMA, default_required_rules(), bundle, profile)
        self.assertEqual(report["quality_gate"], "FAIL")
        self.assertIn("baseline_provenance_mismatch", report["blocking_issue_summary"]["issue_types"])
        with self.assertRaises(ExportGateError):
            self.publish(data, report)
        self.assert_clean()

    def test_stale_after_restart_and_fresh_validation(self) -> None:
        # Communicate only a synthetic aggregate report to a fresh local process.
        child = """
import json, sys
from app.preprocessing.tests.test_exporter import source_frame, validated
from app.preprocessing.validation import verify_validation_binding
old = json.load(sys.stdin)
frame, fresh, _ = validated(source_frame())
assert old['dataframe_fingerprint'] == fresh['dataframe_fingerprint']
assert not verify_validation_binding(frame, old)
assert verify_validation_binding(frame, fresh)
"""
        result = subprocess.run(
            [sys.executable, "-B", "-c", child], input=json.dumps(self.report),
            capture_output=True, text=True, check=False, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_round_trip_leading_zero_literal_na_dates_dtypes_and_index(self) -> None:
        ids = ("0001", "000007", "000000123", "SYN-007", "1e3", "nan", "None", "#N/A", r"\N", r"\\N")
        source = source_frame(ids)
        source.index = [9, 4, 2, 5, 6, 7, 8, 1, 3, 3]
        source.iat[1, source.columns.get_loc("Tgl Diagnosa")] = "Februari"
        source.iat[2, source.columns.get_loc("Tgl Diagnosa")] = pd.NA
        source.iat[1, source.columns.get_loc("TD")] = "."
        source.iat[2, source.columns.get_loc("RR")] = pd.NA
        source.iat[2, source.columns.get_loc("Suhu")] = pd.NA
        data, report, _ = validated(source)
        original_data = data.copy(deep=True)
        original_report = copy.deepcopy(report)
        result = self.publish(data, report)
        dtypes = data.dtypes.astype(str).to_dict()
        for label, read in (("csv", exporter._read_csv), ("xlsx", exporter._read_excel)):
            restored = read(Path(result["artifact_paths"][label]), dtypes)
            self.assertEqual(restored["id_balita"].tolist(), list(ids))
            self.assertEqual(str(restored["id_balita"].dtype), "string")
            self.assertTrue(restored.isna().equals(data.reset_index(drop=True).isna()))
            pd.testing.assert_frame_equal(restored, data.reset_index(drop=True), check_exact=True)
        with Path(result["artifact_paths"]["csv"]).open(encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            first, second, third = (next(reader) for _ in range(3))
        self.assertEqual(first["tanggal_lengkap"], "2024-02-01")
        self.assertEqual(second["tgl_diagnosa"], "Februari")
        self.assertEqual(third["tanggal_lengkap"], r"\N")
        pd.testing.assert_frame_equal(data, original_data)
        self.assertEqual(report, original_report)
        self.assert_clean(expect_artifacts=True)

    def test_excel_literal_cells_and_csv_formula_policy(self) -> None:
        text_values = ("=1+1", "+1+1", "-1+1", "@SUM(1)", "#N/A", "nan", "None", " \t=2", "\uff1d2")
        direct = _frame(len(text_values))
        direct["id_balita"] = pd.array(text_values, dtype="string")
        path = self.root / "text.xlsx"
        exporter._write_excel(direct, path)
        workbook = read_xlsx(path, data_only=False)
        try:
            self.assertEqual([cell.value for cell in workbook.active["A"][1:]], list(text_values))
            self.assertTrue(all(cell.data_type == "s" for cell in workbook.active["A"][1:]))
        finally:
            workbook.close()
        for value in (*text_values[:4], *text_values[-2:]):
            with self.subTest(value=value):
                data, report, _ = validated(source_frame((value,)))
                with self.assertRaises(ExportSerializationError):
                    self.publish(data, report)
        self.assert_clean()

    def test_precision_loss_in_xlsx_is_controlled(self) -> None:
        for column, value in (("Umur (bulan)", 9007199254740993), ("BB (kg)", 0.1 + 0.2)):
            with self.subTest(column=column):
                source = source_frame()
                source[column] = value
                data, report, _ = validated(source)
                with self.assertRaisesRegex(RoundTripValidationError, "XLSX"):
                    self.publish(data, report)
                self.assert_clean()

    def test_fractional_rr_and_historical_calendar_dates(self) -> None:
        source = source_frame(("0001", "000007", "0E3"))
        source["RR"] = pd.array([23.5, pd.NA, 24], dtype="Float64")
        source["Tgl Diagnosa"] = pd.array(["28/02/1900", "01/01/1800", "22/09/1677"], dtype="string")
        data, report, _ = validated(source)
        self.assertEqual(report["quality_gate"], "WARNING")
        self.assertEqual(str(data["rr"].dtype), "Float64")
        self.assertEqual(self.publish(data, report)["round_trip_by_format"], {"csv": True, "xlsx": True})

    def test_injected_round_trip_mismatches_roll_back(self) -> None:
        source = source_frame(("0001", "000007"))
        data, report, _ = validated(source)
        original = exporter._read_csv
        for name, alter in (
            ("header", lambda frame: frame.rename(columns={"id_balita": "renamed"})),
            ("column_order", lambda frame: frame.iloc[:, ::-1]),
            ("row_count", lambda frame: frame.iloc[:1]),
            ("row_order", lambda frame: frame.iloc[::-1].reset_index(drop=True)),
            ("dtype", lambda frame: frame.assign(rr=frame["rr"].astype("Float64"))),
            ("identifier", lambda frame: frame.assign(id_balita=frame["id_balita"].str.replace("0", "1"))),
            ("value", lambda frame: frame.assign(bb_kg=frame["bb_kg"]+1)),
            ("missing_mask", lambda frame: frame.assign(td=frame["td"].mask([True, False]))),
            ("target", lambda frame: frame.assign(status_diare=1-frame["status_diare"])),
            ("temporal", lambda frame: frame.assign(
                tanggal_lengkap=frame["tanggal_lengkap"].map(lambda value: value.replace(day=3)),
            )),
        ):
            with self.subTest(name=name), patch.object(exporter, "_read_csv", side_effect=lambda p, d: alter(original(p, d))):
                with self.assertRaises(RoundTripValidationError):
                    self.publish(data, report)
                self.assert_clean()

    def test_version_destination_and_traversal_rejected(self) -> None:
        for version in ("", "../1", "1/2", "1\\2", ".hidden", "1:2"):
            with self.subTest(version=version), self.assertRaises(ExportPathError):
                self.publish(version=version)
        for relative in ("data/raw", "frontend/public", "data/raw/../processed", "../../outside"):
            with self.subTest(relative=relative), self.assertRaises(ExportPathError):
                self.publish(paths=dict(self.paths, processed_directory=self.root / relative))
        self.assert_clean()

    def test_symlink_or_junction_escape_rejected(self) -> None:
        planned = self.paths["processed_directory"]
        planned.parent.mkdir()
        outside = self.root / "different"
        outside.mkdir()
        if os.name == "nt":
            try:
                planned.symlink_to(outside, target_is_directory=True)
            except OSError:
                junction = subprocess.run(
                    ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                     "New-Item -ItemType Junction -Path $env:PREPROCESSING_TEST_LINK -Target $env:PREPROCESSING_TEST_TARGET -ErrorAction Stop | Out-Null"],
                    env=dict(os.environ, PREPROCESSING_TEST_LINK=str(planned),
                             PREPROCESSING_TEST_TARGET=str(outside)),
                    capture_output=True, timeout=15, check=False,
                )
                if junction.returncode:
                    self.skipTest("Neither a symlink nor a junction can be created in this Windows session.")
                self.assertTrue(planned.is_junction())
        else:
            planned.symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ExportPathError):
            self.publish()
        self.assertFalse(list(outside.iterdir()))

    def test_existing_artifact_not_overwritten(self) -> None:
        directory = self.paths["processed_directory"]
        directory.mkdir(parents=True)
        existing = directory / "dataset_diare_balita_clean_v1.csv"
        existing.write_bytes(b"preexisting fixture")
        with self.assertRaises(VersionConflictError):
            self.publish()
        self.assertEqual(existing.read_bytes(), b"preexisting fixture")
        self.assert_clean(expect_artifacts=True)

    def test_write_failures_and_audit_manifest_failures_clean_staging(self) -> None:
        for method in ("_write_csv", "_write_excel", "_write_audit"):
            with self.subTest(method=method), patch.object(exporter, method, side_effect=OSError("fixture failure")):
                with self.assertRaises(ExportWriteError):
                    self.publish()
                self.assert_clean()
        write_json = exporter._write_json
        for prefix in ("data_quality_report", "preprocessing_manifest"):
            def fail_selected(document, path):
                if path.name.startswith(prefix):
                    raise ValueError("fixture serialization failure")
                return write_json(document, path)

            with self.subTest(prefix=prefix), patch.object(exporter, "_write_json", side_effect=fail_selected):
                with self.assertRaises(ExportWriteError):
                    self.publish()
                self.assert_clean()

    def test_publication_failure_rolls_back_own_artifacts(self) -> None:
        link = os.link

        def denied(source, destination):
            if destination.name.startswith("preprocessing_manifest"):
                raise PermissionError("fixture failure after all non-manifest links")
            link(source, destination)

        with patch.object(exporter.os, "link", side_effect=denied):
            with self.assertRaises(ExportWriteError):
                self.publish()
        self.assert_clean()

    def test_late_conflict_keeps_other_runs_file(self) -> None:
        link = os.link
        paths = []

        def collide(source, destination):
            if destination.name.startswith("preprocessing_audit"):
                destination.write_bytes(b"fixture owned by another run")
                paths.append(destination)
            link(source, destination)

        with patch.object(exporter.os, "link", side_effect=collide):
            with self.assertRaises(VersionConflictError):
                self.publish()
        self.assertEqual(paths[0].read_bytes(), b"fixture owned by another run")
        self.assertEqual(list(self.paths["processed_directory"].iterdir()), [])
        self.assertFalse(list(self.root.rglob("*manifest*")))
        self.assert_clean(expect_artifacts=True)

    def test_two_runs_one_version(self) -> None:
        ready = Event()
        release = Event()
        write = exporter._write_csv

        def wait_for_competitor(frame, path):
            ready.set()
            if not release.wait(10):
                raise TimeoutError("concurrency fixture timed out")
            write(frame, path)

        with patch.object(exporter, "_write_csv", side_effect=wait_for_competitor):
            with ThreadPoolExecutor(max_workers=2) as pool:
                winner = pool.submit(self.publish)
                try:
                    self.assertTrue(ready.wait(10))
                    loser = pool.submit(self.publish)
                    with self.assertRaises(VersionConflictError):
                        loser.result(timeout=10)
                finally:
                    release.set()
                result = winner.result(timeout=10)
        self.assertEqual(len(result["artifact_paths"]), 5)
        self.assertEqual(result["manifest"]["publication_status"], "complete")
        self.assert_clean(expect_artifacts=True)

    def test_cleanup_error_is_explicit_and_publication_is_rolled_back(self) -> None:
        cleanup = tempfile.TemporaryDirectory.cleanup

        def fail_after_removal(temporary):
            cleanup(temporary)
            raise PermissionError("fixture cleanup failure")

        with patch.object(exporter.tempfile.TemporaryDirectory, "cleanup", fail_after_removal):
            with self.assertRaises(ExportCleanupError):
                self.publish()
        self.assert_clean()

    def test_manifest_hashes_fields_and_aggregate_artifact_privacy(self) -> None:
        source = source_frame(("SYNTHETIC-PRIVATE-ID",))
        source["Kecamatan"] = "SYNTHETIC-PRIVATE-LOCATION"
        source["Jenis makanan dalam 24 jam terakhir"] = "SYNTHETIC-UNKNOWN-CATEGORY"
        data, report, _ = validated(source, live_outlier=True)
        result = self.publish(data, report)
        paths = {name: Path(path) for name, path in result["artifact_paths"].items()}
        manifest = json.loads(paths["manifest"].read_text(encoding="utf-8"))
        self.assertEqual(manifest, result["manifest"])
        self.assertEqual(manifest["source_sha256"], HASH)
        self.assertEqual(manifest["category_dictionary_version"], CATEGORY_DICTIONARY["dictionary_version"])
        self.assertEqual(manifest["validation_rule_version"], report["rule_version"])
        self.assertEqual(manifest["code_version"], "test-suite")
        self.assertEqual(manifest["canonical_columns"], list(data.columns))
        self.assertEqual(manifest["destination_dtypes"], data.dtypes.astype(str).to_dict())
        self.assertEqual(manifest["overall_missing"], manifest["primary_missing"]+sum(manifest["derived_missing"].values()))
        self.assertEqual(datetime.fromisoformat(manifest["generated_at_utc"]).utcoffset().total_seconds(), 0)
        self.assertEqual(manifest["artifact_filenames"], {name: path.name for name, path in paths.items()})
        self.assertEqual(set(manifest["artifact_sha256"]), {"csv", "xlsx", "audit", "quality_report"})
        for name, digest in manifest["artifact_sha256"].items():
            self.assertEqual(hashlib.sha256(paths[name].read_bytes()).hexdigest(), digest)
        quality = json.loads(paths["quality_report"].read_text(encoding="utf-8"))
        json.dumps(quality, allow_nan=False)
        with paths["audit"].open(encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
        self.assertTrue(any(row["check_name"] == "temporal_consistency" for row in rows))
        clinical = [row for row in rows if row["check_name"] == "clinical_rule_pending"]
        self.assertEqual(sum(int(row["aggregate_count"]) for row in clinical), 2)
        for name in ("manifest", "quality_report", "audit"):
            aggregate = paths[name].read_text(encoding="utf-8")
            for marker in ("SYNTHETIC-PRIVATE", "SYNTHETIC-UNKNOWN", "row_position", "validation_binding_signature"):
                self.assertNotIn(marker, aggregate)

    def test_synthetic_workbook_integration_and_input_immutability(self) -> None:
        source = source_frame(("0001", "000007", "000000123"))
        source["Tgl Diagnosa"] = ["01/02/2024", "Februari", None]
        workbook = self.root / "synthetic_input.xlsx"
        rows = [tuple(None if pd.isna(value) else value for value in row)
                for row in source.itertuples(index=False, name=None)]
        _write_workbook(workbook, rows=rows)
        original = hashlib.sha256(workbook.read_bytes()).hexdigest()
        loaded, _, digest = load_workbook(
            workbook, SCHEMA["required_sheet"], SCHEMA["required_original_columns"],
            SCHEMA["missing_value_policy"], SCHEMA["dtype_overrides"],
        )
        data, report, _ = validated(loaded, live_outlier=True, location_reference=None)
        result = self.publish(data, report, source_hash=digest)
        self.assertEqual(result["round_trip_by_format"], {"csv": True, "xlsx": True})
        self.assertEqual(result["quality_gate"], "WARNING")
        self.assertEqual(data.shape, (3, 26))
        self.assertEqual(data["presisi_waktu"].tolist(), ["Tanggal lengkap", "Bulan saja", "Tidak diketahui"])
        self.assertEqual(original, digest)
        self.assertEqual(original, hashlib.sha256(workbook.read_bytes()).hexdigest())
        self.assert_clean(expect_artifacts=True)


if __name__ == "__main__":
    unittest.main()
