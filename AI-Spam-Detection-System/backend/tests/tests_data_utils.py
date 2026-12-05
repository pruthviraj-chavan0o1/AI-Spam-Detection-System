"""Run from backend/:  pytest tests/test_data_utils.py -v"""
import pandas as pd
import pytest

from backend.ml.text_utils import load_dataset, split_dataset


def _write(tmp_path, rows):
    path = tmp_path / "d.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def test_cleaning_mapping_and_dedup(tmp_path):
    valid = [{"subject": f"s{i}", "text": f"unique body number {i}",
              "label": "spam" if i % 2 else "ham"} for i in range(20)]
    rows = valid + [
        dict(valid[0]),                                                  # exact duplicate
        {"subject": "c", "text": "conflicting", "label": "spam"},        # same text,
        {"subject": "c", "text": "conflicting", "label": "ham"},         # different labels
        {"subject": "", "text": "", "label": "spam"},                    # empty
        {"subject": "u", "text": "unknown label body", "label": "maybe"},
    ]
    df, rep = load_dataset(_write(tmp_path, rows))
    assert len(df) == 20 and set(df["label"]) == {0, 1}
    assert rep["dropped_unknown_label"] == 1
    assert rep["dropped_empty"] == 1
    assert rep["dropped_conflicting"] == 2
    assert rep["dropped_duplicates"] == 1


def test_missing_columns_raise(tmp_path):
    with pytest.raises(ValueError):
        load_dataset(_write(tmp_path, [{"a": "x", "b": "y"}]))


def test_mostly_unknown_labels_raise(tmp_path):
    rows = [{"text": f"body {i}", "label": "x"} for i in range(10)]
    with pytest.raises(ValueError):
        load_dataset(_write(tmp_path, rows))


def test_splits_never_overlap():
    df = pd.DataFrame({"text": [f"message {i}" for i in range(200)],
                       "label": [i % 2 for i in range(200)]})
    train, val, test = split_dataset(df, seed=1)
    assert len(train) + len(val) + len(test) == 200
    sets = [set(train["text"]), set(val["text"]), set(test["text"])]
    assert not (sets[0] & sets[1]) and not (sets[0] & sets[2]) and not (sets[1] & sets[2])
    for part in (train, val, test):
        assert set(part["label"]) == {0, 1}
        