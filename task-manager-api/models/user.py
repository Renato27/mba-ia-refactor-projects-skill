import hashlib
import hmac

from werkzeug.security import check_password_hash, generate_password_hash

from constants import DEFAULT_ROLE
from database import commit_or_raise, db
from models.base import Persistable
from models.task import Task
from utils.dates import utcnow

# Hashes written by werkzeug start with one of these; anything else is the legacy unsalted MD5.
CURRENT_HASH_PREFIXES = ('scrypt:', 'pbkdf2:')


class User(Persistable, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    @classmethod
    def find_by_email(cls, email):
        return db.session.scalars(db.select(cls).where(cls.email == email)).first()

    @classmethod
    def list_all(cls, limit=None, offset=None):
        stmt = db.select(cls).order_by(cls.id).limit(limit).offset(offset)
        return db.session.scalars(stmt).all()

    @classmethod
    def count(cls):
        return db.session.scalar(db.select(db.func.count()).select_from(cls))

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

    def has_legacy_password(self):
        return not self.password.startswith(CURRENT_HASH_PREFIXES)

    def check_password(self, password):
        if self.has_legacy_password():
            legacy_hash = hashlib.md5(password.encode()).hexdigest()
            return hmac.compare_digest(self.password, legacy_hash)
        return check_password_hash(self.password, password)

    def delete_with_tasks(self, error_message):
        """Delete the user and every task assigned to them in one transaction."""
        for task in Task.for_user(self.id):
            db.session.delete(task)
        db.session.delete(self)
        commit_or_raise(error_message)
