const { PAYMENT_STATUS } = require('../constants');

class ReportController {
    constructor({ enrollments }) { this.enrollments = enrollments; }

    async financialReport(pagination) {
        const rows = await this.enrollments.reportRows(pagination);
        const byCourse = new Map();

        for (const row of rows) {
            if (!byCourse.has(row.course_id)) {
                byCourse.set(row.course_id, { course: row.course, revenue: 0, students: [] });
            }
            if (row.enrollment_id === null) continue;

            const entry = byCourse.get(row.course_id);
            if (row.status === PAYMENT_STATUS.PAID) entry.revenue += row.amount;
            entry.students.push({
                student: row.student === null ? 'Unknown' : row.student,
                paid: row.amount === null ? 0 : row.amount,
            });
        }
        return [...byCourse.values()];
    }
}

module.exports = ReportController;
