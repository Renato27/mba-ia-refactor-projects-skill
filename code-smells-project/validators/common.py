from typing import NamedTuple

from errors import ValidationError


class PageLimits(NamedTuple):
    default: int
    maximum: int


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def require_body(dados):
    """A request body must be a non-empty JSON object."""
    if not dados or not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")
    return dados


def parse_pagination(limit, offset, limits):
    try:
        page_size = limits.default if limit in (None, "") else int(limit)
        start = 0 if offset in (None, "") else int(offset)
    except ValueError:
        raise ValidationError("Paginação inválida")
    if page_size < 1 or start < 0:
        raise ValidationError("Paginação inválida")
    return min(page_size, limits.maximum), start
