from constants import PASSWORD_MIN_LENGTH, USER_ROLES
from errors import ValidationError
from utils.helpers import validate_email


def validate_user_email(email):
    if not validate_email(email):
        raise ValidationError('Email inválido')
    return email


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
