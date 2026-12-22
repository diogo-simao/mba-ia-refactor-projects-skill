const { ValidationError } = require('../errors');
const { isNonEmptyString } = require('./validation');

function createAuthController({ authService }) {
    return {
        async login(req, res) {
            const { email, password } = req.body || {};
            if (!isNonEmptyString(email) || !isNonEmptyString(password)) throw new ValidationError();
            res.json({ token: await authService.login(email, password) });
        },
    };
}

module.exports = { createAuthController };
