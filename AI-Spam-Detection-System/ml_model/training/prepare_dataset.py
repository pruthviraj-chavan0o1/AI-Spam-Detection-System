
from pathlib import Path
from email import policy
from email.parser import BytesParser

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = ROOT / "ml_model" / "dataset"
OUTPUT_FILE = DATASET_DIR / "spamassassin_labeled.csv"


def get_label(path):
    parts = [p.lower() for p in path.parts]

    if any(p.startswith("easy_ham") for p in parts):
        return "ham"

    if any(p == "spam" or p.startswith("spam-") for p in parts):
        return "spam"

    return None


def extract_text(path):
    try:
        with path.open("rb") as f:
            message = BytesParser(policy=policy.default).parse(f)

        subject = str(message.get("subject", "") or "")
        bodies = []

        parts = message.walk() if message.is_multipart() else [message]

        for part in parts:
            if part.get_content_type() != "text/plain":
                continue
            if part.get_content_disposition() == "attachment":
                continue

            try:
                content = part.get_content()
                if isinstance(content, str):
                    bodies.append(content)
            except (LookupError, UnicodeError, ValueError):
                pass

        return " ".join((subject + "\n" + "\n".join(bodies)).split())

    except (OSError, ValueError, TypeError):
        return ""


def main():
    if not DATASET_DIR.exists():
        raise FileNotFoundError(f"Dataset folder missing: {DATASET_DIR}")

    records = []

    for path in DATASET_DIR.rglob("*"):
        if not path.is_file():
            continue

        if path.suffix.lower() in {".bz2", ".gz", ".zip", ".tar", ".csv"}:
            continue

        label = get_label(path)
        if label is None:
            continue

        text = extract_text(path)
        if len(text) >= 20:
            records.append({"text": text, "label": label})

    if not records:
        raise RuntimeError(
            "No emails found. Check that the extracted easy_ham and spam "
            "folders are inside ml_model/dataset."
        )

    df = pd.DataFrame(records)
    df = df.drop_duplicates(subset=["text"])
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)

    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8")

    print("CSV created:", OUTPUT_FILE)
    print("Total emails:", len(df))
    print("\nLabel counts:")
    print(df["label"].value_counts())


if __name__ == "__main__":
    main()
