from itsdangerous import URLSafeTimedSerializer


class TokenSigner:
    """Signed login tokens (itsdangerous ships with Flask)."""

    def __init__(self, secret_key):
        self._serializer = URLSafeTimedSerializer(secret_key, salt='login-token')

    def issue(self, user_id):
        return self._serializer.dumps({'user_id': user_id})
