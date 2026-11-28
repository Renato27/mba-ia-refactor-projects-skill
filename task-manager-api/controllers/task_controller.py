import logging

from constants import (DEFAULT_PRIORITY, DEFAULT_STATUS, STATUS_CANCELLED, STATUS_DONE,
                       STATUS_IN_PROGRESS, STATUS_PENDING)
from errors import NotFoundError, ValidationError
from utils.dates import utcnow
from utils.helpers import calculate_percentage
from utils.pagination import parse_pagination
from validators.common import require_payload
from validators.task_validator import (normalize_tags, parse_due_date, parse_optional_int,
                                       validate_priority, validate_status, validate_title)

log = logging.getLogger(__name__)


class TaskController:
    def __init__(self, tasks, users, categories):
        self.tasks = tasks
        self.users = users
        self.categories = categories

    def list(self, args):
        limit, offset = parse_pagination(args)
        return [task.to_list_dict() for task in self.tasks.list_with_relations(limit, offset)]

    def get(self, task_id):
        return self._find(task_id).to_dict(with_overdue=True)

    def create(self, data):
        require_payload(data)
        title = data.get('title')
        if not title:
            raise ValidationError('Título é obrigatório')
        validate_title(title)

        status = validate_status(data.get('status', DEFAULT_STATUS))
        priority = validate_priority(data.get('priority', DEFAULT_PRIORITY))
        user_id = data.get('user_id')
        category_id = data.get('category_id')
        self._ensure_user_exists(user_id)
        self._ensure_category_exists(category_id)

        task = self.tasks(title=title, description=data.get('description', ''), status=status,
                          priority=priority, user_id=user_id, category_id=category_id)
        due_date = data.get('due_date')
        if due_date:
            task.due_date = parse_due_date(due_date, 'Formato de data inválido. Use YYYY-MM-DD')
        if data.get('tags'):
            task.tags = normalize_tags(data['tags'])

        task.save('Erro ao criar task')
        log.info('Task criada: %s - %s', task.id, task.title)
        return task.to_dict()

    def update(self, task_id, data):
        task = self._find(task_id)
        require_payload(data)

        if 'title' in data:
            task.title = validate_title(data['title'])
        if 'description' in data:
            task.description = data['description']
        if 'status' in data:
            task.status = validate_status(data['status'])
        if 'priority' in data:
            task.priority = validate_priority(data['priority'])
        if 'user_id' in data:
            self._ensure_user_exists(data['user_id'])
            task.user_id = data['user_id']
        if 'category_id' in data:
            self._ensure_category_exists(data['category_id'])
            task.category_id = data['category_id']
        if 'due_date' in data:
            task.due_date = (parse_due_date(data['due_date'], 'Formato de data inválido')
                             if data['due_date'] else None)
        if 'tags' in data:
            task.tags = normalize_tags(data['tags'])
        task.updated_at = utcnow()

        task.save('Erro ao atualizar')
        log.info('Task atualizada: %s', task.id)
        return task.to_dict()

    def delete(self, task_id):
        self._find(task_id).delete('Erro ao deletar')
        log.info('Task deletada: %s', task_id)
        return {'message': 'Task deletada com sucesso'}

    def search(self, args):
        priority = parse_optional_int(args, 'priority', 'Prioridade inválida')
        user_id = parse_optional_int(args, 'user_id', 'Usuário inválido')
        limit, offset = parse_pagination(args)
        found = self.tasks.search(args.get('q', ''), args.get('status', ''), priority, user_id, limit, offset)
        return [task.to_dict() for task in found]

    def stats(self):
        total = self.tasks.count()
        by_status = self.tasks.count_by(self.tasks.status)
        done = by_status.get(STATUS_DONE, 0)
        return {
            'total': total,
            'pending': by_status.get(STATUS_PENDING, 0),
            'in_progress': by_status.get(STATUS_IN_PROGRESS, 0),
            'done': done,
            'cancelled': by_status.get(STATUS_CANCELLED, 0),
            'overdue': len(self.tasks.overdue()),
            'completion_rate': calculate_percentage(done, total),
        }

    def _find(self, task_id):
        task = self.tasks.find(task_id)
        if not task:
            raise NotFoundError('Task não encontrada')
        return task

    def _ensure_user_exists(self, user_id):
        if user_id and not self.users.find(user_id):
            raise NotFoundError('Usuário não encontrado')

    def _ensure_category_exists(self, category_id):
        if category_id and not self.categories.find(category_id):
            raise NotFoundError('Categoria não encontrada')
