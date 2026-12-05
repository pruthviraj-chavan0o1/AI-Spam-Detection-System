
from pathlib import Path
from email import policy
from email.parser import BytesParser

import pandas as pd

# Project dataset directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = PROJECT_ROOT / "ml_model" / "dataset"
OUTPUT_FILE = DATASET_DIR / "spamassassin_labeled.csv"


def get_label(file_path):
    """Identify the label from the extracted dataset folder."""
    parts = [part.lower() for part in file_path.parts]

    if any(part.startswith("easy_ham") for part in parts):
        return "ham"

    if any(part == "spam" or part.startswith("spam-") for part in parts):
        return "spam"

    return None


def extract_email_text(file_path):
    """Extract the subject and readable body from an email."""
    try:
        with file_path.open("rb") as email_file:
            message = BytesParser(policy=policy.default).parse(email_file)

        subject = str(message.get("subject", "") or "")
        body_parts = []

        if message.is_multipart():
            for part in message.walk():
                if part.get_content_type() != "text/plain":
                    continue
                if part.get_content_disposition() == "attachment":
                    continue

                try:
                    content = part.get_content()
                    if isinstance(content, str):
                        body_parts.append(content)
                except (LookupError, UnicodeError, ValueError):
                    continue
        else:
            try:
                content = message.get_content()
                if isinstance(content, str):
                    body_parts.append(content)
            except (LookupError, UnicodeError, ValueError):
                pass

        text = subject + "\n" + "\n".join(body_parts)
        return " ".join(text.split())

    except (OSError, ValueError, TypeError) as error:
        print(f"Skipped {file_path.name}: {error}")
        return ""


def main():
    if not DATASET_DIR.exists():
        raise FileNotFoundError(
            f"Dataset folder not found: {DATASET_DIR}"
        )

    records = []
    skipped = 0

    # Search recursively for extracted email files.
    for file_path in DATASET_DIR.rglob("*"):
        if not file_path.is_file():
            continue

        # Do not parse compressed archives or the output CSV.
        if file_path.suffix.lower() in {
            ".bz2", ".gz", ".zip", ".tar", ".csv"
        }:
            continue

        label = get_label(file_path)
        if label is None:
            continue

        text = extract_email_text(file_path)

        if len(text) < 20:
            skipped += 1
            continue

        records.append({
            "text": text,
            "label": label
        })

    if not records:
        raise RuntimeError(
            "No labeled emails found. Check the extracted folder names "
            "and ensure easy_ham and spam contain individual email files."
        )

    df = pd.DataFrame(records)
    df = df.drop_duplicates(subset=["text"])
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)

    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8")

    print("\nDataset preparation complete!")
    print(f"CSV saved to: {OUTPUT_FILE}")
    print(f"Total unique emails: {len(df)}")
    print("\nClass distribution:")
    print(df["label"].value_counts().to_string())
    print(f"\nShort or empty emails skipped: {skipped}")
    print("\nFirst 3 rows:")
    print(df.head(3).to_string(index=False))


if __name__ == "__main__":
    main()

