from collections import Counter
from datetime import timedelta

from constants import (HIGH_PRIORITY_MAX, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, STATUS_CANCELLED,
                       STATUS_DONE, STATUS_IN_PROGRESS, STATUS_PENDING, TASK_STATUSES)
from errors import NotFoundError
from utils.dates import utcnow
from utils.helpers import calculate_percentage


class ReportController:
    def __init__(self, tasks, users, categories):
        self.tasks = tasks
        self.users = users
        self.categories = categories

    def summary(self):
        now = utcnow()
        since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
        by_status = self.tasks.count_by(self.tasks.status)
        by_priority = self.tasks.count_by(self.tasks.priority)
        overdue = self.tasks.overdue()
        totals_by_user = self.tasks.count_by(self.tasks.user_id)
        done_by_user = self.tasks.count_done_by_user()

        user_productivity = []
        for user in self.users.list_all():
            total = totals_by_user.get(user.id, 0)
            completed = done_by_user.get(user.id, 0)
            user_productivity.append({
                'user_id': user.id,
                'user_name': user.name,
                'total_tasks': total,
                'completed_tasks': completed,
                'completion_rate': calculate_percentage(completed, total),
            })

        return {
            'generated_at': str(now),
            'overview': {
                'total_tasks': self.tasks.count(),
                'total_users': self.users.count(),
                'total_categories': self.categories.count(),
            },
            'tasks_by_status': {status: by_status.get(status, 0) for status in TASK_STATUSES},
            'tasks_by_priority': {label: by_priority.get(priority, 0)
                                  for priority, label in PRIORITY_LABELS.items()},
            'overdue': {
                'count': len(overdue),
                'tasks': [{
                    'id': task.id,
                    'title': task.title,
                    'due_date': str(task.due_date),
                    'days_overdue': (now - task.due_date).days,
                } for task in overdue],
            },
            'recent_activity': {
                'tasks_created_last_7_days': self.tasks.count_created_since(since),
                'tasks_completed_last_7_days': self.tasks.count_done_since(since),
            },
            'user_productivity': user_productivity,
        }

    def user_report(self, user_id):
        user = self.users.find(user_id)
        if not user:
            raise NotFoundError('Usuário não encontrado')

        tasks = self.tasks.for_user(user_id)
        total = len(tasks)
        by_status = Counter(task.status for task in tasks)
        done = by_status[STATUS_DONE]

        return {
            'user': {'id': user.id, 'name': user.name, 'email': user.email},
            'statistics': {
                'total_tasks': total,
                'done': done,
                'pending': by_status[STATUS_PENDING],
                'in_progress': by_status[STATUS_IN_PROGRESS],
                'cancelled': by_status[STATUS_CANCELLED],
                'overdue': sum(1 for task in tasks if task.is_overdue()),
                'high_priority': sum(1 for task in tasks if task.priority <= HIGH_PRIORITY_MAX),
                'completion_rate': calculate_percentage(done, total),
            },
        }
