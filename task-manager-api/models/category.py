from constants import DEFAULT_CATEGORY_COLOR
from database import db
from models.base import Persistable
from utils.dates import utcnow


class Category(Persistable, db.Model):
    __tablename__ = 'categories'
    not_found_message = 'Categoria não encontrada'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=DEFAULT_CATEGORY_COLOR)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'color': self.color,
            'created_at': str(self.created_at),
        }
