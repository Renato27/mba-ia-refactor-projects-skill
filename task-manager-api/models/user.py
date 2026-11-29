import hashlib

from werkzeug.security import check_password_hash, generate_password_hash

from constants import (ADMIN_ROLE, DEFAULT_ROLE, MANAGER_ROLE, EMAIL_MAX_LENGTH, LEGACY_MIGRATION_BATCH, NAME_MAX_LENGTH,
                       PASSWORD_HASH_MAX_LENGTH, ROLE_MAX_LENGTH)
from database import commit_or_raise, db
from models.base import Persistable
from models.task import Task
from utils.dates import utcnow

# Hashes written by werkzeug start with one of these.
CURRENT_HASH_PREFIXES = ('scrypt:', 'pbkdf2:')
# Legacy unsalted MD5 digests are wrapped as `md5+<werkzeug hash of the md5 hex>`: the stored value is
# slow and salted, and the plain password is re-hashed natively on the next successful login.
WRAPPED_LEGACY_PREFIX = 'md5+'


def _md5_hex(password):
    return hashlib.md5(password.encode()).hexdigest()


class User(Persistable, db.Model):
    __tablename__ = 'users'
    not_found_message = 'Usuário não encontrado'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(NAME_MAX_LENGTH), nullable=False)
    email = db.Column(db.String(EMAIL_MAX_LENGTH), unique=True, nullable=False)
    password = db.Column(db.String(PASSWORD_HASH_MAX_LENGTH), nullable=False)
    role = db.Column(db.String(ROLE_MAX_LENGTH), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    @classmethod
    def find_by_email(cls, email):
        return db.session.scalars(db.select(cls).where(cls.email == email)).first()

    @classmethod
    def wrap_raw_legacy_hashes(cls):
        """Boot-time migration: no stored password stays a bare MD5 digest, even for users who never log in.

        Selects only the rows still to migrate, one batch at a time, so a boot with nothing to do reads nothing.
        """
        migrated = db.or_(*(cls.password.startswith(prefix)
                            for prefix in CURRENT_HASH_PREFIXES + (WRAPPED_LEGACY_PREFIX,)))
        while True:
            raw = db.session.scalars(
                db.select(cls).where(~migrated).order_by(cls.id).limit(LEGACY_MIGRATION_BATCH)).all()
            for user in raw:
                user.password = WRAPPED_LEGACY_PREFIX + generate_password_hash(user.password)
            if not raw:
                return
            commit_or_raise('Erro ao migrar hashes de senha')

    def is_admin(self):
        return self.role == ADMIN_ROLE

    def can_view_all(self):
        """Admins and managers read every task and the global listings."""
        return self.role in (ADMIN_ROLE, MANAGER_ROLE)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        if self.password.startswith(WRAPPED_LEGACY_PREFIX):
            return check_password_hash(self.password[len(WRAPPED_LEGACY_PREFIX):], _md5_hex(password))
        return check_password_hash(self.password, password)

    def upgrade_legacy_hash(self, password):
        """Re-hash a verified password stored in the wrapped legacy format. True when the row changed."""
        if not self.password.startswith(WRAPPED_LEGACY_PREFIX):
            return False
        self.set_password(password)
        return True

    def delete_with_tasks(self, error_message):
        """Delete the user and every task assigned to them in one transaction."""
        Task.delete_all_for_user(self.id)
        db.session.delete(self)
        commit_or_raise(error_message)
