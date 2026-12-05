import argparse
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, f1_score
from sklearn.pipeline import Pipeline

from ml.data_utils import load_dataset, split_dataset

MODEL_PATH = Path("ml_model") / "spam_model.joblib"


def build_text(df):
    """Combine subject and body when a subject column exists."""
    if "subject" in df.columns:
        return (df["subject"].fillna("") + " " + df["text"]).str.strip()
    return df["text"]


def main(csv_path, seed=42):
    df, report = load_dataset(csv_path)
    print("Cleaning report:", report)

    train, val, test = split_dataset(df, seed=seed)
    print(f"Split sizes -> train: {len(train)}, val: {len(val)}, test: {len(test)}")

    model = Pipeline([
        ("tfidf", TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2),
            min_df=2,
            sublinear_tf=True,
        )),
        ("clf", LogisticRegression(
            max_iter=1000,
            class_weight="balanced",
            random_state=seed,
        )),
    ])

    model.fit(build_text(train), train["label"])

    val_pred = model.predict(build_text(val))
    print(f"\nValidation F1 (spam): {f1_score(val['label'], val_pred):.4f}")

    test_pred = model.predict(build_text(test))
    print("\nTest set results:")
    print(classification_report(
        test["label"], test_pred, target_names=["ham", "spam"], digits=4
    ))

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print(f"Model saved to {MODEL_PATH.resolve()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train the spam classifier.")
    parser.add_argument("csv_path", help="CSV with 'text' and 'label' columns")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    main(args.csv_path, args.seed)
    