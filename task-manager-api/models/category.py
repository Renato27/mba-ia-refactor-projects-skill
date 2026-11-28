from constants import (CATEGORY_COLOR_MAX_LENGTH, CATEGORY_DESCRIPTION_MAX_LENGTH, DEFAULT_CATEGORY_COLOR,
                       NAME_MAX_LENGTH)
from database import db
from models.base import Persistable
from utils.dates import utcnow


class Category(Persistable, db.Model):
    __tablename__ = 'categories'
    not_found_message = 'Categoria não encontrada'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(NAME_MAX_LENGTH), nullable=False)
    description = db.Column(db.String(CATEGORY_DESCRIPTION_MAX_LENGTH), nullable=True)
    color = db.Column(db.String(CATEGORY_COLOR_MAX_LENGTH), default=DEFAULT_CATEGORY_COLOR)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'color': self.color,
            'created_at': str(self.created_at),
        }
