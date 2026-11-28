from errors import ValidationError


def parse_pagination(args):
    """Optional `page`/`limit` query params. Without them the full list is returned (original behavior)."""
    if 'page' not in args and 'limit' not in args:
        return None, None
    try:
        page = int(args.get('page', 1))
        limit = int(args.get('limit', 20))
    except (TypeError, ValueError):
        raise ValidationError('Parâmetros de paginação inválidos')
    if page < 1 or limit < 1:
        raise ValidationError('Parâmetros de paginação inválidos')
    return limit, (page - 1) * limit
