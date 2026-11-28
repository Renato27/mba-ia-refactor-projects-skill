const { COURSE_ACTIVE } = require('../constants');

class CourseModel {
    constructor(db) { this.db = db; }

    findActiveById(id) {
        return this.db.get('SELECT * FROM courses WHERE id = ? AND active = ?', [id, COURSE_ACTIVE]);
    }
}

module.exports = CourseModel;
