import re

from constants import USER_EMAIL_MAX, USER_NAME_MAX, USER_PASSWORD_MAX
from errors import ValidationError
from validators.common import require_body


def _text_fields(dados, names, missing_message):
    require_body(dados)
    values = [dados.get(n, "") for n in names]
    if not all(values):
        raise ValidationError(missing_message)
    if not all(isinstance(v, str) for v in values):
        raise ValidationError("Dados inválidos")
    return values


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_new_user(dados):
    missing = "Nome, email e senha são obrigatórios"
    nome, email, senha = _text_fields(dados, ("nome", "email", "senha"), missing)
    if not nome.strip():
        raise ValidationError(missing)
    if not EMAIL_PATTERN.match(email):
        raise ValidationError("Email inválido")
    if len(nome) > USER_NAME_MAX or len(email) > USER_EMAIL_MAX or len(senha) > USER_PASSWORD_MAX:
        raise ValidationError("Dados inválidos")
    return nome, email, senha


def validate_login(dados):
    email, senha = _text_fields(dados, ("email", "senha"), "Email e senha são obrigatórios")
    if len(email) > USER_EMAIL_MAX or len(senha) > USER_PASSWORD_MAX:
        raise ValidationError("Dados inválidos")
    return email, senha
