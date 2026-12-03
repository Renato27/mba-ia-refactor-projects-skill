import logging

from constants import (DEFAULT_PRIORITY, DEFAULT_STATUS, DELETE_ERROR_MESSAGE, STATUS_DONE, TASK_FORBIDDEN_MESSAGE,
                       UPDATE_ERROR_MESSAGE)
from errors import ForbiddenError, ValidationError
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

    def list(self, args, actor):
        limit, offset = self.paginator.parse(args)
        found = self.task_model.list_with_relations(limit, offset, self._viewer_id(actor))
        return [task.to_list_dict() for task in found]

    def get(self, task_id, actor):
        task = self.task_model.find_or_raise(task_id)
        if not task.is_visible_to(self._viewer_id(actor)):
            raise ForbiddenError(TASK_FORBIDDEN_MESSAGE)
        return task.to_dict(with_overdue=True)

    def create(self, data, actor):
        require_payload(data)
        title = data.get('title')
        if not title:
            raise ValidationError('Título é obrigatório')
        validate_title(title)

        status = validate_status(data.get('status', DEFAULT_STATUS))
        priority = validate_priority(data.get('priority', DEFAULT_PRIORITY))
        user_id = self._existing_id(self.user_model, data.get('user_id'))
        if user_id is None and not actor.is_admin:
            user_id = actor.id  # an ordinary user's task never ends up without an owner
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

        changes = {}
        if 'title' in data:
            changes['title'] = validate_title(data['title'])
        if 'description' in data:
            changes['description'] = validate_description(data['description'])
        if 'status' in data:
            changes['status'] = validate_status(data['status'])
        if 'priority' in data:
            changes['priority'] = validate_priority(data['priority'])
        if 'user_id' in data:
            user_id = self._existing_id(self.user_model, data['user_id'])
            self._authorize_assignee(user_id, actor)
            changes['user_id'] = user_id
        if 'category_id' in data:
            changes['category_id'] = self._existing_id(self.category_model, data['category_id'])
        if 'due_date' in data:
            changes['due_date'] = (parse_due_date(data['due_date'], 'Formato de data inválido')
                                   if data['due_date'] else None)
        if 'tags' in data:
            changes['tags'] = normalize_tags(data['tags'])

        task.apply(changes)
        task.save(UPDATE_ERROR_MESSAGE)
        log.info('Task atualizada: %s', task.id)
        return task.to_dict()

    def delete(self, task_id, actor):
        task = self.task_model.find_or_raise(task_id)
        self._authorize_owner(task, actor)
        task.delete(DELETE_ERROR_MESSAGE)
        log.info('Task deletada: %s', task_id)
        return {'message': 'Task deletada com sucesso'}

    def search(self, args, actor):
        priority = parse_optional_int(args, 'priority', 'Prioridade inválida')
        user_id = parse_optional_int(args, 'user_id', 'Usuário inválido')
        limit, offset = self.paginator.parse(args)
        found = self.task_model.search(args.get('q', ''), args.get('status', ''), priority, user_id, limit, offset,
                                       self._viewer_id(actor))
        return [task.to_dict() for task in found]

    def stats(self, actor):
        viewer_id = self._viewer_id(actor)
        total = self.task_model.count_visible_to(viewer_id)
        by_status = self.task_model.status_counts(viewer_id=viewer_id)
        return {
            'total': total,
            **by_status,
            'overdue': self.task_model.count_overdue(viewer_id=viewer_id),
            'completion_rate': calculate_percentage(by_status[STATUS_DONE], total),
        }

    @staticmethod
    def _viewer_id(actor):
        """None means "sees every task" (admin, manager); otherwise the user whose tasks are visible."""
        return None if actor.can_view_all else actor.id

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
            raise ForbiddenError(TASK_FORBIDDEN_MESSAGE)

    @staticmethod
    def _authorize_assignee(user_id, actor):
        if not actor.is_admin and user_id != actor.id:
            raise ForbiddenError('Acesso negado: só é possível atribuir tasks a si mesmo')
