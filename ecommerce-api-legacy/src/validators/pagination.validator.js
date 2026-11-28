const { ValidationError } = require('../errors');

function parseOptionalInt(value) {
    if (value === undefined) return undefined;
    if (!/^\d+$/.test(value)) throw new ValidationError('Bad Request');
    return Number(value);
}

function parsePagination(query = {}) {
    const limit = parseOptionalInt(query.limit);
    const offset = parseOptionalInt(query.offset);
    return { limit: limit === undefined ? -1 : limit, offset: offset || 0 };
}

module.exports = { parsePagination };
