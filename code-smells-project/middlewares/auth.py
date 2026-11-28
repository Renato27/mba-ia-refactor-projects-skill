import hmac
from functools import wraps

from flask import current_app, g, request

from constants import ADMIN_TOKEN_HEADER, USER_TYPE_ADMIN
from errors import ForbiddenError, UnauthorizedError
from utils.security import read_token

BEARER_PREFIX = "Bearer "


def _admin_token_ok():
    expected = current_app.config.get("ADMIN_TOKEN")
    supplied = request.headers.get(ADMIN_TOKEN_HEADER, "")
    return bool(expected) and hmac.compare_digest(supplied.encode(), expected.encode())


def require_admin(fn):
    """Admin-token only (destructive /admin/* routes)."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not _admin_token_ok():
            raise ForbiddenError("Token de administrador requerido")
        return fn(*args, **kwargs)
    return wrapper


def current_user():
    return g.current_user


class Auth:
    """Guards for routes that accept the admin token or a signed user token."""

    def __init__(self, users):
        self._users = users

    def _authenticate(self):
        if _admin_token_ok():
            return {"id": None, "is_admin": True}
        header = request.headers.get("Authorization", "")
        token = header[len(BEARER_PREFIX):].strip() if header.startswith(BEARER_PREFIX) else ""
        uid = read_token(current_app.config["SECRET_KEY"], token, current_app.config["TOKEN_TTL"])
        user = self._users.get(uid) if uid is not None else None
        if user is None:
            raise UnauthorizedError("Autenticação requerida")
        return {"id": user["id"], "is_admin": user["tipo"] == USER_TYPE_ADMIN}

    def required(self, fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            g.current_user = self._authenticate()
            return fn(*args, **kwargs)
        return wrapper

    def admin_only(self, fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            g.current_user = self._authenticate()
            if not g.current_user["is_admin"]:
                raise ForbiddenError("Acesso restrito a administradores")
            return fn(*args, **kwargs)
        return wrapper
