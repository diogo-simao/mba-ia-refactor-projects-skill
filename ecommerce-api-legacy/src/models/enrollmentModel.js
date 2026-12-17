function createEnrollmentModel(db) {
    return {
        async create({ userId, courseId }) {
            const { lastID } = await db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, courseId]);
            return lastID;
        },

        /**
         * Todas as matrículas com o aluno e o primeiro pagamento, numa consulta só.
         * LEFT JOIN mantém as matrículas cujo usuário foi apagado (user_id nulo).
         */
        findAllWithStudentAndPayment() {
            return db.all(`
                SELECT e.id AS enrollment_id,
                       e.course_id,
                       u.id AS user_id,
                       u.name AS student_name,
                       p.id AS payment_id,
                       p.amount AS payment_amount,
                       p.status AS payment_status
                FROM enrollments e
                LEFT JOIN users u ON u.id = e.user_id
                LEFT JOIN payments p ON p.id = (
                    SELECT id FROM payments WHERE enrollment_id = e.id ORDER BY id LIMIT 1
                )
                ORDER BY e.id
            `);
        },
    };
}

module.exports = { createEnrollmentModel };
