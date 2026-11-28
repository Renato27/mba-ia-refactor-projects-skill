const sqlite3 = require('sqlite3');
const { PAYMENT_STATUS } = require('../constants');
const { hashPassword } = require('../utils/password');

const SEED_USER = { name: 'Leonan', email: 'leonan@fullcycle.com.br' };
const SEED_COURSES = [
    { title: 'Clean Architecture', price: 997.0 },
    { title: 'Docker', price: 497.0 },
];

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
                await tx.run('ROLLBACK');
                throw err;
            }
        });
    }
}

async function initSchema(db, { seedPassword }) {
    await db.run('PRAGMA foreign_keys = ON');
    await db.run('CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, password_hash TEXT)');
    await db.run('CREATE TABLE courses (id INTEGER PRIMARY KEY, title TEXT, price REAL, active INTEGER)');
    await db.run(`CREATE TABLE enrollments (
        id INTEGER PRIMARY KEY,
        user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
        course_id INTEGER REFERENCES courses(id) ON DELETE CASCADE
    )`);
    await db.run(`CREATE TABLE payments (
        id INTEGER PRIMARY KEY,
        enrollment_id INTEGER REFERENCES enrollments(id) ON DELETE CASCADE,
        amount REAL,
        status TEXT
    )`);
    await db.run('CREATE TABLE audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME)');

    const courseIds = [];
    for (const { title, price } of SEED_COURSES) {
        const { lastID } = await db.run('INSERT INTO courses (title, price, active) VALUES (?, ?, 1)', [title, price]);
        courseIds.push(lastID);
    }

    // Usuário demo (e sua matrícula) só existe com senha explícita ou fora de produção.
    if (!seedPassword) return;
    const { lastID: userId } = await db.run('INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)',
        [SEED_USER.name, SEED_USER.email, await hashPassword(seedPassword)]);
    const { lastID: enrollmentId } = await db.run(
        'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, courseIds[0]]);
    await db.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
        [enrollmentId, SEED_COURSES[0].price, PAYMENT_STATUS.PAID]);
}

module.exports = { Database, initSchema };
