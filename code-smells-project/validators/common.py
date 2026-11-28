import math
from typing import NamedTuple

from constants import SQLITE_INT_MAX
from errors import ValidationError


class PageLimits(NamedTuple):
    default: int
    maximum: int

    def parse(self, limit, offset):
        """Return (page_size, start) from raw query values, capped at the maximum page size."""
        try:
            page_size = self.default if limit in (None, "") else int(limit)
            start = 0 if offset in (None, "") else int(offset)
        except ValueError:
            raise ValidationError("Paginação inválida")
        if page_size < 1 or not 0 <= start <= SQLITE_INT_MAX:
            raise ValidationError("Paginação inválida")
        return min(page_size, self.maximum), start


def is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def is_id(value):
    """Integer that fits a SQLite INTEGER, so binding it never overflows."""
    return is_int(value) and -SQLITE_INT_MAX <= value <= SQLITE_INT_MAX


def is_number(value):
    """Finite int or float (NaN and Infinity are rejected)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def require_body(dados, not_object_message="Dados inválidos"):
    """A request body must be a non-empty JSON object."""
    if not dados:
        raise ValidationError("Dados inválidos")
    if not isinstance(dados, dict):
        raise ValidationError(not_object_message)
    return dados
