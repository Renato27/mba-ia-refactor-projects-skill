class EnrollmentModel {
    constructor(db) { this.db = db; }

    async create(userId, courseId) {
        const { lastID } = await this.db.run(
            'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, courseId]);
        return lastID;
    }

    // Uma única consulta com JOIN no lugar de 1 + N + 2M consultas; limit/offset paginam cursos (limit -1 = sem limite).
    reportRows({ limit = -1, offset = 0 } = {}) {
        return this.db.all(
            `SELECT c.id AS course_id, c.title AS course, u.name AS student, p.amount AS amount, p.status AS status,
                    e.id AS enrollment_id
             FROM (SELECT * FROM courses ORDER BY id LIMIT ? OFFSET ?) c
             LEFT JOIN enrollments e ON e.course_id = c.id
             LEFT JOIN users u ON u.id = e.user_id
             LEFT JOIN payments p ON p.enrollment_id = e.id
             ORDER BY c.id, e.id`,
            [limit, offset]);
    }
}

module.exports = EnrollmentModel;
