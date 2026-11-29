const crypto = require('node:crypto');
const { ForbiddenError } = require('../errors');
const { ERROR_MESSAGES, ADMIN_TOKEN_HEADER, BEARER_PATTERN } = require('../constants');
const { verifyToken } = require('../utils/token');

const safeEqual = (a, b) => a.length === b.length && crypto.timingSafeEqual(a, b);

// Aceita o token de admin (header de admin) ou um Bearer assinado de usuário existente.
// Sem credencial válida: 403 (mesmo status que o admin guard original devolvia).
function createAuth({ adminToken, secretKey, users }) {
    const expectedAdmin = Buffer.from(adminToken || '');
    const hasAdminToken = (req) => expectedAdmin.length > 0
        && safeEqual(Buffer.from(req.get(ADMIN_TOKEN_HEADER) || ''), expectedAdmin);

    async function authenticate(req, res, next) {
        try {
            if (hasAdminToken(req)) {
                req.auth = { isAdmin: true, userId: null };
                return next();
            }
            const bearer = BEARER_PATTERN.exec(req.get('Authorization') || '');
            const userId = bearer && verifyToken(secretKey, bearer[1]);
            if (userId && await users.exists(userId)) {
                req.auth = { isAdmin: false, userId };
                return next();
            }
            return next(new ForbiddenError(ERROR_MESSAGES.FORBIDDEN));
        } catch (err) {
            return next(err);
        }
    }

    const requireAdmin = [authenticate, (req, res, next) => (
        req.auth.isAdmin ? next() : next(new ForbiddenError(ERROR_MESSAGES.FORBIDDEN)))];

    // Usuário comum só alcança o próprio recurso (`:id`); admin alcança todos.
    const requireSelfOrAdmin = [authenticate, (req, res, next) => (
        req.auth.isAdmin || String(req.auth.userId) === req.params.id ? next() : next(new ForbiddenError(ERROR_MESSAGES.FORBIDDEN)))];

    return { requireAdmin, requireSelfOrAdmin };
}

module.exports = { createAuth };
