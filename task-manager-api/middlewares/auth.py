import hmac
from collections import namedtuple
from functools import wraps

from flask import g, request

from constants import ADMIN_TOKEN_HEADER, AUTHORIZATION_HEADER
from errors import ForbiddenError, UnauthorizedError

CurrentUser = namedtuple('CurrentUser', 'id is_admin can_view_all')
BEARER_PREFIX = 'Bearer '


class Auth:
    """Resolves the caller from `X-Admin-Token` (acts as admin) or `Authorization: Bearer <signed token>`."""

    def __init__(self, admin_token, token_signer, user_model):
        self.admin_token = admin_token
        self.token_signer = token_signer
        self.user_model = user_model

    def _resolve(self):
        supplied = request.headers.get(ADMIN_TOKEN_HEADER)
        if supplied and self.admin_token and hmac.compare_digest(supplied.encode(), self.admin_token.encode()):
            return CurrentUser(None, True, True)
        header = request.headers.get(AUTHORIZATION_HEADER, '')
        if not header.startswith(BEARER_PREFIX):
            return None
        user_id = self.token_signer.verify(header[len(BEARER_PREFIX):].strip())
        user = self.user_model.find(user_id) if user_id is not None else None
        if not user or not user.active:
            return None
        return CurrentUser(user.id, user.is_admin(), user.can_view_all())

    def _guard(self, view, check=None, public=False):
        """Wrap `view`: resolve the caller, reject anonymous ones unless `public`, then run `check(user, kwargs)`."""
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = g.current_user = self._resolve()
            if not public:
                if user is None:
                    raise UnauthorizedError('Autenticação necessária')
                if check:
                    check(user, kwargs)
            return view(*args, **kwargs)
        return wrapper

    def optional(self, view):
        """Public route; `current_user()` is the caller when credentials are valid, else None."""
        return self._guard(view, public=True)

    def required(self, view):
        return self._guard(view)

    def admin_required(self, view):
        def check(user, kwargs):
            if not user.is_admin:
                raise ForbiddenError('Acesso restrito a administradores')
        return self._guard(view, check)

    def manager_or_admin(self, view):
        def check(user, kwargs):
            if not user.can_view_all:
                raise ForbiddenError('Acesso restrito a administradores e gerentes')
        return self._guard(view, check)

    def self_or_admin(self, param):
        """The caller may only touch the user id in route param `param`, unless admin."""
        def decorator(view):
            def check(user, kwargs):
                if not user.is_admin and user.id != kwargs[param]:
                    raise ForbiddenError('Acesso negado a recurso de outro usuário')
            return self._guard(view, check)
        return decorator


def current_user():
    return g.current_user
