const sqlite3 = require('sqlite3');
const logger = require('../utils/logger');

const execRun = (conn, sql, params) => new Promise((resolve, reject) => {
    conn.run(sql, params, function (err) {
        if (err) return reject(err);
        resolve({ lastID: this.lastID, changes: this.changes });
    });
});
const execGet = (conn, sql, params) => new Promise((resolve, reject) => {
    conn.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
});
const execAll = (conn, sql, params) => new Promise((resolve, reject) => {
    conn.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
});

// Uma única conexão: toda instrução passa por um mutex assíncrono, então nada de outra
// requisição roda dentro de uma transação aberta. `transaction(work)` segura o mutex até o
// fim e entrega a `work` um handle (run/get/all) que não passa pelo mutex.
class Database {
    constructor(path) {
        this.conn = new sqlite3.Database(path);
        this.tail = Promise.resolve();
    }

    #exclusive(task) {
        const result = this.tail.then(task);
        this.tail = result.catch(() => {});
        return result;
    }

    run(sql, params = []) { return this.#exclusive(() => execRun(this.conn, sql, params)); }

    get(sql, params = []) { return this.#exclusive(() => execGet(this.conn, sql, params)); }

    all(sql, params = []) { return this.#exclusive(() => execAll(this.conn, sql, params)); }

    transaction(work) {
        return this.#exclusive(async () => {
            const tx = {
                run: (sql, params = []) => execRun(this.conn, sql, params),
                get: (sql, params = []) => execGet(this.conn, sql, params),
                all: (sql, params = []) => execAll(this.conn, sql, params),
            };
            await tx.run('BEGIN');
            try {
                const value = await work(tx);
                await tx.run('COMMIT');
                return value;
            } catch (err) {
                // O SQLite pode já ter desfeito a transação; o erro do ROLLBACK não pode esconder a causa original.
                await tx.run('ROLLBACK').catch((rollbackErr) => logger.error(`Falha no ROLLBACK: ${rollbackErr.message}`));
                throw err;
            }
        });
    }
}

// Idempotente: reiniciar com DATABASE_PATH em arquivo reaproveita o schema existente.
// `users.id` usa AUTOINCREMENT para que o id de um usuário apagado nunca seja reatribuído (tokens antigos não valem para outro usuário).
async function initSchema(db) {
    await db.run('PRAGMA foreign_keys = ON');
    await db.run('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT UNIQUE, password_hash TEXT)');
    await db.run('CREATE TABLE IF NOT EXISTS courses (id INTEGER PRIMARY KEY, title TEXT, price REAL, active INTEGER)');
    await db.run(`CREATE TABLE IF NOT EXISTS enrollments (
        id INTEGER PRIMARY KEY,
        user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
        course_id INTEGER REFERENCES courses(id) ON DELETE CASCADE
    )`);
    await db.run(`CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY,
        enrollment_id INTEGER REFERENCES enrollments(id) ON DELETE CASCADE,
        amount REAL,
        status TEXT
    )`);
    await db.run('CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME)');
}

module.exports = { Database, initSchema };
