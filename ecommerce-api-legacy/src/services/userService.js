const { DatabaseError, NotFoundError } = require('../errors');

function createUserService({ db, userModel }) {
    return {
        /** Apaga só o usuário; matrículas e pagamentos continuam (decisão de negócio pendente). */
        async deleteUser(id) {
            let deleted;
            try {
                deleted = await db.exclusive(() => userModel.deleteById(id));
            } catch (error) {
                throw new DatabaseError('Erro DB', error);
            }
            if (deleted === 0) throw new NotFoundError('Usuário não encontrado');
        },
    };
}

module.exports = { createUserService };
