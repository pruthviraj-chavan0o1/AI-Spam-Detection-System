
"""Email classification using the trained spam_pipeline.joblib model."""

from functools import lru_cache
from pathlib import Path

import joblib

from config import Config


@lru_cache(maxsize=1)
def load_model():
    """Load the trained ML pipeline once."""

    model_path = Path(Config.MODEL_PATH)

    if not model_path.is_absolute():
        model_path = (
            Path(__file__).resolve().parents[2] / model_path
        )

    if not model_path.exists():
        raise FileNotFoundError(
            f"Spam model not found: {model_path}"
        )

    return joblib.load(model_path)


def normalize_prediction(label):
    """Convert model output into application labels."""

    label = str(label).strip().lower()

    if label in ("1", "spam"):
        return "spam"

    if label in ("0", "ham", "not_spam", "not spam"):
        return "not_spam"

    raise ValueError(f"Unexpected model prediction: {label}")


def classify_email(subject, body, model=None):
    """Classify an email and return its prediction and confidence."""

    subject = str(subject or "").strip()
    body = str(body or "").strip()

    email_text = f"{subject} {body}".strip()

    if not email_text:
        email_text = "(empty email)"

    classifier = model if model is not None else load_model()

    # Get prediction.
    raw_prediction = classifier.predict([email_text])[0]
    prediction = normalize_prediction(raw_prediction)

    # Get confidence when the model supports probabilities.
    confidence = None

    if hasattr(classifier, "predict_proba"):
        probabilities = classifier.predict_proba([email_text])[0]
        confidence = float(max(probabilities))

        # Store confidence as a percentage.
        confidence = round(confidence * 100, 2)

    return {
        "prediction": prediction,
        "confidence": confidence
    }
