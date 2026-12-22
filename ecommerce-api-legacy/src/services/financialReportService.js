const { InternalError } = require('../errors');
const { PAYMENT_STATUS } = require('../models/paymentModel');

const UNKNOWN_STUDENT = 'Unknown';

function groupByCourse(rows) {
    const report = [];
    let current = null;

    for (const row of rows) {
        if (!current || current.courseId !== row.course_id) {
            current = { courseId: row.course_id, entry: { course: row.course_title, revenue: 0, students: [] } };
            report.push(current.entry);
        }
        if (row.enrollment_id === null) continue;

        const hasPayment = row.payment_id !== null;
        if (hasPayment && row.payment_status === PAYMENT_STATUS.PAID) current.entry.revenue += row.payment_amount;
        current.entry.students.push({
            student: row.user_id !== null ? row.student_name : UNKNOWN_STUDENT,
            paid: hasPayment ? row.payment_amount : 0,
        });
    }
    return report;
}

function createFinancialReportService({ db, courseModel }) {
    return {
        async build() {
            // Passa pela fila de transações para não ler um checkout pela metade.
            const rows = await db.transaction(() => courseModel.listEnrollmentLedger())
                .catch((error) => { throw new InternalError('Erro DB', error); });
            return groupByCourse(rows);
        },
    };
}

module.exports = { createFinancialReportService };
