const { ValidationError } = require('../errors');

function parseUserId(value) {
    if (!/^\d+$/.test(value) || !Number.isSafeInteger(Number(value))) throw new ValidationError('Bad Request');
    return Number(value);
}

module.exports = { parseUserId };
