import re

from constants import EMAIL_MAX_LENGTH, EMAIL_PATTERN, NAME_MAX_LENGTH, PASSWORD_MIN_LENGTH, USER_ROLES
from errors import ValidationError
from validators.common import validate_text


def validate_user_email(email):
    if not isinstance(email, str) or len(email) > EMAIL_MAX_LENGTH or not re.match(EMAIL_PATTERN, email):
        raise ValidationError('Email inválido')
    return email


def validate_user_name(name):
    return validate_text(name, 'Nome', NAME_MAX_LENGTH)


def validate_password(password, error_message):
    if not isinstance(password, str) or len(password) < PASSWORD_MIN_LENGTH:
        raise ValidationError(error_message)
    return password


def validate_role(role):
    if role not in USER_ROLES:
        raise ValidationError('Role inválido')
    return role


def validate_active(active):
    if active not in (True, False):
        raise ValidationError('Campo active inválido')
    return active
