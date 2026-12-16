"""Ekspor data latih dan uji dari lipatan luar pertama nested CV."""

from sklearn.model_selection import StratifiedKFold

if __package__:
    from .latih_model import RANDOM_STATE
    from .nested_cv import N_OUTER_SPLITS
    from .umum import DATA_PATH, TARGET_COLUMN, load_dataset
else:
    from latih_model import RANDOM_STATE
    from nested_cv import N_OUTER_SPLITS
    from umum import DATA_PATH, TARGET_COLUMN, load_dataset


def main() -> None:
    data, features, target = load_dataset()
    splitter = StratifiedKFold(
        n_splits=N_OUTER_SPLITS, shuffle=True, random_state=RANDOM_STATE
    )
    train_idx, test_idx = next(splitter.split(features, target))

    ids = data["ID BALITA"]
    if ids.isna().any() or ids.iloc[train_idx].isin(ids.iloc[test_idx]).any():
        raise ValueError("ID BALITA kosong atau muncul di kedua bagian data.")

    # Pertahankan label teks dan nilai kosong untuk pipeline praproses model.
    labeled = features.join(data[TARGET_COLUMN])
    for name, indices in (("train.csv", train_idx), ("test.csv", test_idx)):
        subset = labeled.iloc[indices]
        path = DATA_PATH.with_name(name)
        subset.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")
        print(f"{path} ({len(subset)} baris) {subset[TARGET_COLUMN].value_counts().to_dict()}")


if __name__ == "__main__":
    main()
