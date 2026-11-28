import logging
import os
import secrets

log = logging.getLogger(__name__)


class Settings:
    """All runtime configuration, read once from environment variables."""

    def __init__(self, env=os.environ):
        self.port = int(env.get('PORT', 5000))
        self.host = env.get('HOST', '127.0.0.1')
        self.debug = env.get('APP_DEBUG', 'false').lower() == 'true'
        self.database_uri = env.get('DATABASE_URL', 'sqlite:///tasks.db')
        self.cors_origins = [o.strip() for o in env.get('CORS_ORIGINS', '*').split(',') if o.strip()]
        # Without ADMIN_TOKEN the guarded admin/destructive endpoints stay disabled.
        self.admin_token = env.get('ADMIN_TOKEN') or None
        self.secret_key = env.get('SECRET_KEY')
        if not self.secret_key:
            self.secret_key = secrets.token_hex(32)
            log.warning('SECRET_KEY not set; using a random per-process key')
        if not self.admin_token:
            log.warning('ADMIN_TOKEN not set; admin/destructive endpoints are disabled')
