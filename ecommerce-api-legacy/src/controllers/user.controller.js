const { NotFoundError } = require('../errors');
const { ERROR_MESSAGES } = require('../constants');

class UserController {
    constructor({ users }) { this.users = users; }

    // Matrículas e pagamentos do usuário são removidos em cascata pelo schema (FK ON DELETE CASCADE).
    async remove(id) {
        const { changes } = await this.users.deleteById(id);
        if (changes === 0) throw new NotFoundError(ERROR_MESSAGES.USER_NOT_FOUND);
    }
}

module.exports = UserController;
