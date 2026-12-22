const { NotFoundError } = require('../errors');
const { toId } = require('./validation');

const DELETED_MESSAGE = 'Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.';

function createUserController({ userService }) {
    return {
        async remove(req, res) {
            const id = toId(req.params.id);
            if (id === null) throw new NotFoundError('Usuário não encontrado');
            await userService.deleteUser(id);
            res.send(DELETED_MESSAGE);
        },
    };
}

module.exports = { createUserController };
