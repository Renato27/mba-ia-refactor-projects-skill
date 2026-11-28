const { UNKNOWN_STUDENT } = require('../constants');

class ReportController {
    constructor({ reports }) { this.reports = reports; }

    async financialReport(pagination) {
        const { courses, students, revenue } = await this.reports.financial(pagination);
        const revenueByCourse = new Map(revenue.map((row) => [row.course_id, row.total]));
        const studentsByCourse = new Map(courses.map((course) => [course.id, []]));

        for (const row of students) {
            studentsByCourse.get(row.course_id).push({
                student: row.student === null ? UNKNOWN_STUDENT : row.student,
                paid: row.amount === null ? 0 : row.amount,
            });
        }
        return courses.map((course) => ({
            course: course.title,
            revenue: revenueByCourse.get(course.id) || 0,
            students: studentsByCourse.get(course.id),
        }));
    }
}

module.exports = ReportController;
