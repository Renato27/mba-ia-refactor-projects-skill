from sqlalchemy import func, select
from sqlalchemy.ext.hybrid import hybrid_method
from sqlalchemy.orm import joinedload

from constants import (CLOSED_STATUSES, CONFLICT_MESSAGE, DEFAULT_PRIORITY, DEFAULT_STATUS, STATUS_DONE, STATUS_MAX_LENGTH,
                       TAGS_MAX_LENGTH, TASK_STATUSES, TITLE_MAX_LENGTH)
from database import db
from models.base import Persistable
from utils.dates import utcnow
from utils.helpers import format_date


# Fields of the per-user task listing: a subset of `Task.to_dict(with_overdue=True)`.
USER_TASK_FIELDS = ('id', 'title', 'description', 'status', 'priority', 'created_at', 'due_date', 'overdue')


class Task(Persistable, db.Model):
    __tablename__ = 'tasks'
    not_found_message = 'Task não encontrada'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(TITLE_MAX_LENGTH), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(STATUS_MAX_LENGTH), default=DEFAULT_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(TAGS_MAX_LENGTH), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    # ---- queries -------------------------------------------------------

    @classmethod
    def visible_to(cls, stmt, viewer_id):
        """Restrict `stmt` to what an ordinary user sees: own tasks and tasks without an owner (None: no limit)."""
        if viewer_id is None:
            return stmt
        return stmt.where(db.or_(cls.user_id == viewer_id, cls.user_id.is_(None)))

    def is_visible_to(self, viewer_id):
        """Python form of `visible_to` for one loaded task (viewer_id None: no limit)."""
        return viewer_id is None or self.user_id in (None, viewer_id)

    @classmethod
    def count_visible_to(cls, viewer_id):
        return db.session.scalar(cls.visible_to(select(func.count()).select_from(cls), viewer_id))

    @classmethod
    def list_with_relations(cls, limit=None, offset=None, viewer_id=None):
        stmt = cls.visible_to(select(cls).options(joinedload(cls.user), joinedload(cls.category)), viewer_id)
        return db.session.scalars(cls.ordered_page(stmt, limit, offset)).unique().all()

    @classmethod
    def search(cls, text, status, priority, user_id, limit=None, offset=None, viewer_id=None):
        stmt = cls.visible_to(select(cls), viewer_id)
        if text:
            stmt = stmt.where(db.or_(cls.title.like(f'%{text}%'), cls.description.like(f'%{text}%')))
        if status:
            stmt = stmt.where(cls.status == status)
        if priority is not None:
            stmt = stmt.where(cls.priority == priority)
        if user_id is not None:
            stmt = stmt.where(cls.user_id == user_id)
        return db.session.scalars(cls.ordered_page(stmt, limit, offset)).all()

    @classmethod
    def for_user(cls, user_id, limit, offset):
        stmt = select(cls).where(cls.user_id == user_id)
        return db.session.scalars(cls.ordered_page(stmt, limit, offset)).all()

    @classmethod
    def count_by(cls, column, user_id=None, viewer_id=None, status=None):
        """Map of column value to task count (a single GROUP BY query), optionally for one user, viewer or status."""
        stmt = cls.visible_to(select(column, func.count()).group_by(column), viewer_id)
        if status is not None:
            stmt = stmt.where(cls.status == status)
        if user_id is not None:
            stmt = stmt.where(cls.user_id == user_id)
        return dict(db.session.execute(stmt).all())

    @classmethod
    def count_by_user(cls):
        return cls.count_by(cls.user_id)

    @classmethod
    def count_by_category(cls):
        return cls.count_by(cls.category_id)

    @classmethod
    def count_by_priority(cls):
        return cls.count_by(cls.priority)

    @classmethod
    def status_counts(cls, user_id=None, viewer_id=None):
        """Task count for every known status (zero when absent), optionally for one user or one viewer."""
        counts = cls.count_by(cls.status, user_id, viewer_id)
        return {status: counts.get(status, 0) for status in TASK_STATUSES}

    @classmethod
    def count_high_priority(cls, user_id, max_priority):
        return db.session.scalar(
            select(func.count()).select_from(cls).where(cls.user_id == user_id, cls.priority <= max_priority))

    @classmethod
    def delete_all_for_user(cls, user_id):
        db.session.execute(db.delete(cls).where(cls.user_id == user_id))

    @classmethod
    def count_done_by_user(cls):
        return cls.count_by(cls.user_id, status=STATUS_DONE)

    @classmethod
    def _overdue_clause(cls):
        return cls.is_overdue(utcnow())

    @classmethod
    def overdue(cls, limit, offset):
        stmt = select(cls).where(cls._overdue_clause())
        return db.session.scalars(cls.ordered_page(stmt, limit, offset)).all()

    @classmethod
    def count_overdue(cls, user_id=None, viewer_id=None):
        stmt = cls.visible_to(select(func.count()).select_from(cls).where(cls._overdue_clause()), viewer_id)
        if user_id is not None:
            stmt = stmt.where(cls.user_id == user_id)
        return db.session.scalar(stmt)

    @classmethod
    def count_created_since(cls, moment):
        return db.session.scalar(select(func.count()).select_from(cls).where(cls.created_at >= moment))

    @classmethod
    def count_done_since(cls, moment):
        return db.session.scalar(
            select(func.count()).select_from(cls).where(cls.status == STATUS_DONE, cls.updated_at >= moment))

    # ---- rules and serialization ---------------------------------------

    # The one overdue rule: due date passed and the task is not closed. SQLAlchemy's hybrid_method
    # evaluates it on an instance (below) and, via `.expression`, inside queries.
    @hybrid_method
    def is_overdue(self, now):
        return bool(self.due_date and self.due_date < now and self.status not in CLOSED_STATUSES)

    @is_overdue.expression
    def is_overdue(cls, now):
        return db.and_(cls.due_date < now, cls.status.notin_(CLOSED_STATUSES))

    def days_overdue(self, now):
        return (now - self.due_date).days

    def save(self, error_message, conflict_message=CONFLICT_MESSAGE):
        if self.id is not None:  # every save of an existing task bumps updated_at
            self.updated_at = utcnow()
        super().save(error_message, conflict_message)

    def to_dict(self, with_overdue=False):
        data = {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': format_date(self.due_date),
            'tags': self.tags.split(',') if self.tags else [],
        }
        if with_overdue:
            data['overdue'] = self.is_overdue(utcnow())
        return data

    def to_list_dict(self):
        data = self.to_dict(with_overdue=True)
        data['user_name'] = self.user.name if self.user else None
        data['category_name'] = self.category.name if self.category else None
        return data

    def to_user_task_dict(self):
        data = self.to_dict(with_overdue=True)
        return {field: data[field] for field in USER_TASK_FIELDS}
