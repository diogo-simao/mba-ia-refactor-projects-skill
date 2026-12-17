const express = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');

function createCheckoutRoutes(controller) {
    return express.Router().post('/checkout', asyncHandler(controller.create));
}

module.exports = { createCheckoutRoutes };
