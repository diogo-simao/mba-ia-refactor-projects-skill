const { ValidationError } = require('../errors');
const { isNonEmptyString, toId } = require('./validation');

// Campos do contrato: usr, eml, pwd (opcional), c_id e card.
function readCheckoutRequest(body = {}) {
    const { usr, eml, pwd, c_id: courseId, card } = body;
    if (!usr || !eml || !courseId || !card) throw new ValidationError();
    if (!isNonEmptyString(usr) || !isNonEmptyString(eml) || !isNonEmptyString(card)) throw new ValidationError();
    if (pwd && typeof pwd !== 'string') throw new ValidationError();

    // c_id que não é um id válido segue como "não encontrado" (404), como antes.
    return { name: usr, email: eml, password: pwd || null, courseId: toId(courseId), cardNumber: card };
}

function createCheckoutController({ checkoutService }) {
    return {
        async checkout(req, res) {
            const input = readCheckoutRequest(req.body);
            const { enrollmentId } = await checkoutService.checkout({ ...input, requester: req.requester });
            res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
        },
    };
}

module.exports = { createCheckoutController };
