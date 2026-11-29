const { PAYMENT_STATUS, COURSE_ACTIVE } = require('../constants');
const { hashPassword } = require('../utils/password');

const SEED_USER = { name: 'Leonan', email: 'leonan@fullcycle.com.br' };
const SEED_COURSES = [
    { title: 'Clean Architecture', price: 997.0 },
    { title: 'Docker', price: 497.0 },
];

// Uma transação e idempotente: reiniciar com banco em arquivo não duplica nada, e falha no meio não deixa seed parcial.
async function seedDemoData(db, { seedPassword }) {
    // O hash (scrypt) é calculado antes de abrir a transação para não segurar a conexão durante o cálculo.
    const passwordHash = seedPassword ? await hashPassword(seedPassword) : null;
    await db.transaction(async (tx) => {
        const { total } = await tx.get('SELECT COUNT(*) AS total FROM courses');
        if (total === 0) {
            for (const { title, price } of SEED_COURSES) {
                await tx.run('INSERT INTO courses (title, price, active) VALUES (?, ?, ?)', [title, price, COURSE_ACTIVE]);
            }
        }

        // Usuário demo (e sua matrícula) só existe com senha explícita ou fora de produção.
        if (!passwordHash || await tx.get('SELECT 1 FROM users WHERE email = ?', [SEED_USER.email])) return;
        const course = await tx.get('SELECT id, price FROM courses WHERE title = ?', [SEED_COURSES[0].title]);
        if (!course) return;
        const { lastID: userId } = await tx.run('INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)',
            [SEED_USER.name, SEED_USER.email, passwordHash]);
        const { lastID: enrollmentId } = await tx.run(
            'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, course.id]);
        await tx.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
            [enrollmentId, course.price, PAYMENT_STATUS.PAID]);
    });
}

module.exports = { seedDemoData };
