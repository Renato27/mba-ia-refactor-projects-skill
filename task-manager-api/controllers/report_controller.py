from datetime import timedelta

from constants import HIGH_PRIORITY_MAX, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, STATUS_DONE
from utils.dates import utcnow
from utils.helpers import calculate_percentage


class ReportController:
    def __init__(self, task_model, user_model, category_model, paginator):
        self.task_model = task_model
        self.user_model = user_model
        self.category_model = category_model
        self.paginator = paginator

    def summary(self, args):
        now = utcnow()
        limit, offset = self.paginator.parse(args)
        return {
            'generated_at': str(now),
            'overview': {
                'total_tasks': self.task_model.count(),
                'total_users': self.user_model.count(),
                'total_categories': self.category_model.count(),
            },
            'tasks_by_status': self.task_model.status_counts(),
            'tasks_by_priority': self._tasks_by_priority(),
            'overdue': self._overdue(now, limit, offset),
            'recent_activity': self._recent_activity(now - timedelta(days=RECENT_ACTIVITY_DAYS)),
            'user_productivity': self._user_productivity(limit, offset),
        }

    def user_report(self, user_id):
        user = self.user_model.find_or_raise(user_id)
        by_status = self.task_model.status_counts(user_id)
        total = sum(by_status.values())

        return {
            'user': {'id': user.id, 'name': user.name, 'email': user.email},
            'statistics': {
                'total_tasks': total,
                **by_status,
                'overdue': self.task_model.count_overdue(user_id),
                'high_priority': self.task_model.count_high_priority(user_id, HIGH_PRIORITY_MAX),
                'completion_rate': calculate_percentage(by_status[STATUS_DONE], total),
            },
        }

    def _tasks_by_priority(self):
        by_priority = self.task_model.count_by(self.task_model.priority)
        return {label: by_priority.get(priority, 0) for priority, label in PRIORITY_LABELS.items()}

    def _overdue(self, now, limit, offset):
        return {
            'count': self.task_model.count_overdue(),
            'tasks': [{
                'id': task.id,
                'title': task.title,
                'due_date': str(task.due_date),
                'days_overdue': task.days_overdue(now),
            } for task in self.task_model.overdue(limit, offset)],
        }

    def _recent_activity(self, since):
        return {
            f'tasks_created_last_{RECENT_ACTIVITY_DAYS}_days': self.task_model.count_created_since(since),
            f'tasks_completed_last_{RECENT_ACTIVITY_DAYS}_days': self.task_model.count_done_since(since),
        }

    def _user_productivity(self, limit, offset):
        totals_by_user = self.task_model.count_by(self.task_model.user_id)
        done_by_user = self.task_model.count_done_by_user()
        productivity = []
        for user in self.user_model.list_all(limit, offset):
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
