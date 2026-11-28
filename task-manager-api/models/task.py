from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from constants import CLOSED_STATUSES, DEFAULT_PRIORITY, DEFAULT_STATUS, STATUS_DONE
from database import db
from models.base import Persistable
from utils.dates import utcnow
from utils.helpers import format_date


class Task(Persistable, db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    # ---- queries -------------------------------------------------------

    @classmethod
    def list_with_relations(cls, limit=None, offset=None):
        stmt = (select(cls).options(joinedload(cls.user), joinedload(cls.category))
                .order_by(cls.id).limit(limit).offset(offset))
        return db.session.scalars(stmt).unique().all()

    @classmethod
    def search(cls, text, status, priority, user_id, limit=None, offset=None):
        stmt = select(cls)
        if text:
            stmt = stmt.where(db.or_(cls.title.like(f'%{text}%'), cls.description.like(f'%{text}%')))
        if status:
            stmt = stmt.where(cls.status == status)
        if priority is not None:
            stmt = stmt.where(cls.priority == priority)
        if user_id is not None:
            stmt = stmt.where(cls.user_id == user_id)
        return db.session.scalars(stmt.order_by(cls.id).limit(limit).offset(offset)).all()

    @classmethod
    def for_user(cls, user_id):
        return db.session.scalars(select(cls).where(cls.user_id == user_id).order_by(cls.id)).all()

    @classmethod
    def count(cls):
        return db.session.scalar(select(func.count()).select_from(cls))

    @classmethod
    def count_by(cls, column):
        """Map of column value to task count (a single GROUP BY query)."""
        rows = db.session.execute(select(column, func.count()).group_by(column)).all()
        return dict(rows)

    @classmethod
    def count_done_by_user(cls):
        rows = db.session.execute(
            select(cls.user_id, func.count()).where(cls.status == STATUS_DONE).group_by(cls.user_id)).all()
        return dict(rows)

    @classmethod
    def overdue(cls):
        stmt = select(cls).where(cls.due_date < utcnow(), cls.status.notin_(CLOSED_STATUSES)).order_by(cls.id)
        return db.session.scalars(stmt).all()

    @classmethod
    def count_created_since(cls, moment):
        return db.session.scalar(select(func.count()).select_from(cls).where(cls.created_at >= moment))

    @classmethod
    def count_done_since(cls, moment):
        return db.session.scalar(
            select(func.count()).select_from(cls).where(cls.status == STATUS_DONE, cls.updated_at >= moment))

    # ---- rules and serialization ---------------------------------------

    def is_overdue(self):
        return bool(self.due_date and self.due_date < utcnow() and self.status not in CLOSED_STATUSES)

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
            data['overdue'] = self.is_overdue()
        return data

    def to_list_dict(self):
        data = self.to_dict(with_overdue=True)
        data['user_name'] = self.user.name if self.user else None
        data['category_name'] = self.category.name if self.category else None
        return data

    def to_user_task_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'created_at': str(self.created_at),
            'due_date': format_date(self.due_date),
            'overdue': self.is_overdue(),
        }
