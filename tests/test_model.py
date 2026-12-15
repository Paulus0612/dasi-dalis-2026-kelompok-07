import pytest

from models.kode.umum import (
    FEATURE_COLUMNS,
    FORBIDDEN_FEATURES,
    assert_valid_features,
)


@pytest.mark.parametrize("forbidden_feature", FORBIDDEN_FEATURES)
def test_forbidden_columns_cannot_be_added_to_features(forbidden_feature):
    with pytest.raises(AssertionError, match="Kolom terlarang"):
        assert_valid_features((*FEATURE_COLUMNS, forbidden_feature))


def test_diarrhea_definition_fields_are_not_features():
    assert "Frekuensi BAB 24 jam" not in FEATURE_COLUMNS
    assert "Bentuk feses" not in FEATURE_COLUMNS
