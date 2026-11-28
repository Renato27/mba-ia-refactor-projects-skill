class AppError(Exception):
    status_code = 500

    def __init__(self, message, extra=None):
        super().__init__(message)
        self.message = message
        self.extra = extra or {}

    def body(self):
        return {"erro": self.message, **self.extra}


class ValidationError(AppError):
    status_code = 400


class UnauthorizedError(AppError):
    status_code = 401


class ForbiddenError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


class DatabaseError(AppError):
    status_code = 500


class HealthCheckError(AppError):
    status_code = 500

    def body(self):
        return {"status": "erro", "detalhes": self.message}
