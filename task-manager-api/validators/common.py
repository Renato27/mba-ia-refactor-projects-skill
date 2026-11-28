from errors import NotFoundError, ValidationError


def require_payload(data):
    if not data or not isinstance(data, dict):
        raise ValidationError('Dados inválidos')
    return data


def validate_text(value, label, max_length, nullable=False):
    """A string up to `max_length` characters (None only when `nullable`)."""
    if value is None and nullable:
        return value
    if not isinstance(value, str) or len(value) > max_length:
        raise ValidationError(f'{label} inválido')
    return value


def coerce_id(value, not_found_message):
    """Accept an int id or a numeric string (the DB always coerced those); anything else is rejected."""
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValidationError('Identificador inválido')
    try:
        return int(value)
    except ValueError:
        raise NotFoundError(not_found_message)
