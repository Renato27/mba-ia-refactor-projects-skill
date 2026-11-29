import logging
import os
import secrets

from constants import (DEFAULT_APP_ENV, DEFAULT_DATABASE_URL, DEFAULT_HOST, DEFAULT_PAGE_SIZE, DEFAULT_PORT,
                       DEFAULT_TOKEN_TTL_SECONDS, MAX_CONTENT_LENGTH, MAX_PAGE_SIZE, MAX_PORT, PLACEHOLDER_SECRET, PRODUCTION_ENV)

log = logging.getLogger(__name__)


class Settings:
    """All runtime configuration, read once from environment variables."""

    def __init__(self, env=os.environ):
        self.app_env = env.get('APP_ENV', DEFAULT_APP_ENV).lower()
        self.port = self._integer(env, 'PORT', DEFAULT_PORT, maximum=MAX_PORT)
        self.host = env.get('HOST', DEFAULT_HOST)
        self.is_production = self.app_env == PRODUCTION_ENV
        self.debug = env.get('APP_DEBUG', 'false').lower() == 'true'
        self.database_uri = env.get('DATABASE_URL', DEFAULT_DATABASE_URL)
        # No cross-origin access unless CORS_ORIGINS lists the allowed origins.
        self.cors_origins = [o.strip() for o in env.get('CORS_ORIGINS', '').split(',') if o.strip()]
        self.default_page_size = self._integer(env, 'DEFAULT_PAGE_SIZE', DEFAULT_PAGE_SIZE)
        self.max_page_size = self._integer(env, 'MAX_PAGE_SIZE', MAX_PAGE_SIZE)
        if self.default_page_size > self.max_page_size:
            raise RuntimeError('DEFAULT_PAGE_SIZE não pode ser maior que MAX_PAGE_SIZE')
        self.max_content_length = self._integer(env, 'MAX_CONTENT_LENGTH', MAX_CONTENT_LENGTH)
        self.token_ttl = self._integer(env, 'TOKEN_TTL_SECONDS', DEFAULT_TOKEN_TTL_SECONDS)
        # Without ADMIN_TOKEN the admin-token credential is disabled (user tokens still work).
        self.admin_token = env.get('ADMIN_TOKEN') or None
        self.secret_key = env.get('SECRET_KEY')
        if self.is_production:
            self._require_real_secrets()
        if not self.secret_key:
            self.secret_key = secrets.token_hex(32)
            log.warning('SECRET_KEY not set; using a random per-process key')
        if not self.admin_token:
            log.warning('ADMIN_TOKEN not set; the admin token credential is disabled')

    @staticmethod
    def _integer(env, name, default, maximum=None):
        """Numeric setting: an integer of at least 1 (and at most `maximum`), else a clear boot error."""
        raw = env.get(name, default)
        try:
            value = int(raw)
        except (TypeError, ValueError):
            raise RuntimeError(f'{name} deve ser um número inteiro (valor recebido: {raw!r})')
        if value < 1 or (maximum is not None and value > maximum):
            limit = f'entre 1 e {maximum}' if maximum is not None else 'maior que zero'
            raise RuntimeError(f'{name} deve ser {limit} (valor recebido: {value})')
        return value

    def _require_real_secrets(self):
        """Production must sign tokens with one stable key shared by every worker, and never with the example values."""
        if not self.secret_key:
            raise RuntimeError('SECRET_KEY é obrigatória quando APP_ENV=production')
        if self.debug:
            raise RuntimeError('APP_DEBUG não pode ser true quando APP_ENV=production')
        if PLACEHOLDER_SECRET in (self.secret_key, self.admin_token):
            raise RuntimeError(f'SECRET_KEY e ADMIN_TOKEN não podem ser "{PLACEHOLDER_SECRET}" em produção')
