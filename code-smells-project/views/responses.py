from flask import jsonify
from werkzeug.routing import IntegerConverter

from constants import SQLITE_INT_MAX


class IdConverter(IntegerConverter):
    """`<id:name>` path segment: an int that fits a SQLite INTEGER (larger values do not match, so 404)."""

    def __init__(self, url_map):
        super().__init__(url_map, max=SQLITE_INT_MAX)


def success(status=200, **fields):
    """The success envelope shared by every route: {"sucesso": true, ...fields}."""
    return jsonify({"sucesso": True, **fields}), status
