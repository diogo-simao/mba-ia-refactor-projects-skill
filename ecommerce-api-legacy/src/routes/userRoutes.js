const express = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');

// Dono do registro (Bearer) ou administrador (X-Admin-Token).
function createUserRoutes({ controller, auth }) {
    return express.Router()
        .delete('/users/:id', auth.requireSelfOrAdmin('id'), asyncHandler(controller.remove));
}

module.exports = { createUserRoutes };
