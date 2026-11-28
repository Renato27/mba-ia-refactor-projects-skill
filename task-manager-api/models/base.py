from sqlalchemy import func, select

from database import commit_or_raise, db
from errors import NotFoundError


class Persistable:
    """Shared persistence helpers for the ORM models."""

    not_found_message = 'Registro não encontrado'

    @classmethod
    def find(cls, entity_id):
        return db.session.get(cls, entity_id)

    @classmethod
    def find_or_raise(cls, entity_id):
        entity = cls.find(entity_id)
        if not entity:
            raise NotFoundError(cls.not_found_message)
        return entity

    @classmethod
    def list_all(cls, limit=None, offset=None):
        return db.session.scalars(select(cls).order_by(cls.id).limit(limit).offset(offset)).all()

    @classmethod
    def count(cls):
        return db.session.scalar(select(func.count()).select_from(cls))

    def save(self, error_message):
        db.session.add(self)
        commit_or_raise(error_message)

    def delete(self, error_message):
        db.session.delete(self)
        commit_or_raise(error_message)
