const { ValidationError } = require('../errors');
const { ERROR_MESSAGES } = require('../constants');
const { parseSafeInt } = require('./integer');

function parseOptionalInt(value) {
    if (value === undefined) return undefined;
    const parsed = parseSafeInt(value);
    if (parsed === null) throw new ValidationError(ERROR_MESSAGES.BAD_REQUEST);
    return parsed;
}

const pageLimit = (value, defaultLimit, maxLimit) => Math.min(value === undefined ? defaultLimit : value, maxLimit);

// Sem `limit` usa a página padrão; acima do máximo, reduz ao máximo.
// `students_limit/students_offset` paginam os alunos dentro de cada curso.
function parsePagination(query = {}, { defaultLimit, maxLimit, defaultStudentsLimit, maxStudentsLimit }) {
    return {
        limit: pageLimit(parseOptionalInt(query.limit), defaultLimit, maxLimit),
        offset: parseOptionalInt(query.offset) || 0,
        studentsLimit: pageLimit(parseOptionalInt(query.students_limit), defaultStudentsLimit, maxStudentsLimit),
        studentsOffset: parseOptionalInt(query.students_offset) || 0,
    };
}

module.exports = { parsePagination };
