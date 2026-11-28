import hmac

from werkzeug.security import check_password_hash, generate_password_hash

HASH_PREFIXES = ("scrypt:", "pbkdf2:")


def hash_password(password):
    return generate_password_hash(password)


def verify_password(stored, password):
    """Return (ok, needs_upgrade). Legacy plaintext values are accepted once and flagged for re-hash."""
    if stored.startswith(HASH_PREFIXES):
        return check_password_hash(stored, password), False
    ok = hmac.compare_digest(stored.encode(), password.encode())
    return ok, ok
