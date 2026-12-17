// Texto do contrato original da API: continua igual para quem já consome a rota.
const USER_DELETED_MESSAGE = 'Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.';

function createUserController({ userService }) {
    return {
        async destroy(req, res) {
            await userService.deleteUser(req.params.id);
            res.send(USER_DELETED_MESSAGE);
        },
    };
}

module.exports = { createUserController };
