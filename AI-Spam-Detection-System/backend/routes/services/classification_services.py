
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
        model_path = Path(__file__).resolve().parent.parent / model_path

    if not model_path.exists():
        raise FileNotFoundError(
            f"Spam model not found: {model_path}"
        )

    return joblib.load(model_path)


def classify_email(subject, body, model=None):
    """Classify an email as spam or not_spam."""

    subject = subject or ""
    body = body or ""

    email_text = f"{subject} {body}".strip()

    if not email_text:
        email_text = "(empty email)"

    classifier = model if model is not None else load_model()

    prediction = str(classifier.predict([email_text])[0]).lower()

    if prediction == "spam":
        result = "spam"
    elif prediction in ("ham", "not_spam", "not spam"):
        result = "not_spam"
    else:
        raise ValueError(
            f"Unexpected model prediction: {prediction}"
        )

    confidence = None

    if hasattr(classifier, "predict_proba"):
        probabilities = classifier.predict_proba([email_text])[0]
        classes = [str(c).lower() for c in classifier.classes_]

        predicted_class = "spam" if result == "spam" else "ham"

        if predicted_class in classes:
            confidence = float(
                probabilities[classes.index(predicted_class)]
            )

    return {
        "prediction": result,
        "confidence": confidence
    }
