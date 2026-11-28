from constants import DEFAULT_CATEGORY_COLOR
from database import db
from models.base import Persistable
from utils.dates import utcnow


class Category(Persistable, db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=DEFAULT_CATEGORY_COLOR)
    created_at = db.Column(db.DateTime, default=utcnow)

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
            'description': self.description,
            'color': self.color,
            'created_at': str(self.created_at),
        }
