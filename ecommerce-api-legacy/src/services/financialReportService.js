const { PAYMENT_STATUS } = require('../models/paymentModel');
const { DatabaseError } = require('../errors');

const UNKNOWN_STUDENT = 'Unknown';

/** Agrupa as matrículas por curso; cursos em ordem de id e alunos em ordem de matrícula. */
function buildReport(courses, rows) {
    const byCourseId = new Map(courses.map((course) => [course.id, { course: course.title, revenue: 0, students: [] }]));

    for (const row of rows) {
        const entry = byCourseId.get(row.course_id);
        if (!entry) continue;

        const hasPayment = row.payment_id !== null;
        if (hasPayment && row.payment_status === PAYMENT_STATUS.PAID) entry.revenue += row.payment_amount;

        entry.students.push({
            student: row.user_id !== null ? row.student_name : UNKNOWN_STUDENT,
            paid: hasPayment ? row.payment_amount : 0,
        });
    }

    return [...byCourseId.values()];
}

function createFinancialReportService({ db, courseModel, enrollmentModel }) {
    return {
        async generate() {
            try {
                const { courses, rows } = await db.exclusive(async () => ({
                    courses: await courseModel.findAll(),
                    rows: await enrollmentModel.findAllWithStudentAndPayment(),
                }));
                return buildReport(courses, rows);
            } catch (error) {
                throw new DatabaseError('Erro DB', error);
            }
        },
    };
}

module.exports = { createFinancialReportService };
