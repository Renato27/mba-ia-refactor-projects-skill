const PAYMENT_STATUS = { PAID: 'PAID', DENIED: 'DENIED' };
const APPROVED_CARD_PREFIX = '4';
const UNKNOWN_STUDENT = 'Unknown';
const MS_PER_SECOND = 1000;
const CARD_LOG_DIGITS = 4;
const COURSE_ACTIVE = 1;
const HTTP_STATUS = { OK: 200, BAD_REQUEST: 400, UNAUTHORIZED: 401, FORBIDDEN: 403, NOT_FOUND: 404, SERVER_ERROR: 500 };
const ERROR_MESSAGES = {
    ENROLLMENT: 'Erro Matrícula',
    PAYMENT: 'Erro Pagamento',
    USER_CREATE: 'Erro ao criar usuário',
    BAD_REQUEST: 'Bad Request',
    FORBIDDEN: 'Forbidden',
    INVALID_CREDENTIALS: 'Credenciais inválidas',
    COURSE_NOT_FOUND: 'Curso não encontrado',
    USER_NOT_FOUND: 'Usuário não encontrado',
    PAYMENT_DENIED: 'Pagamento recusado',
    SERVER_ERROR: 'Erro interno',
};
const RESPONSE_MESSAGES = {
    CHECKOUT_SUCCESS: 'Sucesso',
    USER_DELETED: 'Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.',
};

module.exports = {
    PAYMENT_STATUS, APPROVED_CARD_PREFIX, UNKNOWN_STUDENT, MS_PER_SECOND, CARD_LOG_DIGITS, COURSE_ACTIVE, HTTP_STATUS,
    ERROR_MESSAGES, RESPONSE_MESSAGES,
};
