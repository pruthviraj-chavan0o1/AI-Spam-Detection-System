"""Text cleaning shared by training AND the live classifier. Change with care:
a model must be retrained after any change to this file."""
import hashlib
import html
import re

MAX_RAW_CHARS = 200_000     # bound regex work on huge messages
MAX_CHARS = 20_000          # characters kept after cleaning

_SCRIPT_STYLE_RE = re.compile(r"(?is)<(script|style)[^>]*>.*?</\1>")
_TAG_RE = re.compile(r"<[^>]+>")
_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.I)
_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_WS_RE = re.compile(r"\s+")


def clean_text(text) -> str:
    """Strip HTML/scripts, unescape entities, mask URLs/addresses, lowercase."""
    if text is None or (isinstance(text, float) and text != text):   # None or NaN
        return ""
    if not isinstance(text, str):
        text = str(text)
    text = text[:MAX_RAW_CHARS]
    text = _SCRIPT_STYLE_RE.sub(" ", text)
    text = _TAG_RE.sub(" ", text)
    text = html.unescape(text)
    text = _URL_RE.sub(" urltoken ", text)
    text = _EMAIL_RE.sub(" emailtoken ", text)
    text = _WS_RE.sub(" ", text).strip().lower()
    return text[:MAX_CHARS]


def build_text(subject, body) -> str:
    """The model sees subject and body together as one string."""
    return f"{clean_text(subject)} {clean_text(body)}".strip()


def fingerprint(text: str) -> str:
    """SHA-256 of the classified text. Lets us detect a stale classification
    without storing the email body."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
