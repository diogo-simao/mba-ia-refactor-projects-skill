const { ValidationError } = require('../errors');

function createCheckoutController({ checkoutService }) {
    return {
        async create(req, res) {
            const { usr, eml, pwd, c_id: courseId, card } = req.body || {};
            if (!usr || !eml || !courseId || !card) throw new ValidationError();

            const enrollmentId = await checkoutService.checkout({
                name: usr,
                email: eml,
                password: pwd,
                courseId,
                cardNumber: card,
            });
            res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
        },
    };
}

module.exports = { createCheckoutController };
