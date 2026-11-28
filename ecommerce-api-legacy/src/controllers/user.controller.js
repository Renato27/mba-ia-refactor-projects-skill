class UserController {
    constructor({ users }) { this.users = users; }

    // Matrículas e pagamentos do usuário são removidos em cascata pelo schema (FK ON DELETE CASCADE).
    async remove(id) {
        await this.users.deleteById(id);
    }
}

module.exports = UserController;
