const { STATUS_CODES } = require('node:http');
const { AppError } = require('../errors');
const { ERROR_MESSAGES, HTTP_STATUS } = require('../constants');
const logger = require('../utils/logger');

// Mantém o formato original: corpo de texto puro com o status da falha.
function errorHandler(err, req, res, next) {
    if (res.headersSent) return next(err);
    if (err instanceof AppError) return res.status(err.status).send(err.message);
    // Erros 4xx de middlewares do Express (ex.: JSON inválido): mesmo status, sem stack trace.
    if (err.status && err.status < HTTP_STATUS.SERVER_ERROR) return res.status(err.status).send(STATUS_CODES[err.status] || ERROR_MESSAGES.BAD_REQUEST);
    logger.error(err.stack || String(err));
    return res.status(HTTP_STATUS.SERVER_ERROR).send(ERROR_MESSAGES.SERVER_ERROR);
}

module.exports = { errorHandler };
