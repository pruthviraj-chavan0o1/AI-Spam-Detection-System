
from pathlib import Path

import joblib
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)
from sklearn.model_selection import train_test_split


BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent

CSV_PATH = (
    PROJECT_ROOT / "ml_model" / "dataset"
    / "spamassassin_labeled.csv"
)

OLD_MODEL_PATH = BACKEND_DIR / "artifacts" / "spam_pipeline.joblib"
NEW_MODEL_PATH = BACKEND_DIR / "artifacts" / "spam_pipeline_candidate.joblib"


def normalize_label(label):
    label = str(label).strip().lower()

    if label in ("spam", "1"):
        return "spam"

    if label in ("ham", "0", "not_spam", "not spam"):
        return "ham"

    raise ValueError(f"Unknown model label: {label}")


def evaluate_model(name, model, X_test, y_test):
    predictions = [
        normalize_label(prediction)
        for prediction in model.predict(X_test)
    ]

    print(f"\n========== {name} ==========")

    print(
        f"Accuracy: {accuracy_score(y_test, predictions) * 100:.2f}%"
    )

    print("\nClassification Report:")

    print(
        classification_report(
            y_test,
            predictions,
            labels=["ham", "spam"],
            zero_division=0,
            digits=4
        )
    )

    print("Confusion Matrix:")
    print(
        confusion_matrix(
            y_test,
            predictions,
            labels=["ham", "spam"]
        )
    )


def main():
    print("Loading dataset...")

    df = pd.read_csv(CSV_PATH)

    df["text"] = df["text"].fillna("").astype(str)
    df["label"] = df["label"].str.lower().str.strip()

    df = df[df["label"].isin(["ham", "spam"])]
    df = df[df["text"].str.strip() != ""]

    X = df["text"]
    y = df["label"]

    # Same test split used during candidate model training
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    print("Test emails:", len(X_test))

    print("\nLoading existing models...")

    old_model = joblib.load(OLD_MODEL_PATH)
    new_model = joblib.load(NEW_MODEL_PATH)

    evaluate_model(
        "CURRENT MODEL",
        old_model,
        X_test,
        y_test
    )

    evaluate_model(
        "NEW CANDIDATE MODEL",
        new_model,
        X_test,
        y_test
    )


if __name__ == "__main__":
    main()
