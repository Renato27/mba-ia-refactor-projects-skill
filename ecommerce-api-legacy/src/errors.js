const { HTTP_STATUS } = require('./constants');

class AppError extends Error {
    constructor(message, status = HTTP_STATUS.SERVER_ERROR) {
        super(message);
        this.status = status;
    }
}

class ValidationError extends AppError {
    constructor(message) { super(message, HTTP_STATUS.BAD_REQUEST); }
}

class UnauthorizedError extends AppError {
    constructor(message) { super(message, HTTP_STATUS.UNAUTHORIZED); }
}

class ForbiddenError extends AppError {
    constructor(message) { super(message, HTTP_STATUS.FORBIDDEN); }
}

class NotFoundError extends AppError {
    constructor(message) { super(message, HTTP_STATUS.NOT_FOUND); }
}

module.exports = { AppError, ValidationError, UnauthorizedError, ForbiddenError, NotFoundError };
