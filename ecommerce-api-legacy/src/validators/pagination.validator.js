const { ValidationError } = require('../errors');

function parseOptionalInt(value) {
    if (value === undefined) return undefined;
    if (!/^\d+$/.test(value)) throw new ValidationError('Bad Request');
    return Number(value);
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
