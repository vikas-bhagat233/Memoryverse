import hashlib, secrets

DEFAULT_PERMISSIONS = ["memory:read", "memory:write", "memory:validate", "memory:delete", "history:read"]


def generate_key() -> tuple[str, str, str]:
    """Returns (plaintext, prefix, sha256-hash). Plaintext is shown once and never stored."""
    raw = "mv_" + secrets.token_urlsafe(32)
    return raw, raw[:10], hash_key(raw)


def hash_key(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()
