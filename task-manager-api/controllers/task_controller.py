import logging

from constants import DEFAULT_PRIORITY, DEFAULT_STATUS, DELETE_ERROR_MESSAGE, STATUS_DONE, UPDATE_ERROR_MESSAGE
from errors import ForbiddenError, ValidationError
from utils.dates import utcnow
from utils.helpers import calculate_percentage
from validators.common import coerce_id, require_payload
from validators.task_validator import (normalize_tags, parse_due_date, parse_optional_int,
                                       validate_description, validate_priority, validate_status,
                                       validate_title)

log = logging.getLogger(__name__)


class TaskController:
    def __init__(self, task_model, user_model, category_model, paginator):
        self.task_model = task_model
        self.user_model = user_model
        self.category_model = category_model
        self.paginator = paginator

    def list(self, args):
        limit, offset = self.paginator.parse(args)
        return [task.to_list_dict() for task in self.task_model.list_with_relations(limit, offset)]

    def get(self, task_id):
        return self.task_model.find_or_raise(task_id).to_dict(with_overdue=True)

    def create(self, data, actor):
        require_payload(data)
        title = data.get('title')
        if not title:
            raise ValidationError('Título é obrigatório')
        validate_title(title)

        status = validate_status(data.get('status', DEFAULT_STATUS))
        priority = validate_priority(data.get('priority', DEFAULT_PRIORITY))
        user_id = self._existing_id(self.user_model, data.get('user_id'))
        category_id = self._existing_id(self.category_model, data.get('category_id'))
        self._authorize_assignee(user_id, actor)

        task = self.task_model(title=title, description=validate_description(data.get('description', '')),
                               status=status, priority=priority, user_id=user_id, category_id=category_id)
        due_date = data.get('due_date')
        if due_date:
            task.due_date = parse_due_date(due_date, 'Formato de data inválido. Use YYYY-MM-DD')
        if data.get('tags'):
            task.tags = normalize_tags(data['tags'])

        task.save('Erro ao criar task')
        log.info('Task criada: %s - %s', task.id, task.title)
        return task.to_dict()

    def update(self, task_id, data, actor):
        task = self.task_model.find_or_raise(task_id)
        self._authorize_owner(task, actor)
        require_payload(data)

        if 'title' in data:
            task.title = validate_title(data['title'])
        if 'description' in data:
            task.description = validate_description(data['description'])
        if 'status' in data:
            task.status = validate_status(data['status'])
        if 'priority' in data:
            task.priority = validate_priority(data['priority'])
        if 'user_id' in data:
            user_id = self._existing_id(self.user_model, data['user_id'])
            self._authorize_assignee(user_id, actor)
            task.user_id = user_id
        if 'category_id' in data:
            task.category_id = self._existing_id(self.category_model, data['category_id'])
        if 'due_date' in data:
            task.due_date = (parse_due_date(data['due_date'], 'Formato de data inválido')
                             if data['due_date'] else None)
        if 'tags' in data:
            task.tags = normalize_tags(data['tags'])
        task.updated_at = utcnow()  # the only place that bumps it: every task update goes through here

        task.save(UPDATE_ERROR_MESSAGE)
        log.info('Task atualizada: %s', task.id)
        return task.to_dict()

    def delete(self, task_id, actor):
        task = self.task_model.find_or_raise(task_id)
        self._authorize_owner(task, actor)
        task.delete(DELETE_ERROR_MESSAGE)
        log.info('Task deletada: %s', task_id)
        return {'message': 'Task deletada com sucesso'}

    def search(self, args):
        priority = parse_optional_int(args, 'priority', 'Prioridade inválida')
        user_id = parse_optional_int(args, 'user_id', 'Usuário inválido')
        limit, offset = self.paginator.parse(args)
        found = self.task_model.search(args.get('q', ''), args.get('status', ''), priority, user_id, limit, offset)
        return [task.to_dict() for task in found]

    def stats(self):
        total = self.task_model.count()
        by_status = self.task_model.status_counts()
        return {
            'total': total,
            **by_status,
            'overdue': self.task_model.count_overdue(),
            'completion_rate': calculate_percentage(by_status[STATUS_DONE], total),
        }

    @staticmethod
    def _existing_id(model, value):
        """None means "not set"; anything else must be the id of an existing `model` row."""
        if value is None:
            return None
        entity_id = coerce_id(value, model.not_found_message)
        model.find_or_raise(entity_id)
        return entity_id

    @staticmethod
    def _authorize_owner(task, actor):
        if not actor.is_admin and task.user_id != actor.id:
            raise ForbiddenError('Acesso negado a task de outro usuário')

    @staticmethod
    def _authorize_assignee(user_id, actor):
        if not actor.is_admin and user_id is not None and user_id != actor.id:
            raise ForbiddenError('Acesso negado: só é possível atribuir tasks a si mesmo')
