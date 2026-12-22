const { NotFoundError } = require('../errors');

function createUserService({ db, userModel }) {
    return {
        // Matrículas e pagamentos do usuário continuam no banco (decisão pendente: ver README).
        async deleteUser(id) {
            const deleted = await db.transaction(() => userModel.deleteById(id));
            if (!deleted) throw new NotFoundError('Usuário não encontrado');
        },
    };
}

module.exports = { createUserService };
