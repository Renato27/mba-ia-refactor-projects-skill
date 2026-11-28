const { PAYMENT_STATUS } = require('../constants');

class ReportModel {
    constructor(db) { this.db = db; }

    // Três consultas (cursos, alunos, receita), em uma transação para um retrato consistente.
    // `limit/offset` paginam cursos e `studentsLimit/studentsOffset` paginam os alunos de cada curso.
    // `marks` contém só placeholders `?`; os valores seguem em parâmetros.
    financial({ limit, offset, studentsLimit, studentsOffset }) {
        return this.db.transaction(async (tx) => {
            const courses = await tx.all('SELECT id, title FROM courses ORDER BY id LIMIT ? OFFSET ?', [limit, offset]);
            if (courses.length === 0) return { courses, students: [], revenue: [] };

            const ids = courses.map((course) => course.id);
            const marks = ids.map(() => '?').join(',');
            const students = await tx.all(
                `SELECT course_id, student, amount FROM (
                    SELECT e.course_id AS course_id, u.name AS student, p.amount AS amount,
                           ROW_NUMBER() OVER (PARTITION BY e.course_id ORDER BY e.id) AS position
                    FROM enrollments e
                    LEFT JOIN users u ON u.id = e.user_id
                    LEFT JOIN payments p ON p.enrollment_id = e.id
                    WHERE e.course_id IN (${marks}))
                 WHERE position > ? AND position <= ?
                 ORDER BY course_id, position`,
                [...ids, studentsOffset, studentsOffset + studentsLimit]);
            const revenue = await tx.all(
                `SELECT e.course_id AS course_id, SUM(p.amount) AS total
                 FROM enrollments e JOIN payments p ON p.enrollment_id = e.id
                 WHERE p.status = ? AND e.course_id IN (${marks})
                 GROUP BY e.course_id`,
                [PAYMENT_STATUS.PAID, ...ids]);
            return { courses, students, revenue };
        });
    }
}

module.exports = ReportModel;
