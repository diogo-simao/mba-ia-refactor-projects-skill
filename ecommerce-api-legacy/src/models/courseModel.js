function createCourseModel(db) {
    return {
        findActiveById(id) {
            return db.get('SELECT id, title, price FROM courses WHERE id = ? AND active = 1', [id]);
        },

        findAll() {
            return db.all('SELECT id, title FROM courses ORDER BY id');
        },
    };
}

module.exports = { createCourseModel };
