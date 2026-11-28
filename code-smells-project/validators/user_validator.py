import re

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
    nome, email, senha = _text_fields(dados, ("nome", "email", "senha"), "Nome, email e senha são obrigatórios")
    if not EMAIL_PATTERN.match(email):
        raise ValidationError("Email inválido")
    return nome, email, senha


def validate_login(dados):
    return _text_fields(dados, ("email", "senha"), "Email e senha são obrigatórios")
