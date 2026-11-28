const { PAYMENT_STATUS, COURSE_ACTIVE } = require('../constants');
const { hashPassword } = require('../utils/password');

const SEED_USER = { name: 'Leonan', email: 'leonan@fullcycle.com.br' };
const SEED_COURSES = [
    { title: 'Clean Architecture', price: 997.0 },
    { title: 'Docker', price: 497.0 },
];

async function seedDemoData(db, { seedPassword }) {
    const courseIds = [];
    for (const { title, price } of SEED_COURSES) {
        const { lastID } = await db.run('INSERT INTO courses (title, price, active) VALUES (?, ?, ?)', [title, price, COURSE_ACTIVE]);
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

module.exports = { seedDemoData };
