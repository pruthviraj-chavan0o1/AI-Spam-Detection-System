
from pathlib import Path
from email import policy
from email.parser import BytesParser

import pandas as pd


# Project paths
BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent

# Three dataset folders
DATASET_HAM_1 = BACKEND_DIR / "ml_model" / "easy_ham"
DATASET_HAM_2 = PROJECT_ROOT / "ml_model" / "dataset" / "ham" / "easy_ham_2"
DATASET_SPAM = PROJECT_ROOT / "ml_model" / "dataset" / "spam"

# Output CSV
OUTPUT_FILE = (
    PROJECT_ROOT / "ml_model" / "dataset" / "spamassassin_labeled.csv"
)


def extract_email_text(file_path):
    """Extract subject and readable body from an email."""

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


def collect_emails(folder, label, records):
    """Read all individual email files from a folder."""

    if not folder.exists():
        raise FileNotFoundError(f"Dataset folder not found: {folder}")

    count = 0
    skipped = 0

    for file_path in folder.rglob("*"):

        if not file_path.is_file():
            continue

        if file_path.suffix.lower() in {
            ".bz2", ".gz", ".zip", ".tar", ".csv"
        }:
            continue

        text = extract_email_text(file_path)

        if len(text) < 20:
            skipped += 1
            continue

        records.append({
            "text": text,
            "label": label
        })

        count += 1

    print(f"{label.upper()} from {folder}: {count} emails")
    print(f"Skipped: {skipped}")

    return skipped


def main():

    records = []

    skipped = 0

    print("\nPreparing SpamAssassin dataset...\n")

    # Collect ham emails from both locations
    skipped += collect_emails(
        DATASET_HAM_1, "ham", records
    )

    skipped += collect_emails(
        DATASET_HAM_2, "ham", records
    )

    # Collect spam emails
    skipped += collect_emails(
        DATASET_SPAM, "spam", records
    )

    if not records:
        raise RuntimeError("No valid email files found.")

    df = pd.DataFrame(records)

    before = len(df)

    # Remove exact duplicate text with the same label
    df = df.drop_duplicates(
        subset=["text", "label"]
    )

    duplicates_removed = before - len(df)

    # Remove identical text carrying conflicting labels
    conflicting = (
        df.groupby("text")["label"].transform("nunique") > 1
    )

    conflicting_removed = int(conflicting.sum())

    df = df[~conflicting]

    # Shuffle dataset
    df = df.sample(
        frac=1,
        random_state=42
    ).reset_index(drop=True)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8"
    )

    print("\n========== DATASET COMPLETE ==========")

    print(f"Total unique emails: {len(df)}")

    print("\nClass distribution:")
    print(df["label"].value_counts().to_string())

    print(f"\nDuplicate records removed: {duplicates_removed}")
    print(f"Conflicting records removed: {conflicting_removed}")
    print(f"Short or empty emails skipped: {skipped}")

    print(f"\nCSV saved at:\n{OUTPUT_FILE}")

    print("\nFirst 3 records:")
    print(df.head(3).to_string(index=False))


if __name__ == "__main__":
    main()
