"""Central configuration. All secrets come from environment variables (.env)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = float(raw)
    except ValueError:
        raise RuntimeError(f"Environment variable {name} must be a number.") from None
    if not 0.5 <= value <= 1.0:
        raise RuntimeError(f"Environment variable {name} must be between 0.5 and 1.0.")
    return value


class Config:
    ENV = os.getenv("FLASK_ENV", "development")
    IS_PRODUCTION = ENV == "production"

    SECRET_KEY = os.getenv("SECRET_KEY", "")
    FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:4200")
    SESSION_LIFETIME_MINUTES = int(os.getenv("SESSION_LIFETIME_MINUTES", "60"))
    SESSION_COOKIE_SECURE = IS_PRODUCTION

    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "spam_detector")
    DB_POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "5"))

    GOOGLE_CLIENT_SECRETS_FILE = os.getenv("GOOGLE_CLIENT_SECRETS_FILE", "")
    GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "")
    TOKEN_ENCRYPTION_KEY = os.getenv("TOKEN_ENCRYPTION_KEY", "")

    MODEL_PATH = BASE_DIR / os.getenv("MODEL_PATH", "artifacts/spam_pipeline.joblib")
    SPAM_THRESHOLD = _float("SPAM_THRESHOLD", 0.85)
    NOT_SPAM_THRESHOLD = _float("NOT_SPAM_THRESHOLD", 0.85)

    @classmethod
    def require(cls, *names: str) -> None:
        """Fail fast, naming the missing settings (never printing their values)."""
        missing = [n for n in names if not getattr(cls, n, None)]
        if missing:
            raise RuntimeError(
                "Missing required configuration: " + ", ".join(missing)
                + ". Check backend/.env"
            )
            