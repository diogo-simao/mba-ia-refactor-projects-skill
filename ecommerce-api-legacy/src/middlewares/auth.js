const { AuthenticationError, ForbiddenError } = require('../errors');
const { asyncHandler } = require('./asyncHandler');

const ADMIN_HEADER = 'X-Admin-Token';

function bearerToken(req) {
    const [scheme, token] = (req.get('Authorization') || '').split(' ');
    return scheme === 'Bearer' && token ? token : null;
}

function createAuthMiddlewares(authService) {
    const isAdmin = (req) => authService.isAdminToken(req.get(ADMIN_HEADER));

    async function currentUser(req) {
        const token = bearerToken(req);
        if (!token) throw new AuthenticationError();
        return authService.userFromToken(token);
    }

    return {
        // Identificação opcional: sem credencial a requisição segue anônima;
        // um Authorization enviado e inválido é recusado com 401.
        identify: asyncHandler(async (req, res, next) => {
            const user = req.get('Authorization') ? await currentUser(req) : null;
            req.requester = { userId: user ? user.id : null, isAdmin: isAdmin(req) };
            next();
        }),

        requireAdmin: (req, res, next) => (isAdmin(req) ? next() : next(new ForbiddenError())),

        requireSelfOrAdmin: (param) => asyncHandler(async (req, res, next) => {
            if (isAdmin(req)) return next();
            const user = await currentUser(req);
            if (String(user.id) !== req.params[param]) throw new ForbiddenError();
            next();
        }),
    };
}

module.exports = { createAuthMiddlewares };
