from constants import DEFAULT_CATEGORY_COLOR
from errors import ValidationError
from validators.category_validator import (validate_category_color, validate_category_description,
                                           validate_category_name)
from validators.common import require_payload


class CategoryController:
    def __init__(self, categories, tasks, paginator):
        self.categories = categories
        self.tasks = tasks
        self.paginator = paginator

    def list(self, args):
        limit, offset = self.paginator.parse(args)
        task_counts = self.tasks.count_by(self.tasks.category_id)
        return [{**category.to_dict(), 'task_count': task_counts.get(category.id, 0)}
                for category in self.categories.list_all(limit, offset)]

    def create(self, data):
        require_payload(data)
        name = data.get('name')
        if not name:
            raise ValidationError('Nome é obrigatório')

        category = self.categories(
            name=validate_category_name(name),
            description=validate_category_description(data.get('description', '')),
            color=validate_category_color(data.get('color', DEFAULT_CATEGORY_COLOR)))
        category.save('Erro ao criar categoria')
        return category.to_dict()

    def update(self, category_id, data):
        category = self.categories.find_or_raise(category_id)
        if not isinstance(data, dict):
            raise ValidationError('Dados inválidos')

        validators = {'name': validate_category_name, 'description': validate_category_description,
                      'color': validate_category_color}
        for field, validate in validators.items():
            if field in data:
                setattr(category, field, validate(data[field]))

        category.save('Erro ao atualizar')
        return category.to_dict()

    def delete(self, category_id):
        self.categories.find_or_raise(category_id).delete('Erro ao deletar')
        return {'message': 'Categoria deletada'}
