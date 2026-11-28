from constants import DEFAULT_CATEGORY_COLOR
from errors import NotFoundError, ValidationError
from utils.pagination import parse_pagination
from validators.common import require_payload


class CategoryController:
    def __init__(self, categories, tasks):
        self.categories = categories
        self.tasks = tasks

    def list(self, args):
        limit, offset = parse_pagination(args)
        task_counts = self.tasks.count_by(self.tasks.category_id)
        return [{**category.to_dict(), 'task_count': task_counts.get(category.id, 0)}
                for category in self.categories.list_all(limit, offset)]

    def create(self, data):
        require_payload(data)
        name = data.get('name')
        if not name:
            raise ValidationError('Nome é obrigatório')

        category = self.categories(name=name, description=data.get('description', ''),
                                   color=data.get('color', DEFAULT_CATEGORY_COLOR))
        category.save('Erro ao criar categoria')
        return category.to_dict()

    def update(self, category_id, data):
        category = self._find(category_id)
        if not isinstance(data, dict):
            raise ValidationError('Dados inválidos')

        for field in ('name', 'description', 'color'):
            if field in data:
                setattr(category, field, data[field])

        category.save('Erro ao atualizar')
        return category.to_dict()

    def delete(self, category_id):
        self._find(category_id).delete('Erro ao deletar')
        return {'message': 'Categoria deletada'}

    def _find(self, category_id):
        category = self.categories.find(category_id)
        if not category:
            raise NotFoundError('Categoria não encontrada')
        return category
