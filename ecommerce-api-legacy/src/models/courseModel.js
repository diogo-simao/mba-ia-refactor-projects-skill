const COURSE_ACTIVE = 1;

function createCourseModel(db) {
    return {
        findActiveById: (id) => db.get('SELECT id, title, price FROM courses WHERE id = ? AND active = ?',
            [id, COURSE_ACTIVE]),

        // Uma linha por matrícula (ou uma linha vazia para curso sem matrícula), na ordem do relatório.
        // O pagamento é o primeiro da matrícula, como a consulta original fazia.
        listEnrollmentLedger: () => db.all(`
            SELECT c.id AS course_id, c.title AS course_title,
                   e.id AS enrollment_id, u.id AS user_id, u.name AS student_name,
                   p.id AS payment_id, p.amount AS payment_amount, p.status AS payment_status
            FROM courses c
            LEFT JOIN enrollments e ON e.course_id = c.id
            LEFT JOIN users u ON u.id = e.user_id
            LEFT JOIN payments p ON p.id = (
                SELECT MIN(id) FROM payments WHERE enrollment_id = e.id
            )
            ORDER BY c.id, e.id`),
    };
}

module.exports = { createCourseModel, COURSE_ACTIVE };
