
def decide(
    is_spam: bool,
    confidence: float,
    threshold: float = 0.80
) -> dict:
    """
    Decide whether an email should be blocked based on
    the spam classifier prediction and confidence score.
    """

    confidence = float(confidence)

    if not 0.0 <= confidence <= 100.0:
        raise ValueError("Confidence must be between 0 and 100.")

    if not 0.0 <= threshold <= 1.0:
        raise ValueError("Threshold must be between 0 and 1.")

    # Support confidence represented as either a percentage
    # (e.g. 85.0) or a probability (e.g. 0.85).
    probability = confidence / 100.0 if confidence > 1.0 else confidence

    blocked = bool(is_spam) and probability >= threshold

    return {
        "is_spam": bool(is_spam),
        "confidence": confidence,
        "blocked": blocked,
        "warning": (
            "This email was classified as spam and cannot be opened."
            if blocked
            else None
        ),
    }


