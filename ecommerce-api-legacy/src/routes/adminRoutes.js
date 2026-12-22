const express = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');

// Administrador (X-Admin-Token).
function createAdminRoutes({ controller, auth }) {
    return express.Router()
        .get('/admin/financial-report', auth.requireAdmin, asyncHandler(controller.show));
}

module.exports = { createAdminRoutes };
