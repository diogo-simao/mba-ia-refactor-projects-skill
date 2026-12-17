function createUserModel(db) {
    return {
        async findIdByEmail(email) {
            const row = await db.get('SELECT id FROM users WHERE email = ?', [email]);
            return row ? row.id : null;
        },

        async create({ name, email, passwordHash }) {
            const { lastID } = await db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [name, email, passwordHash]);
            return lastID;
        },

        /** Devolve quantos registros foram apagados (0 quando o id não existe). */
        async deleteById(id) {
            const { changes } = await db.run('DELETE FROM users WHERE id = ?', [id]);
            return changes;
        },
    };
}

module.exports = { createUserModel };
