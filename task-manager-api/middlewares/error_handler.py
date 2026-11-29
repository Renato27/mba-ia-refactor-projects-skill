from flask import jsonify
from werkzeug.exceptions import HTTPException

from constants import INTERNAL_ERROR_MESSAGE
from errors import AppError


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        return jsonify({'error': error.message}), error.status_code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        if isinstance(error, HTTPException):
            # Framework errors (404, 405, 415...) keep their status and headers (e.g. Allow) with the JSON error shape.
            response = jsonify({'error': error.description})
            response.status_code = error.code
            response.headers.extend((name, value) for name, value in error.get_headers()
                                    if name.lower() != 'content-type')
            return response
        app.logger.exception('Unhandled error')
        return jsonify({'error': INTERNAL_ERROR_MESSAGE}), 500
