from flask import jsonify
from werkzeug.exceptions import HTTPException

from errors import AppError


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        return jsonify({'error': error.message}), error.status_code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        # Framework errors (404, 405, 415...) keep their own response.
        if isinstance(error, HTTPException):
            return error
        app.logger.exception('Unhandled error')
        return jsonify({'error': 'Erro interno'}), 500
