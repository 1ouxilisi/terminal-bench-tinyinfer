"""A deterministic toy model used to make the task CPU-only and dependency-free."""

FNV_OFFSET = 2166136261
FNV_PRIME = 16777619


def _hash_tokens(tokens: list[str]) -> int:
    """FNV-1a hash over the token stream."""
    value = FNV_OFFSET
    for token in tokens:
        for char in token:
            value ^= ord(char)
            value = (value * FNV_PRIME) & 0xFFFFFFFF
        # Separate tokens so ["ab", "c"] and ["a", "bc"] do not collide.
        value ^= 0x20
        value = (value * FNV_PRIME) & 0xFFFFFFFF
    return value


def predict(tokens: list[str]) -> dict:
    """Return a deterministic label and confidence for the given tokens."""
    digest = _hash_tokens(tokens)
    label = "positive" if digest % 2 == 0 else "negative"
    confidence = round(0.5 + (digest % 50) / 100.0, 4)
    return {"label": label, "confidence": confidence}
