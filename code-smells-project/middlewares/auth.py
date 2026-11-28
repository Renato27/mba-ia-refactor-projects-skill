import hmac
from functools import wraps

from flask import current_app, request

from errors import ForbiddenError


def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        expected = current_app.config.get("ADMIN_TOKEN")
        supplied = request.headers.get("X-Admin-Token", "")
        if not expected or not hmac.compare_digest(supplied.encode(), expected.encode()):
            raise ForbiddenError("Token de administrador requerido")
        return fn(*args, **kwargs)
    return wrapper
