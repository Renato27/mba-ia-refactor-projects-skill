import logging

from constants import DEFAULT_ROLE, DELETE_ERROR_MESSAGE, NAME_REQUIRED_MESSAGE, PASSWORD_MIN_LENGTH, UPDATE_ERROR_MESSAGE
from errors import ConflictError, ForbiddenError, UnauthorizedError, ValidationError
from validators.common import require_payload, validate_name
from validators.user_validator import validate_active, validate_password, validate_role, validate_user_email

log = logging.getLogger(__name__)

EMAIL_TAKEN_MESSAGE = 'Email já cadastrado'


class UserController:
    def __init__(self, user_model, task_model, token_signer, paginator):
        self.user_model = user_model
        self.task_model = task_model
        self.token_signer = token_signer
        self.paginator = paginator

    def list(self, args):
        limit, offset = self.paginator.parse(args)
        task_counts = self.task_model.count_by_user()
        return [user.to_dict_with_task_count(task_counts)
                for user in self.user_model.list_all(limit, offset)]

    def get(self, user_id, args):
        user = self.user_model.find_or_raise(user_id)
        limit, offset = self.paginator.parse(args)
        return {**user.to_dict(),
                'tasks': [task.to_dict() for task in self.task_model.for_user(user_id, limit, offset)]}

    def create(self, data, actor):
        require_payload(data)
        name = data.get('name')
        email = data.get('email')
        password = data.get('password')
        role = data.get('role', DEFAULT_ROLE)

        if not name:
            raise ValidationError(NAME_REQUIRED_MESSAGE)
        if not email:
            raise ValidationError('Email é obrigatório')
        if not password:
            raise ValidationError('Senha é obrigatória')
        validate_name(name)
        validate_user_email(email)
        validate_password(password, f'Senha deve ter no mínimo {PASSWORD_MIN_LENGTH} caracteres')
        self._ensure_email_free(email)
        validate_role(role)
        if role != DEFAULT_ROLE and not (actor and actor.is_admin):
            raise ForbiddenError('Somente administradores podem definir um role diferente de user')

        user = self.user_model(name=name, email=email, role=role)
        user.set_password(password)
        user.save('Erro ao criar usuário', EMAIL_TAKEN_MESSAGE)  # the unique index settles concurrent sign-ups
        log.info('Usuário criado: %s - %s', user.id, user.name)
        return user.to_dict()

    def update(self, user_id, data):
        user = self.user_model.find_or_raise(user_id)
        require_payload(data)

        if 'name' in data:
            user.name = validate_name(data['name'])
        if 'email' in data:
            validate_user_email(data['email'])
            self._ensure_email_free(data['email'], except_id=user_id)
            user.email = data['email']
        if 'password' in data:
            validate_password(data['password'], 'Senha muito curta')
            user.set_password(data['password'])
        if 'role' in data:
            user.role = validate_role(data['role'])
        if 'active' in data:
            user.active = validate_active(data['active'])

        user.save(UPDATE_ERROR_MESSAGE, EMAIL_TAKEN_MESSAGE)
        return user.to_dict()

    def delete(self, user_id):
        self.user_model.find_or_raise(user_id).delete_with_tasks(DELETE_ERROR_MESSAGE)
        log.info('Usuário deletado: %s', user_id)
        return {'message': 'Usuário deletado com sucesso'}

    def list_tasks(self, user_id, args):
        self.user_model.find_or_raise(user_id)
        limit, offset = self.paginator.parse(args)
        return [task.to_user_task_dict() for task in self.task_model.for_user(user_id, limit, offset)]

    def login(self, data):
        require_payload(data)
        email = data.get('email')
        password = data.get('password')
        if not email or not password:
            raise ValidationError('Email e senha são obrigatórios')
        if not isinstance(email, str):
            raise ValidationError('Email inválido')

        user = self.user_model.find_by_email(email)
        if not user or not isinstance(password, str) or not user.check_password(password):
            raise UnauthorizedError('Credenciais inválidas')
        if user.upgrade_legacy_hash(password):
            user.save(UPDATE_ERROR_MESSAGE)
        if not user.active:
            raise ForbiddenError('Usuário inativo')

        return {
            'message': 'Login realizado com sucesso',
            'user': user.to_dict(),
            'token': self.token_signer.issue(user.id),
        }

    def _ensure_email_free(self, email, except_id=None):
        existing = self.user_model.find_by_email(email)
        if existing and existing.id != except_id:
            raise ConflictError(EMAIL_TAKEN_MESSAGE)
