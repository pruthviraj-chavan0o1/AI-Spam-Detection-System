
from pathlib import Path

import joblib

from ml.text_utils import clean_text


class SpamClassifier:
    def __init__(self, model_path=None):
        project_root = Path(__file__).resolve().parent.parent

        if model_path is None:
            model_path = (
                project_root
                / "ml_model"
                / "saved"
                / "spam_classifier.joblib"
            )

        self.model_path = Path(model_path)
        self.model = joblib.load(self.model_path)

    def predict(self, text: str):
        cleaned = clean_text(text)
        prediction = self.model.predict([cleaned])[0]

        result = {
            "is_spam": bool(prediction == 1 or str(prediction).lower() == "spam"),
            "label": str(prediction),
        }

        if hasattr(self.model, "predict_proba"):
            probabilities = self.model.predict_proba([cleaned])[0]
            classes = list(self.model.classes_)

            spam_index = next(
                (
                    i for i, label in enumerate(classes)
                    if str(label).lower() in ("1", "spam")
                ),
                None,
            )

            if spam_index is not None:
                result["confidence"] = float(probabilities[spam_index]) * 100

        return result
