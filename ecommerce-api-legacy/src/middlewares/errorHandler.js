const { STATUS_CODES } = require('node:http');
const { AppError } = require('../errors');
const { ERROR_MESSAGES } = require('../constants');
const logger = require('../utils/logger');

const asyncHandler = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

// Mantém o formato original: corpo de texto puro com o status da falha.
function errorHandler(err, req, res, next) {
    if (res.headersSent) return next(err);
    if (err instanceof AppError) return res.status(err.status).send(err.message);
    // Erros 4xx de middlewares do Express (ex.: JSON inválido): mesmo status, sem stack trace.
    if (err.status && err.status < 500) return res.status(err.status).send(STATUS_CODES[err.status] || ERROR_MESSAGES.BAD_REQUEST);
    logger.error(err.stack || String(err));
    return res.status(500).send(ERROR_MESSAGES.SERVER_ERROR);
}

module.exports = { errorHandler, asyncHandler };
