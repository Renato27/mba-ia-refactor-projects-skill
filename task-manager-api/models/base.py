from sqlalchemy import func, select

from constants import CONFLICT_MESSAGE, MAX_INT_PARAM
from database import commit_or_raise, db
from errors import NotFoundError


class Persistable:
    """Shared persistence helpers for the ORM models."""

    not_found_message = 'Registro não encontrado'

    @classmethod
    def find(cls, entity_id):
        if abs(entity_id) > MAX_INT_PARAM:  # no row can have such an id, and the driver rejects it
            return None
        return db.session.get(cls, entity_id)

    @classmethod
    def find_or_raise(cls, entity_id):
        entity = cls.find(entity_id)
        if not entity:
            raise NotFoundError(cls.not_found_message)
        return entity

    @classmethod
    def ordered_page(cls, stmt, limit=None, offset=None):
        """`stmt` ordered by id and cut to one page: the single place that defines list ordering."""
        return stmt.order_by(cls.id).limit(limit).offset(offset)

    @classmethod
    def list_all(cls, limit=None, offset=None):
        return db.session.scalars(cls.ordered_page(select(cls), limit, offset)).all()

    @classmethod
    def count(cls):
        return db.session.scalar(select(func.count()).select_from(cls))

    def to_dict_with_task_count(self, counts):
        return {**self.to_dict(), 'task_count': counts.get(self.id, 0)}

    def save(self, error_message, conflict_message=CONFLICT_MESSAGE):
        db.session.add(self)
        commit_or_raise(error_message, conflict_message)

    def delete(self, error_message):
        db.session.delete(self)
        commit_or_raise(error_message)
