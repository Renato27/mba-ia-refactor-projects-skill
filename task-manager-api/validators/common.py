from constants import INVALID_DATA_MESSAGE, NAME_MAX_LENGTH, NAME_REQUIRED_MESSAGE
from errors import NotFoundError, ValidationError


def require_object(data):
    """A JSON object (possibly empty)."""
    if not isinstance(data, dict):
        raise ValidationError(INVALID_DATA_MESSAGE)
    return data


def require_payload(data):
    """A non-empty JSON object."""
    if not data:
        raise ValidationError(INVALID_DATA_MESSAGE)
    return require_object(data)


def validate_text(value, label, max_length, nullable=False, allow_empty=True):
    """A string up to `max_length` characters (None only when `nullable`, '' only when `allow_empty`)."""
    if value is None and nullable:
        return value
    if not isinstance(value, str) or len(value) > max_length or (not allow_empty and not value.strip()):
        raise ValidationError(f'{label} inválido')
    return value


def require_name(name):
    if not name:
        raise ValidationError(NAME_REQUIRED_MESSAGE)
    return name


def validate_name(name):
    """Display name shared by users and categories."""
    return validate_text(name, 'Nome', NAME_MAX_LENGTH, allow_empty=False)


def coerce_id(value, not_found_message):
    """Accept an int id or a numeric string (the DB always coerced those); anything else is rejected."""
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValidationError('Identificador inválido')
    try:
        return int(value)
    except ValueError:
        raise NotFoundError(not_found_message)
