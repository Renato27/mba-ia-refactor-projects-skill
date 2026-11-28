class UserModel {
    constructor(db) { this.db = db; }

    findByEmail(email, exec = this.db) {
        return exec.get('SELECT id, password_hash FROM users WHERE email = ?', [email]);
    }

    async exists(id) {
        return Boolean(await this.db.get('SELECT 1 AS found FROM users WHERE id = ?', [id]));
    }

    async create({ name, email, passwordHash }, exec = this.db) {
        const { lastID } = await exec.run(
            'INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)', [name, email, passwordHash]);
        return lastID;
    }

    deleteById(id) {
        return this.db.run('DELETE FROM users WHERE id = ?', [id]);
    }
}

module.exports = UserModel;
