const express = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');

// Acesso público.
function createAuthRoutes({ controller }) {
    return express.Router()
        .post('/login', asyncHandler(controller.login));
}

module.exports = { createAuthRoutes };
