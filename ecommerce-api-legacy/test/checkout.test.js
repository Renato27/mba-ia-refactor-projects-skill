const test = require('node:test');
const assert = require('node:assert/strict');
const { Database, initSchema } = require('../src/database');
const createApp = require('../src/createApp');
const { loadConfig } = require('../src/config');
const CheckoutController = require('../src/controllers/checkout.controller');

async function boot() {
    const db = new Database(':memory:');
    await initSchema(db);
    await db.run("INSERT INTO courses (title, price, active) VALUES ('C', 10, 1)");
    const config = loadConfig({ SECRET_KEY: 'k', ADMIN_TOKEN: 'a' });
    const server = createApp({ config, db }).listen(0, '127.0.0.1');
    await new Promise((resolve) => server.once('listening', resolve));
    return { db, server, url: `http://127.0.0.1:${server.address().port}/api/checkout` };
}

const post = (url, i) => fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ usr: `u${i}`, eml: `u${i}@x.com`, pwd: 'pw', c_id: 1, card: '4111' }),
});

test('checkouts concorrentes de usuários novos gravam tudo de forma consistente', async () => {
    const { db, server, url } = await boot();
    try {
        const responses = await Promise.all(Array.from({ length: 20 }, (_, i) => post(url, i)));
        assert.ok(responses.every((res) => res.status === 200));
        const count = async (table) => (await db.get(`SELECT COUNT(*) AS n FROM ${table}`)).n;
        assert.deepEqual([await count('users'), await count('enrollments'), await count('payments')], [20, 20, 20]);
    } finally {
        server.close();
    }
});

test('hash da senha é calculado antes de abrir a transação', async () => {
    const events = [];
    const controller = new CheckoutController({
        userService: {
            identify: async () => null,
            hashNewPassword: async () => { events.push('hash'); return 'h'; },
            register: async () => { events.push('register'); return 1; },
        },
        courses: { findActiveById: async () => ({ id: 1, price: 10 }) },
        enrollments: { create: async () => 1 },
        payments: { create: async () => {} },
        auditLogs: { record: async () => {} },
        paymentGateway: { charge: () => 'PAID', refund: () => {} },
        runInTransaction: async (work) => { events.push('begin'); return work({}); },
        issueToken: () => 't',
        logger: { error() {} },
        attempts: { count: () => 0, fail() {}, reset() {} },
        attemptLimits: { perEmail: 5, perIp: 20 },
    });
    await controller.checkout({ name: 'n', email: 'e@x', password: 'p', courseId: 1, card: '4111', clientIp: 'ip' });
    assert.deepEqual(events, ['hash', 'begin', 'register']);
});

test('falha na transação depois da cobrança aprovada estorna e não grava nada', async () => {
    const { db, server, url } = await boot();
    try {
        await db.run('DROP TABLE audit_logs');
        const res = await post(url, 1);
        assert.equal(res.status, 500);
        const count = async (table) => (await db.get(`SELECT COUNT(*) AS n FROM ${table}`)).n;
        assert.deepEqual([await count('users'), await count('enrollments'), await count('payments')], [0, 0, 0]);
    } finally {
        server.close();
    }
});

test('estorno é chamado quando a transação falha', async () => {
    const refunded = [];
    const controller = new CheckoutController({
        userService: { identify: async () => null, hashNewPassword: async () => 'h' },
        courses: { findActiveById: async () => ({ id: 1, price: 10 }) },
        paymentGateway: { charge: () => 'PAID', refund: (card) => refunded.push(card) },
        runInTransaction: async () => { throw new Error('db'); },
        logger: { error() {} },
        attempts: { count: () => 0, fail() {}, reset() {} },
        attemptLimits: { perEmail: 5, perIp: 20 },
    });
    await assert.rejects(controller.checkout({ name: 'n', email: 'e@x', password: 'p', courseId: 1, card: '4111', clientIp: 'ip' }));
    assert.deepEqual(refunded, ['4111']);
});

test('senha errada repetida bloqueia com 429; requisições válidas não são afetadas', async () => {
    const { server, url } = await boot();
    try {
        assert.equal((await post(url, 1)).status, 200);
        const wrong = () => fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ usr: 'u1', eml: 'u1@x.com', pwd: 'bad', c_id: 1, card: '4111' }),
        });
        const statuses = [];
        for (let i = 0; i < 6; i += 1) statuses.push((await wrong()).status);
        assert.deepEqual(statuses, [401, 401, 401, 401, 401, 429]);
        assert.equal((await post(url, 1)).status, 429);
        assert.equal((await post(url, 2)).status, 200);
    } finally {
        server.close();
    }
});
