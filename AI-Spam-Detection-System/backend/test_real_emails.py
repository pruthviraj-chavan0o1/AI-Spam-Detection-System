
from pathlib import Path

import joblib
import pandas as pd


BACKEND_DIR = Path(__file__).resolve().parent

CSV_PATH = BACKEND_DIR / "real_gmail_test.csv"

CURRENT_MODEL = (
    BACKEND_DIR / "artifacts" / "spam_pipeline.joblib"
)

CANDIDATE_MODEL = (
    BACKEND_DIR / "artifacts" / "spam_pipeline_candidate.joblib"
)


def main():
    df = pd.read_csv(CSV_PATH)

    current_model = joblib.load(CURRENT_MODEL)
    candidate_model = joblib.load(CANDIDATE_MODEL)

    print("\nREAL GMAIL EMAIL TEST")
    print("=====================")

    for index, row in df.iterrows():
        email_text = str(row["text"])
        actual_label = str(row["label"]).strip().lower()

        current_prediction = str(
            current_model.predict([email_text])[0]
        ).lower()

        candidate_prediction = str(
            candidate_model.predict([email_text])[0]
        ).lower()

        print(f"\nEmail {index + 1}")
        print("Actual:", actual_label)
        print("Current model:", current_prediction)
        print("Candidate model:", candidate_prediction)


if __name__ == "__main__":
    main()
