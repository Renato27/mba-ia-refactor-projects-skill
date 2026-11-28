from flask import jsonify
from werkzeug.exceptions import HTTPException

from errors import AppError


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(e):
        if e.status_code >= 500:
            app.logger.error("%s", e.message, exc_info=e.__cause__)
        return jsonify(e.body()), e.status_code

    @app.errorhandler(Exception)
    def handle_unexpected(e):
        if isinstance(e, HTTPException):
            return e
        app.logger.exception("unhandled error")
        return jsonify({"erro": "Erro interno do servidor"}), 500
