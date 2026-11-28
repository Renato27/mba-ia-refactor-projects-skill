import logging
import os
import secrets

from constants import (DEFAULT_DATABASE_PATH, DEFAULT_ENVIRONMENT, DEFAULT_HOST, DEFAULT_PAGE_SIZE, DEFAULT_PORT,
                       DEFAULT_TOKEN_TTL_SECONDS, MAX_PAGE_SIZE, MAX_REQUEST_BYTES, PRODUCTION_ENVIRONMENTS,
                       SECRET_KEY_BYTES)

log = logging.getLogger(__name__)

# email -> (env var, demo password). Demo passwords are used only when APP_ENV is not production.
SEED_PASSWORDS = {
    "admin@loja.com": ("SEED_ADMIN_PASSWORD", "admin123"),
    "joao@email.com": ("SEED_JOAO_PASSWORD", "123456"),
    "maria@email.com": ("SEED_MARIA_PASSWORD", "senha123"),
}


class Settings:
    def __init__(self, env=os.environ):
        self.port = int(env.get("PORT", DEFAULT_PORT))
        self.host = env.get("HOST", DEFAULT_HOST)
        self.debug = env.get("APP_DEBUG", "false").lower() == "true"
        self.database_path = env.get("DATABASE_PATH", DEFAULT_DATABASE_PATH)
        self.environment = env.get("APP_ENV", DEFAULT_ENVIRONMENT)
        self.is_production = self.environment.lower() in PRODUCTION_ENVIRONMENTS
        # No cross-origin access unless origins are listed explicitly.
        self.cors_origins = [o.strip() for o in env.get("CORS_ORIGINS", "").split(",") if o.strip()]
        self.max_request_bytes = int(env.get("MAX_REQUEST_BYTES", MAX_REQUEST_BYTES))
        self.admin_token = env.get("ADMIN_TOKEN")  # None disables the admin token
        self.token_ttl = int(env.get("TOKEN_TTL_SECONDS", DEFAULT_TOKEN_TTL_SECONDS))
        self.page_size = int(env.get("DEFAULT_PAGE_SIZE", DEFAULT_PAGE_SIZE))
        self.max_page_size = int(env.get("MAX_PAGE_SIZE", MAX_PAGE_SIZE))
        self.secret_key = env.get("SECRET_KEY")
        if not self.secret_key:
            self.secret_key = secrets.token_hex(SECRET_KEY_BYTES)
            log.warning("SECRET_KEY not set; using a random per-process key (user tokens expire on restart)")
        self.seed_passwords = {}
        for email, (var, fallback) in SEED_PASSWORDS.items():
            value = env.get(var)
            if value:
                self.seed_passwords[email] = value
            elif self.is_production:
                log.warning("%s not set in production; seed user %s is not created", var, email)
            else:
                log.warning("%s not set; seeding %s with the demo password (non-production only)", var, email)
                self.seed_passwords[email] = fallback
