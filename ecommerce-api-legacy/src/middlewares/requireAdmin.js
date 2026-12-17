const { createHash, timingSafeEqual } = require('node:crypto');
const { ForbiddenError } = require('../errors');

const digest = (value) => createHash('sha256').update(value).digest();

/** Exige `X-Admin-Token` igual a ADMIN_TOKEN. Sem ADMIN_TOKEN configurado, a rota fica bloqueada. */
const requireAdmin = (adminToken) => (req, res, next) => {
    const received = req.get('X-Admin-Token') || '';
    if (!adminToken || !timingSafeEqual(digest(received), digest(adminToken))) {
        return next(new ForbiddenError());
    }
    next();
};

module.exports = { requireAdmin };
