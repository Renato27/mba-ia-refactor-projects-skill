from database import commit_or_raise, db


class Persistable:
    """Shared persistence helpers for the ORM models."""

    @classmethod
    def find(cls, entity_id):
        return db.session.get(cls, entity_id)

    def save(self, error_message):
        db.session.add(self)
        commit_or_raise(error_message)

    def delete(self, error_message):
        db.session.delete(self)
        commit_or_raise(error_message)
