const { AppError, UnauthorizedError } = require('../errors');
const { ERROR_MESSAGES } = require('../constants');
const { hashPassword, verifyPassword } = require('../utils/password');

// Regras de identidade e cadastro de usuário, usadas pelo checkout.
class UserService {
    constructor({ users, newUserPassword, logger }) {
        Object.assign(this, { users, newUserPassword, logger });
    }

    // Usuário existente precisa provar a senha. Devolve o id, ou null se o e-mail ainda não existe.
    async identify({ email, password }) {
        const existing = await this.users.findByEmail(email);
        return existing ? this.authenticate(existing, password) : null;
    }

    async authenticate(user, password) {
        if (!password || !(await verifyPassword(password, user.password_hash))) {
            throw new UnauthorizedError(ERROR_MESSAGES.INVALID_CREDENTIALS);
        }
        return user.id;
    }

    // Hash (scrypt) calculado fora da transação: dentro dela ele seguraria a conexão única de todas as requisições.
    hashNewPassword(password) { return hashPassword(password || this.newUserPassword); }

    // Roda dentro da transação do checkout: se outra requisição criou o e-mail nesse meio tempo, autentica nele.
    async register({ name, email, password, passwordHash }, tx) {
        const raced = await this.users.findByEmail(email, tx);
        if (raced) return this.authenticate(raced, password);
        try {
            return await this.users.create({ name, email, passwordHash }, tx);
        } catch (err) {
            this.logger.error(`Falha ao criar usuário: ${err.message}`);
            throw new AppError(ERROR_MESSAGES.USER_CREATE);
        }
    }
}

module.exports = UserService;
