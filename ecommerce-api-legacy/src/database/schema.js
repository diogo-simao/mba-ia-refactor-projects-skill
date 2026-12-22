const { hashPassword } = require('../lib/password');
const { COURSE_ACTIVE } = require('../models/courseModel');
const { PAYMENT_STATUS } = require('../models/paymentModel');

const TABLES = [
    'CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, pass TEXT)',
    'CREATE UNIQUE INDEX IF NOT EXISTS users_email_unique ON users (email)',
    'CREATE TABLE IF NOT EXISTS courses (id INTEGER PRIMARY KEY, title TEXT, price REAL, active INTEGER)',
    'CREATE TABLE IF NOT EXISTS enrollments (id INTEGER PRIMARY KEY, user_id INTEGER, course_id INTEGER)',
    'CREATE TABLE IF NOT EXISTS payments (id INTEGER PRIMARY KEY, enrollment_id INTEGER, amount REAL, status TEXT)',
    'CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME)',
];

// Dados de exemplo. A senha do usuário de exemplo é "123", gravada já com hash.
const SEED_USER = { name: 'Leonan', email: 'leonan@fullcycle.com.br', password: '123' };
const SEED_COURSES = [
    { title: 'Clean Architecture', price: 997.00 },
    { title: 'Docker', price: 497.00 },
];

async function initializeDatabase(db) {
    for (const sql of TABLES) await db.run(sql);

    const { total } = await db.get('SELECT COUNT(*) AS total FROM courses');
    if (total > 0) return;

    const seedHash = await hashPassword(SEED_USER.password);
    await db.transaction(async () => {
        const user = await db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
            [SEED_USER.name, SEED_USER.email, seedHash]);
        const courseIds = [];
        for (const course of SEED_COURSES) {
            const { lastID } = await db.run('INSERT INTO courses (title, price, active) VALUES (?, ?, ?)',
                [course.title, course.price, COURSE_ACTIVE]);
            courseIds.push(lastID);
        }
        const enrollment = await db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)',
            [user.lastID, courseIds[0]]);
        await db.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
            [enrollment.lastID, SEED_COURSES[0].price, PAYMENT_STATUS.PAID]);
    });
}

module.exports = { initializeDatabase };
