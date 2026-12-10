
from pathlib import Path

import joblib
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


# ==========================================
# PROJECT PATHS
# ==========================================

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent

CSV_PATH = (
    PROJECT_ROOT
    / "ml_model"
    / "dataset"
    / "spamassassin_labeled.csv"
)

# Save separately. Do not overwrite the working model.
MODEL_PATH = BACKEND_DIR / "artifacts" / "spam_pipeline_candidate.joblib"


# ==========================================
# LOAD DATASET
# ==========================================

def load_dataset():

    if not CSV_PATH.exists():
        raise FileNotFoundError(
            f"Dataset CSV not found: {CSV_PATH}"
        )

    df = pd.read_csv(CSV_PATH)

    required_columns = {"text", "label"}

    if not required_columns.issubset(df.columns):
        raise ValueError(
            "CSV must contain text and label columns."
        )

    df["text"] = df["text"].fillna("").astype(str)
    df["label"] = df["label"].str.lower().str.strip()

    df = df[df["label"].isin(["ham", "spam"])]
    df = df[df["text"].str.strip() != ""]

    if df["label"].nunique() != 2:
        raise ValueError("Dataset must contain both ham and spam.")

    print("\nDataset loaded successfully!")
    print(f"Total emails: {len(df)}")

    print("\nClass distribution:")
    print(df["label"].value_counts())

    return df


# ==========================================
# TRAIN MODEL
# ==========================================

def train_model():

    df = load_dataset()

    X = df["text"]
    y = df["label"]

    # Keep a separate test dataset.
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    print("\nTraining emails:", len(X_train))
    print("Testing emails:", len(X_test))

    # TF-IDF + Logistic Regression
    model = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                stop_words="english",
                ngram_range=(1, 2),
                min_df=2,
                sublinear_tf=True,
                max_features=100000
            )
        ),
        (
            "classifier",
            LogisticRegression(
                max_iter=2000,
                class_weight="balanced",
                random_state=42
            )
        )
    ])

    print("\nTraining model...")

    model.fit(X_train, y_train)

    # ======================================
    # EVALUATE MODEL
    # ======================================

    predictions = model.predict(X_test)

    print("\n========== MODEL RESULTS ==========")

    print(
        f"\nAccuracy: {accuracy_score(y_test, predictions) * 100:.2f}%"
    )

    print(
        f"Spam F1-score: "
        f"{f1_score(y_test, predictions, pos_label='spam'):.4f}"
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

    print("Confusion Matrix (rows=actual, columns=predicted):")
    print(
        confusion_matrix(
            y_test,
            predictions,
            labels=["ham", "spam"]
        )
    )

    # ======================================
    # SAVE CANDIDATE MODEL
    # ======================================

    MODEL_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    joblib.dump(model, MODEL_PATH)

    print("\nCandidate model saved successfully!")
    print(MODEL_PATH)


if __name__ == "__main__":
    train_model()
