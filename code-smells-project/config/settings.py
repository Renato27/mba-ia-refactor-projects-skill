import logging
import os
import secrets

log = logging.getLogger(__name__)


class Settings:
    def __init__(self, env=os.environ):
        self.port = int(env.get("PORT", 5000))
        self.host = env.get("HOST", "127.0.0.1")
        self.debug = env.get("APP_DEBUG", "false").lower() == "true"
        self.database_path = env.get("DATABASE_PATH", "loja.db")
        self.environment = env.get("APP_ENV", "producao")
        self.cors_origins = [o.strip() for o in env.get("CORS_ORIGINS", "*").split(",")]
        self.admin_token = env.get("ADMIN_TOKEN")  # None disables the admin endpoints
        self.secret_key = env.get("SECRET_KEY")
        if not self.secret_key:
            self.secret_key = secrets.token_hex(32)
            log.warning("SECRET_KEY not set; using a random per-process key")
