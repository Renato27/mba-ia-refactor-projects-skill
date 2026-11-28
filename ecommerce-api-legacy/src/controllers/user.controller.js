const { AppError, NotFoundError, UnauthorizedError } = require('../errors');
const { ERROR_MESSAGES } = require('../constants');
const { hashPassword, verifyPassword } = require('../utils/password');

class UserController {
    constructor({ users, newUserPassword, logger }) {
        Object.assign(this, { users, newUserPassword, logger });
    }

    // Usuário existente precisa provar a senha. Devolve o id, ou null se o e-mail ainda não existe.
    async identify({ email, password }) {
        const existing = await this.users.findByEmail(email);
        return existing ? this.authenticate(existing, password) : null;
    }

    async authenticate(user, password) {
        if (!password || !(await verifyPassword(password, user.pass))) {
            throw new UnauthorizedError('Credenciais inválidas');
        }
        return user.id;
    }

    // Roda dentro da transação do checkout: se outra requisição criou o e-mail nesse meio tempo, autentica nele.
    async register({ name, email, password }, tx) {
        const raced = await this.users.findByEmail(email, tx);
        if (raced) return this.authenticate(raced, password);
        const passwordHash = await hashPassword(password || this.newUserPassword);
        try {
            return await this.users.create({ name, email, passwordHash }, tx);
        } catch (err) {
            this.logger.error(`Falha ao criar usuário: ${err.message}`);
            throw new AppError(ERROR_MESSAGES.USER_CREATE);
        }
    }

    // Matrículas e pagamentos do usuário são removidos em cascata pelo schema (FK ON DELETE CASCADE).
    async remove(id) {
        const { changes } = await this.users.deleteById(id);
        if (changes === 0) throw new NotFoundError('Usuário não encontrado');
    }
}

module.exports = UserController;
