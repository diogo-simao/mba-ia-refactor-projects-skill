const express = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');

// E-mail novo: público. E-mail já cadastrado: dono (Bearer) ou administrador, conferido no service.
function createCheckoutRoutes({ controller, auth }) {
    return express.Router()
        .post('/checkout', auth.identify, asyncHandler(controller.checkout));
}

module.exports = { createCheckoutRoutes };
