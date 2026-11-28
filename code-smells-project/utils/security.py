import hmac

from itsdangerous import BadSignature, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

HASH_PREFIXES = ("scrypt:", "pbkdf2:")
TOKEN_SALT = "auth"


def hash_password(password):
    return generate_password_hash(password)


def verify_password(stored, password):
    """Return (ok, needs_upgrade). Legacy plaintext values are accepted once and flagged for re-hash."""
    if stored.startswith(HASH_PREFIXES):
        return check_password_hash(stored, password), False
    ok = hmac.compare_digest(stored.encode(), password.encode())
    return ok, ok


def issue_token(secret_key, user_id):
    return URLSafeTimedSerializer(secret_key, salt=TOKEN_SALT).dumps({"uid": user_id})


def read_token(secret_key, token, max_age):
    """Return the user id inside a valid, unexpired token, else None."""
    try:
        payload = URLSafeTimedSerializer(secret_key, salt=TOKEN_SALT).loads(token, max_age=max_age)
        return payload["uid"]
    except (BadSignature, KeyError, TypeError):
        return None
