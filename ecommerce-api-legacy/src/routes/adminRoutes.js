const express = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');
const { requireAdmin } = require('../middlewares/requireAdmin');

function createAdminRoutes(controller, { adminToken }) {
    return express.Router().get('/admin/financial-report', requireAdmin(adminToken), asyncHandler(controller.show));
}

module.exports = { createAdminRoutes };
