"""Synthetic unit tests for Phase 3.8 Data Transformation."""

from __future__ import annotations

import copy
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from app.preprocessing.transformation import (
    DERIVED_COLUMNS,
    EmptyDataFrameError,
    InvalidTransformationConfigurationError,
    InvalidTransformationSchemaError,
    TransformationStructureError,
    default_month_dictionary,
    default_target_mapping,
    transform_to_canonical_schema,
)


PACKAGE_PATH = Path(__file__).resolve().parents[1]
with (PACKAGE_PATH / "schema.yaml").open("r", encoding="utf-8") as file:
    SCHEMA = yaml.safe_load(file)

SOURCE_COLUMNS = list(SCHEMA["required_original_columns"])
CANONICAL_COLUMNS = [item["canonical_name"] for item in SCHEMA["attributes"]]
EXPECTED_OUTPUT_COLUMNS = CANONICAL_COLUMNS + DERIVED_COLUMNS
DATE_FORMAT = "%d/%m/%Y"


def _frame(**overrides: Any) -> pd.DataFrame:
    row: dict[str, Any] = {
        "ID BALITA": "000007",
        "Umur (bulan)": 12,
        "Jenis Kelamin": "Laki-laki",
        "Kabupaten": "Toba",
        "Kecamatan": "Kecamatan Sintetis",
        "BB (kg)": 9.5,
        "TB (cm)": 76,
        "Jenis makanan dalam 24 jam terakhir": "ASI",
        "Frekuensi makan dalam 24 jam terakhir": 4,
        "Sumber Air": "Air PDAM",
        "Pengelolaan Air (Dimasak)": "Ya",
        "Cuci tangan": "Ya",
        "Imunisasi Rotavirus": "Sudah",
        "Frekuensi BAB 24 jam": 3,
        "Bentuk feses": "Cair",
        "Tgl Diagnosa": "01/02/2024",
        "TD": "90/60",
        "RR": 24,
        "Suhu": 37.0,
        "SpO2": 98,
        "Status Diare": "Diare",
    }
    row.update(overrides)
    return pd.DataFrame([[row[column] for column in SOURCE_COLUMNS]], columns=SOURCE_COLUMNS)


class TransformToCanonicalSchemaTests(unittest.TestCase):
    def setUp(self) -> None:
        self.schema = copy.deepcopy(SCHEMA)
        self.month_dictionary = default_month_dictionary()
        self.target_mapping = default_target_mapping()

    def _run(self, dataframe: pd.DataFrame | None = None):
        self.internal_issues: list[dict[str, Any]] = []
        return transform_to_canonical_schema(
            dataframe if dataframe is not None else _frame(),
            self.schema,
            DATE_FORMAT,
            self.month_dictionary,
            self.target_mapping,
            self.internal_issues,
        )

    def test_valid_input_returns_exact_26_column_schema(self) -> None:
        transformed, report = self._run()
        self.assertEqual(list(transformed.columns), EXPECTED_OUTPUT_COLUMNS)
        self.assertEqual(transformed.shape, (1, 26))
        self.assertEqual(report["input_column_count"], 21)
        self.assertEqual(report["output_column_count"], 26)
        self.assertEqual(report["execution_status"], "success")

    def test_transform_normalizes_approved_food_and_water_categories(self) -> None:
        food = "Jenis makanan dalam 24 jam terakhir"
        water = "Sumber Air"
        food_groups = {
            "ASI + MPASI": ("ASI + MPASI", "ASI + pisang"),
            "Nasi/bubur + lauk": (
                "Nasi lembek + ikan", "Nasi + sayur bayam", "Nasi tim + sayur",
                "Bubur ayam", "Nasi + tempe", "Nasi/bubur + lauk",
            ),
            "Susu formula + MPASI": (
                "Roti + susu formula", "Bubur susu", "Susu formula + MPASI",
            ),
            "ASI": ("ASI", "ASI eksklusif"),
        }
        for expected, sources in food_groups.items():
            for source in sources:
                with self.subTest(food=source):
                    dataframe = _frame(**{food: source})
                    transformed, _ = self._run(dataframe)
                    self.assertEqual(transformed.loc[0, "jenis_makanan_24_jam_terakhir"], expected)
                    self.assertEqual(dataframe.loc[0, food], source)

        for source in ("Air Sumur", "Sumur", "Air sumur", "Air sumur terlindungi"):
            with self.subTest(water=source):
                transformed, _ = self._run(_frame(**{water: source}))
                self.assertEqual(transformed.loc[0, "sumber_air"], "Air Sumur")

        transformed, _ = self._run(_frame(**{food: pd.NA, water: "Air kemasan"}))
        self.assertTrue(pd.isna(transformed.loc[0, "jenis_makanan_24_jam_terakhir"]))
        self.assertEqual(transformed.loc[0, "sumber_air"], "Air kemasan")

    def test_nullable_destination_dtypes_and_identifier_are_preserved(self) -> None:
        transformed, _ = self._run()
        self.assertEqual(str(transformed["id_balita"].dtype), "string")
        self.assertEqual(transformed.loc[0, "id_balita"], "000007")
        self.assertEqual(str(transformed["umur_bulan"].dtype), "Int64")
        self.assertEqual(str(transformed["bb_kg"].dtype), "Float64")
        self.assertEqual(str(transformed["rr"].dtype), "Int64")
        self.assertEqual(str(transformed["tahun"].dtype), "Int64")
        self.assertEqual(str(transformed["tanggal_lengkap"].dtype), "datetime64[ns]")
        self.assertEqual(transformed.loc[0, "status_diare"], 1)

    def test_full_date_uses_exact_day_month_year_format(self) -> None:
        transformed, report = self._run(_frame(**{"Tgl Diagnosa": "29/02/2024"}))
        self.assertEqual(transformed.loc[0, "tanggal_lengkap"], pd.Timestamp("2024-02-29"))
        self.assertEqual(transformed.loc[0, "tahun"], 2024)
        self.assertEqual(transformed.loc[0, "bulan"], 2)
        self.assertEqual(transformed.loc[0, "presisi_waktu"], "Tanggal lengkap")
        self.assertEqual(report["conversion_error_count"], 0)

    def test_native_date_cell_is_supported_without_inventing_precision(self) -> None:
        transformed, report = self._run(
            _frame(**{"Tgl Diagnosa": date(2024, 2, 29)})
        )
        self.assertEqual(transformed.loc[0, "tgl_diagnosa"], "29/02/2024")
        self.assertEqual(transformed.loc[0, "tanggal_lengkap"], pd.Timestamp("2024-02-29"))
        self.assertEqual(report["conversion_error_count"], 0)

    def test_indonesian_month_name_produces_month_only_precision(self) -> None:
        transformed, _ = self._run(_frame(**{"Tgl Diagnosa": "Juli"}))
        self.assertTrue(pd.isna(transformed.loc[0, "tanggal_lengkap"]))
        self.assertTrue(pd.isna(transformed.loc[0, "tahun"]))
        self.assertEqual(transformed.loc[0, "bulan"], 7)
        self.assertEqual(transformed.loc[0, "presisi_waktu"], "Bulan saja")

    def test_missing_date_does_not_invent_day_or_year(self) -> None:
        transformed, _ = self._run(_frame(**{"Tgl Diagnosa": pd.NA}))
        self.assertTrue(pd.isna(transformed.loc[0, "tgl_diagnosa"]))
        self.assertTrue(pd.isna(transformed.loc[0, "tanggal_lengkap"]))
        self.assertTrue(pd.isna(transformed.loc[0, "tahun"]))
        self.assertTrue(pd.isna(transformed.loc[0, "bulan"]))
        self.assertEqual(transformed.loc[0, "presisi_waktu"], "Tidak diketahui")

    def test_pd_nat_is_missing_before_datetime_check(self) -> None:
        transformed, report = self._run(_frame(**{"Tgl Diagnosa": pd.NaT}))
        self.assertTrue(pd.isna(transformed.loc[0, "tgl_diagnosa"]))
        self.assertTrue(pd.isna(transformed.loc[0, "tanggal_lengkap"]))
        self.assertEqual(report["conversion_error_count"], 0)

    def test_non_midnight_datetime_is_reported_without_invented_date(self) -> None:
        transformed, report = self._run(
            _frame(**{"Tgl Diagnosa": datetime(2024, 2, 29, 13, 30)})
        )
        self.assertTrue(pd.isna(transformed.loc[0, "tanggal_lengkap"]))
        self.assertEqual(
            report["issue_counts_by_type"]["unsupported_datetime_precision"],
            1,
        )

    def test_timezone_datetime_is_reported_without_losing_timezone(self) -> None:
        transformed, report = self._run(
            _frame(**{
                "Tgl Diagnosa": datetime(
                    2024,
                    2,
                    29,
                    tzinfo=timezone.utc,
                )
            })
        )
        self.assertIn("+00:00", transformed.loc[0, "tgl_diagnosa"])
        self.assertTrue(pd.isna(transformed.loc[0, "tanggal_lengkap"]))
        self.assertEqual(
            report["issue_counts_by_type"]["unsupported_datetime_precision"],
            1,
        )

    def test_datetime_out_of_bounds_is_reported(self) -> None:
        transformed, report = self._run(
            _frame(**{"Tgl Diagnosa": "01/02/2500"})
        )
        self.assertTrue(pd.isna(transformed.loc[0, "tanggal_lengkap"]))
        self.assertEqual(
            report["issue_counts_by_type"]["datetime_out_of_bounds"],
            1,
        )

    def test_datetime64_bounds_use_actual_dates(self) -> None:
        lower_valid, lower_report = self._run(
            _frame(**{"Tgl Diagnosa": "22/09/1677"})
        )
        upper_valid, upper_report = self._run(
            _frame(**{"Tgl Diagnosa": "11/04/2262"})
        )
        lower_invalid, lower_invalid_report = self._run(
            _frame(**{"Tgl Diagnosa": "21/09/1677"})
        )
        upper_invalid, upper_invalid_report = self._run(
            _frame(**{"Tgl Diagnosa": "12/04/2262"})
        )
        self.assertEqual(lower_valid.loc[0, "tanggal_lengkap"], pd.Timestamp("1677-09-22"))
        self.assertEqual(upper_valid.loc[0, "tanggal_lengkap"], pd.Timestamp("2262-04-11"))
        self.assertEqual(lower_report["conversion_error_count"], 0)
        self.assertEqual(upper_report["conversion_error_count"], 0)
        self.assertTrue(pd.isna(lower_invalid.loc[0, "tanggal_lengkap"]))
        self.assertTrue(pd.isna(upper_invalid.loc[0, "tanggal_lengkap"]))
        self.assertEqual(
            lower_invalid_report["issue_counts_by_type"]["datetime_out_of_bounds"],
            1,
        )
        self.assertEqual(
            upper_invalid_report["issue_counts_by_type"]["datetime_out_of_bounds"],
            1,
        )

    def test_leap_year_is_valid_and_non_leap_is_invalid(self) -> None:
        valid, valid_report = self._run(
            _frame(**{"Tgl Diagnosa": "29/02/2024"})
        )
        invalid, invalid_report = self._run(
            _frame(**{"Tgl Diagnosa": "29/02/2023"})
        )
        self.assertEqual(valid.loc[0, "bulan"], 2)
        self.assertEqual(valid_report["conversion_error_count"], 0)
        self.assertTrue(pd.isna(invalid.loc[0, "tanggal_lengkap"]))
        self.assertGreater(invalid_report["conversion_error_count"], 0)

    def test_all_twelve_month_names_are_exact(self) -> None:
        month_dictionary = default_month_dictionary()
        for month_name, expected_number in month_dictionary.items():
            transformed, _ = self._run(
                _frame(**{"Tgl Diagnosa": month_name})
            )
            self.assertEqual(transformed.loc[0, "bulan"], expected_number)

    def test_swapped_month_mapping_is_rejected(self) -> None:
        self.month_dictionary["Januari"] = 12
        self.month_dictionary["Desember"] = 1
        with self.assertRaises(InvalidTransformationConfigurationError):
            self._run()

    def test_arbitrary_month_name_is_rejected(self) -> None:
        self.month_dictionary["Januari Special"] = 1
        with self.assertRaises(InvalidTransformationConfigurationError):
            self._run()

    def test_float_month_number_is_rejected(self) -> None:
        self.month_dictionary["Januari"] = 1.0
        with self.assertRaises(InvalidTransformationConfigurationError):
            self._run()

    def test_invalid_date_is_retained_and_reported(self) -> None:
        transformed, report = self._run(_frame(**{"Tgl Diagnosa": "31/02/2024"}))
        self.assertEqual(transformed.loc[0, "tgl_diagnosa"], "31/02/2024")
        self.assertTrue(pd.isna(transformed.loc[0, "tanggal_lengkap"]))
        self.assertEqual(report["issue_counts_by_type"]["date_conversion_error"], 1)

    def test_non_padded_date_does_not_parse_by_inference(self) -> None:
        transformed, report = self._run(_frame(**{"Tgl Diagnosa": "1/2/2024"}))
        self.assertTrue(pd.isna(transformed.loc[0, "tanggal_lengkap"]))
        self.assertEqual(report["issue_counts_by_type"]["date_conversion_error"], 1)

    def test_unknown_target_is_not_mapped_to_zero(self) -> None:
        transformed, report = self._run(_frame(**{"Status Diare": "Tidak diketahui"}))
        self.assertEqual(transformed.loc[0, "status_diare_label"], "Tidak diketahui")
        self.assertTrue(pd.isna(transformed.loc[0, "status_diare"]))
        self.assertEqual(report["issue_counts_by_type"]["unknown_target_label"], 1)
        self.assertEqual(report["conversion_error_count"], 1)
        self.assertEqual(report["target_label_counts"]["unknown"], 1)
        self.assertNotIn("Tidak diketahui", repr(report))
        self.assertNotIn("issues", report)
        self.assertEqual(self.internal_issues[0]["issue_type"], "unknown_target_label")

    def test_target_label_is_preserved_when_numeric_target_is_added(self) -> None:
        transformed, _ = self._run(_frame(**{"Status Diare": "Tidak Diare"}))
        self.assertEqual(transformed.loc[0, "status_diare_label"], "Tidak Diare")
        self.assertEqual(transformed.loc[0, "status_diare"], 0)

    def test_numeric_conversion_error_is_reported_instead_of_silently_hidden(self) -> None:
        transformed, report = self._run(_frame(**{"BB (kg)": "not numeric"}))
        self.assertTrue(pd.isna(transformed.loc[0, "bb_kg"]))
        self.assertEqual(report["issue_counts_by_type"]["numeric_conversion_error"], 1)
        self.assertEqual(report["conversion_error_count"], 1)
        self.assertEqual(self.internal_issues[0]["column_name"], "bb_kg")
        self.assertNotIn("issues", report)
        self.assertNotIn("not numeric", repr(report))

    def test_fractional_integer_attribute_is_missing_and_flagged(self) -> None:
        transformed, report = self._run(_frame(**{"Umur (bulan)": 12.5}))
        self.assertTrue(pd.isna(transformed.loc[0, "umur_bulan"]))
        self.assertEqual(report["issue_counts_by_type"]["integer_conversion_error"], 1)

    def test_integer_outside_nullable_int64_range_is_flagged(self) -> None:
        transformed, report = self._run(
            _frame(**{"Umur (bulan)": 2**63})
        )
        self.assertTrue(pd.isna(transformed.loc[0, "umur_bulan"]))
        self.assertEqual(report["issue_counts_by_type"]["integer_conversion_error"], 1)

    def test_fractional_rr_is_preserved_with_pending_dtype_issue(self) -> None:
        transformed, report = self._run(_frame(RR=24.5))
        self.assertEqual(str(transformed["rr"].dtype), "Float64")
        self.assertEqual(transformed.loc[0, "rr"], 24.5)
        self.assertEqual(report["pending_decision_issue_count"], 1)
        self.assertEqual(
            report["issue_counts_by_type"]["fractional_rr_dtype_decision_pending"],
            1,
        )

    def test_rr_integer_overflow_is_reported_without_negative_overflow(self) -> None:
        transformed, report = self._run(_frame(RR=2**63))
        self.assertTrue(pd.isna(transformed.loc[0, "rr"]))
        self.assertEqual(report["issue_counts_by_type"]["rr_integer_overflow"], 1)

    def test_rr_large_string_precision_loss_is_reported(self) -> None:
        transformed, report = self._run(_frame(RR="9007199254740993"))
        self.assertTrue(pd.isna(transformed.loc[0, "rr"]))
        self.assertEqual(
            report["issue_counts_by_type"]["rr_integer_precision_loss"],
            1,
        )

    def test_fractional_rr_float_precision_loss_is_not_silently_integerized(self) -> None:
        transformed, report = self._run(_frame(RR="9007199254740992.5"))
        self.assertTrue(pd.isna(transformed.loc[0, "rr"]))
        self.assertEqual(
            report["issue_counts_by_type"]["rr_fractional_precision_loss"],
            1,
        )
        self.assertEqual(report["conversion_error_count"], 1)

    def test_all_missing_rr_is_nullable_candidate_with_pending_issue(self) -> None:
        transformed, report = self._run(_frame(RR=pd.NA))
        self.assertTrue(pd.isna(transformed.loc[0, "rr"]))
        self.assertEqual(str(transformed["rr"].dtype), "Int64")
        self.assertEqual(
            report["conditional_dtype_decisions"]["rr"],
            "Int64_nullable_candidate",
        )
        self.assertEqual(
            report["issue_counts_by_type"]["all_missing_rr_nullable_int64_candidate"],
            1,
        )

    def test_category_text_is_not_trimmed_or_remapped(self) -> None:
        transformed, _ = self._run(_frame(**{"Jenis Kelamin": " Laki-laki "}))
        self.assertEqual(transformed.loc[0, "jenis_kelamin"], " Laki-laki ")

    def test_non_text_identifier_is_flagged_and_not_guessed(self) -> None:
        transformed, report = self._run(_frame(**{"ID BALITA": 7}))
        self.assertTrue(pd.isna(transformed.loc[0, "id_balita"]))
        self.assertEqual(report["issue_counts_by_type"]["text_conversion_error"], 1)

    def test_invalid_target_configuration_is_rejected(self) -> None:
        self.target_mapping["Unknown"] = 0
        with self.assertRaises(InvalidTransformationConfigurationError):
            self._run()

    def test_invalid_date_format_is_rejected(self) -> None:
        with self.assertRaises(InvalidTransformationConfigurationError):
            transform_to_canonical_schema(
                _frame(),
                self.schema,
                "%m/%d/%Y",
                self.month_dictionary,
                self.target_mapping,
            )

    def test_incomplete_month_dictionary_is_rejected(self) -> None:
        self.month_dictionary.pop("Januari")
        with self.assertRaises(InvalidTransformationConfigurationError):
            self._run()

    def test_duplicate_canonical_schema_name_is_rejected(self) -> None:
        self.schema["attributes"][1]["canonical_name"] = "id_balita"
        with self.assertRaises(InvalidTransformationSchemaError):
            self._run()

    def test_semantic_type_and_destination_dtype_mismatch_is_rejected(self) -> None:
        self.schema["attributes"][0]["expected_destination_dtype"] = "Int64"
        with self.assertRaises(InvalidTransformationSchemaError):
            self._run()

    def test_unexpected_or_reordered_source_column_is_rejected(self) -> None:
        dataframe = _frame().loc[:, list(reversed(SOURCE_COLUMNS))]
        with self.assertRaises(TransformationStructureError):
            self._run(dataframe)

    def test_empty_dataframe_is_rejected(self) -> None:
        with self.assertRaises(EmptyDataFrameError):
            self._run(_frame().iloc[0:0].copy())

    def test_input_dataframe_is_unchanged_and_report_contains_no_values(self) -> None:
        dataframe = _frame(**{"ID BALITA": "SYNTHETIC-PRIVATE-ID"})
        original = dataframe.copy(deep=True)
        _, report = self._run(dataframe)
        pd.testing.assert_frame_equal(dataframe, original)
        self.assertNotIn("SYNTHETIC-PRIVATE-ID", repr(report))


if __name__ == "__main__":
    unittest.main()
