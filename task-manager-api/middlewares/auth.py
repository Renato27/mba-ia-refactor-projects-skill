import hmac
from functools import wraps

from flask import request

from errors import ForbiddenError


def build_admin_guard(admin_token):
    """Decorator factory: the route requires the configured token in `X-Admin-Token`.
    With no token configured the guarded routes are disabled."""
    def admin_required(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            supplied = request.headers.get('X-Admin-Token', '')
            if not admin_token or not hmac.compare_digest(supplied.encode(), admin_token.encode()):
                raise ForbiddenError('Token de administrador inválido ou ausente')
            return view(*args, **kwargs)
        return wrapper
    return admin_required
