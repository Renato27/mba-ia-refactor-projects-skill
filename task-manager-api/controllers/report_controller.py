from datetime import timedelta

from constants import (HIGH_PRIORITY_MAX, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, STATUS_CANCELLED,
                       STATUS_DONE, STATUS_IN_PROGRESS, STATUS_PENDING, TASK_STATUSES)
from utils.dates import utcnow
from utils.helpers import calculate_percentage


class ReportController:
    def __init__(self, tasks, users, categories, paginator):
        self.tasks = tasks
        self.users = users
        self.categories = categories
        self.paginator = paginator

    def summary(self, args):
        now = utcnow()
        limit, offset = self.paginator.parse(args)
        return {
            'generated_at': str(now),
            'overview': {
                'total_tasks': self.tasks.count(),
                'total_users': self.users.count(),
                'total_categories': self.categories.count(),
            },
            'tasks_by_status': self._tasks_by_status(),
            'tasks_by_priority': self._tasks_by_priority(),
            'overdue': self._overdue(now, limit, offset),
            'recent_activity': self._recent_activity(now - timedelta(days=RECENT_ACTIVITY_DAYS)),
            'user_productivity': self._user_productivity(limit, offset),
        }

    def user_report(self, user_id):
        user = self.users.find_or_raise(user_id)
        by_status = self.tasks.count_by(self.tasks.status, user_id)
        total = sum(by_status.values())
        done = by_status.get(STATUS_DONE, 0)

        return {
            'user': {'id': user.id, 'name': user.name, 'email': user.email},
            'statistics': {
                'total_tasks': total,
                'done': done,
                'pending': by_status.get(STATUS_PENDING, 0),
                'in_progress': by_status.get(STATUS_IN_PROGRESS, 0),
                'cancelled': by_status.get(STATUS_CANCELLED, 0),
                'overdue': self.tasks.count_overdue(user_id),
                'high_priority': self.tasks.count_high_priority(user_id, HIGH_PRIORITY_MAX),
                'completion_rate': calculate_percentage(done, total),
            },
        }

    def _tasks_by_status(self):
        by_status = self.tasks.count_by(self.tasks.status)
        return {status: by_status.get(status, 0) for status in TASK_STATUSES}

    def _tasks_by_priority(self):
        by_priority = self.tasks.count_by(self.tasks.priority)
        return {label: by_priority.get(priority, 0) for priority, label in PRIORITY_LABELS.items()}

    def _overdue(self, now, limit, offset):
        return {
            'count': self.tasks.count_overdue(),
            'tasks': [{
                'id': task.id,
                'title': task.title,
                'due_date': str(task.due_date),
                'days_overdue': (now - task.due_date).days,
            } for task in self.tasks.overdue(limit, offset)],
        }

    def _recent_activity(self, since):
        return {
            'tasks_created_last_7_days': self.tasks.count_created_since(since),
            'tasks_completed_last_7_days': self.tasks.count_done_since(since),
        }

    def _user_productivity(self, limit, offset):
        totals_by_user = self.tasks.count_by(self.tasks.user_id)
        done_by_user = self.tasks.count_done_by_user()
        productivity = []
        for user in self.users.list_all(limit, offset):
            total = totals_by_user.get(user.id, 0)
            completed = done_by_user.get(user.id, 0)
            productivity.append({
                'user_id': user.id,
                'user_name': user.name,
                'total_tasks': total,
                'completed_tasks': completed,
                'completion_rate': calculate_percentage(completed, total),
            })
        return productivity
