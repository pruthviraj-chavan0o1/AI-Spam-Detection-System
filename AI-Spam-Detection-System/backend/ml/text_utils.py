import pandas as pd
from sklearn.model_selection import train_test_split

LABEL_MAP = {"ham": 0, "spam": 1, "0": 0, "1": 1}


def load_dataset(path):
    """Load a CSV, clean it, and return (df, report).

    df has columns: text, label (0 = ham, 1 = spam), plus subject if present.
    """
    raw = pd.read_csv(path, dtype=str, keep_default_na=False)

    missing = {"text", "label"} - set(raw.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    report = {"rows_in": len(raw)}

    df = raw.copy()
    df["text"] = df["text"].str.strip()
    df["label"] = df["label"].str.strip().str.lower().map(LABEL_MAP)

    # Unknown labels
    unknown = df["label"].isna()
    report["dropped_unknown_label"] = int(unknown.sum())
    if len(df) == 0 or unknown.mean() > 0.5:
        raise ValueError("Most labels are unknown; expected 'spam' or 'ham'.")
    df = df[~unknown]

    # Empty text
    empty = df["text"] == ""
    report["dropped_empty"] = int(empty.sum())
    df = df[~empty]

    # Exact duplicates (same text and label)
    before = len(df)
    df = df.drop_duplicates(subset=["text", "label"])
    report["dropped_duplicates"] = before - len(df)

    # Same text with conflicting labels: drop all copies
    conflicting = df.groupby("text")["label"].transform("nunique") > 1
    report["dropped_conflicting"] = int(conflicting.sum())
    df = df[~conflicting]

    df["label"] = df["label"].astype(int)
    df = df.reset_index(drop=True)
    report["rows_out"] = len(df)
    return df, report


def split_dataset(df, seed=42, val_size=0.1, test_size=0.1):
    """Stratified split into (train, val, test) DataFrames with no overlap."""
    train_val, test = train_test_split(
        df, test_size=test_size, random_state=seed, stratify=df["label"]
    )
    val_fraction = val_size / (1 - test_size)
    train, val = train_test_split(
        train_val, test_size=val_fraction, random_state=seed,
        stratify=train_val["label"],
    )
    return train, val, test

import hashlib
import re
import unicodedata


def clean_text(text: str) -> str:
    """Normalize email text for spam classification."""
    if not isinstance(text, str):
        text = "" if text is None else str(text)

    text = unicodedata.normalize("NFKC", text)
    text = text.lower()
    text = re.sub(r"https?://\S+|www\.\S+", " URL ", text)
    text = re.sub(r"\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b", " EMAIL ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def build_text(subject: str = "", body: str = "") -> str:
    """Combine an email subject and body into classifier input."""
    subject = subject or ""
    body = body or ""

    return clean_text(f"Subject: {subject}\n{body}")


def fingerprint(text: str) -> str:
    """Generate a stable SHA-256 fingerprint of normalized text."""
    normalized = clean_text(text)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

