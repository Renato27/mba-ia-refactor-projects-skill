from itsdangerous import BadSignature, URLSafeTimedSerializer

from constants import TOKEN_SALT


class TokenSigner:
    """Signed, expiring login tokens (itsdangerous ships with Flask)."""

    def __init__(self, secret_key, ttl_seconds):
        self._serializer = URLSafeTimedSerializer(secret_key, salt=TOKEN_SALT)
        self._ttl_seconds = ttl_seconds

    def issue(self, user_id):
        return self._serializer.dumps({'user_id': user_id})

    def verify(self, token):
        """Return the user id carried by a valid, unexpired token, else None (also covers SignatureExpired)."""
        try:
            return self._serializer.loads(token, max_age=self._ttl_seconds)['user_id']
        except (BadSignature, KeyError, TypeError):
            return None
