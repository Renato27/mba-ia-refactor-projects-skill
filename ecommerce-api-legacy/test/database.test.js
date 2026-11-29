const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { Database, initSchema } = require('../src/database');
const { seedDemoData } = require('../src/database/seed');

const count = async (db, table) => (await db.get(`SELECT COUNT(*) AS n FROM ${table}`)).n;

test('boot com banco em arquivo é repetível e o seed não duplica', async () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'ea-db-'));
    try {
        for (let boot = 0; boot < 2; boot += 1) {
            const db = new Database(path.join(dir, 'app.db'));
            await initSchema(db);
            await seedDemoData(db, { seedPassword: 'x' });
            assert.deepEqual([await count(db, 'courses'), await count(db, 'users'),
                await count(db, 'enrollments'), await count(db, 'payments')], [2, 1, 1, 1]);
            await new Promise((resolve) => db.conn.close(resolve));
        }
    } finally {
        fs.rmSync(dir, { recursive: true, force: true });
    }
});

test('seed sem senha cria só os cursos', async () => {
    const db = new Database(':memory:');
    await initSchema(db);
    await seedDemoData(db, { seedPassword: null });
    assert.equal(await count(db, 'courses'), 2);
    assert.equal(await count(db, 'users'), 0);
});

test('falha no meio do seed não deixa dados parciais', async () => {
    const db = new Database(':memory:');
    await initSchema(db);
    await db.run('DROP TABLE payments');
    await assert.rejects(seedDemoData(db, { seedPassword: 'x' }));
    assert.deepEqual([await count(db, 'courses'), await count(db, 'users'), await count(db, 'enrollments')], [0, 0, 0]);
});

test('id de usuário apagado não é reaproveitado', async () => {
    const db = new Database(':memory:');
    await initSchema(db);
    const insert = () => db.run('INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)', ['n', `${Math.random()}@x`, 'h']);
    const { lastID: first } = await insert();
    await db.run('DELETE FROM users WHERE id = ?', [first]);
    const { lastID: second } = await insert();
    assert.notEqual(second, first);
});

test('erro no ROLLBACK não esconde o erro original', async () => {
    const db = new Database(':memory:');
    await initSchema(db);
    const original = new Error('falha original');
    await assert.rejects(db.transaction(async (tx) => {
        await tx.run('ROLLBACK'); // encerra a transação: o ROLLBACK do catch vai falhar
        throw original;
    }), (err) => err === original);
});
