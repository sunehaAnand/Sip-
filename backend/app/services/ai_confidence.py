MIN_CONFIDENCE_THRESHOLD = 50


class LowConfidenceError(Exception):
    """An F6 response's confidence fell below the minimum to act on automatically."""


def require_confidence(confidence: int, *, context: str) -> None:
    if confidence < MIN_CONFIDENCE_THRESHOLD:
        raise LowConfidenceError(
            f"{context}: AI confidence {confidence} is below the minimum "
            f"threshold of {MIN_CONFIDENCE_THRESHOLD}"
        )
