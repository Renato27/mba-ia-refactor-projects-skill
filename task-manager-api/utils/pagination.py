from constants import MAX_INT_PARAM, PAGINATION_INVALID_MESSAGE
from errors import ValidationError


class Paginator:
    """`page`/`limit` query params with a configured default and a hard maximum page size."""

    def __init__(self, default_size, max_size):
        self.default_size = default_size
        self.max_size = max_size

    def parse(self, args):
        try:
            page = int(args.get('page', 1))
            limit = int(args.get('limit', self.default_size))
        except (TypeError, ValueError):
            raise ValidationError(PAGINATION_INVALID_MESSAGE)
        if not 1 <= page <= MAX_INT_PARAM or limit < 1:
            raise ValidationError(PAGINATION_INVALID_MESSAGE)
        limit = min(limit, self.max_size)
        return limit, (page - 1) * limit
