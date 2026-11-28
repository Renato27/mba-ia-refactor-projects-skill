from constants import DEFAULT_CATEGORY_COLOR, DELETE_ERROR_MESSAGE, NAME_REQUIRED_MESSAGE, UPDATE_ERROR_MESSAGE
from errors import ValidationError
from validators.category_validator import validate_category_color, validate_category_description
from validators.common import require_object, require_payload, validate_name


class CategoryController:
    def __init__(self, category_model, task_model, paginator):
        self.category_model = category_model
        self.task_model = task_model
        self.paginator = paginator

    def list(self, args):
        limit, offset = self.paginator.parse(args)
        task_counts = self.task_model.count_by(self.task_model.category_id)
        return [{**category.to_dict(), 'task_count': task_counts.get(category.id, 0)}
                for category in self.category_model.list_all(limit, offset)]

    def create(self, data):
        require_payload(data)
        name = data.get('name')
        if not name:
            raise ValidationError(NAME_REQUIRED_MESSAGE)

        category = self.category_model(
            name=validate_name(name),
            description=validate_category_description(data.get('description', '')),
            color=validate_category_color(data.get('color', DEFAULT_CATEGORY_COLOR)))
        category.save('Erro ao criar categoria')
        return category.to_dict()

    def update(self, category_id, data):
        category = self.category_model.find_or_raise(category_id)
        require_object(data)

        validators = {'name': validate_name, 'description': validate_category_description,
                      'color': validate_category_color}
        for field, validate in validators.items():
            if field in data:
                setattr(category, field, validate(data[field]))

        category.save(UPDATE_ERROR_MESSAGE)
        return category.to_dict()

    def delete(self, category_id):
        self.category_model.find_or_raise(category_id).delete(DELETE_ERROR_MESSAGE)
        return {'message': 'Categoria deletada'}
