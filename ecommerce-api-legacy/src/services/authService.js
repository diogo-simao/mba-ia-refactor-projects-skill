const { createHash, createHmac, timingSafeEqual } = require('node:crypto');
const { AuthenticationError } = require('../errors');
const { verifyPassword } = require('../lib/password');

function sameSecret(received, expected) {
    const digest = (value) => createHash('sha256').update(value).digest();
    return timingSafeEqual(digest(received), digest(expected));
}

function createAuthService({ secret, ttlSeconds, adminToken, userModel }) {
    const sign = (payload) => createHmac('sha256', secret).update(payload).digest('base64url');

    function issueToken(userId) {
        const payload = Buffer.from(JSON.stringify({ id: userId, exp: Date.now() + ttlSeconds * 1000 }))
            .toString('base64url');
        return `${payload}.${sign(payload)}`;
    }

    function readToken(token) {
        const [payload, signature = ''] = String(token || '').split('.');
        if (!payload || !sameSecret(signature, sign(payload))) return null;
        try {
            const { id, exp } = JSON.parse(Buffer.from(payload, 'base64url').toString());
            return Number.isInteger(id) && typeof exp === 'number' && exp > Date.now() ? id : null;
        } catch {
            return null;
        }
    }

    return {
        async login(email, password) {
            const credentials = await userModel.findCredentialsByEmail(email);
            if (!credentials || !(await verifyPassword(password, credentials.pass))) {
                throw new AuthenticationError('Credenciais inválidas');
            }
            return issueToken(credentials.id);
        },

        // Devolve o usuário atual do banco; token adulterado, vencido ou de usuário apagado dá 401.
        async userFromToken(token) {
            const userId = readToken(token);
            const user = userId === null ? null : await userModel.findById(userId);
            if (!user) throw new AuthenticationError();
            return user;
        },

        // Sem ADMIN_TOKEN configurado, ninguém é administrador.
        isAdminToken(received) {
            return Boolean(adminToken && received) && sameSecret(received, adminToken);
        },
    };
}

module.exports = { createAuthService };
