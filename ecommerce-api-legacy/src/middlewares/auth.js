const crypto = require('node:crypto');
const { ForbiddenError } = require('../errors');

const requireAdminToken = (adminToken) => (req, res, next) => {
    const supplied = Buffer.from(req.get('X-Admin-Token') || '');
    const expected = Buffer.from(adminToken || '');
    const ok = expected.length > 0 && supplied.length === expected.length
        && crypto.timingSafeEqual(supplied, expected);
    return ok ? next() : next(new ForbiddenError('Forbidden'));
};

module.exports = { requireAdminToken };
