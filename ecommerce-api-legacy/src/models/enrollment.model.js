class EnrollmentModel {
    constructor(db) { this.db = db; }

    // `exec` é o handle da transação em andamento; sem ele usa a conexão serializada.
    async create(userId, courseId, exec = this.db) {
        const { lastID } = await exec.run(
            'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, courseId]);
        return lastID;
    }
}

module.exports = EnrollmentModel;
