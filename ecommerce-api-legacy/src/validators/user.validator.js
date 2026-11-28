const { ValidationError } = require('../errors');
const { ERROR_MESSAGES } = require('../constants');
const { parseSafeInt } = require('./integer');

function parseUserId(value) {
    const id = parseSafeInt(value);
    if (id === null) throw new ValidationError(ERROR_MESSAGES.BAD_REQUEST);
    return id;
}

module.exports = { parseUserId };
