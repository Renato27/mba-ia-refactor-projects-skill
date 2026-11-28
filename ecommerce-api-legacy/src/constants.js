const PAYMENT_STATUS = { PAID: 'PAID', DENIED: 'DENIED' };
const APPROVED_CARD_PREFIX = '4';
const UNKNOWN_STUDENT = 'Unknown';
const MS_PER_SECOND = 1000;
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

module.exports = { PAYMENT_STATUS, APPROVED_CARD_PREFIX, UNKNOWN_STUDENT, MS_PER_SECOND, ERROR_MESSAGES, RESPONSE_MESSAGES };
