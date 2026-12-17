const express = require('express');
const { createCheckoutRoutes } = require('./checkoutRoutes');
const { createAdminRoutes } = require('./adminRoutes');
const { createUserRoutes } = require('./userRoutes');

/** Todas as rotas da API, sob o prefixo /api. */
function createApiRoutes(controllers, { adminToken }) {
    return express.Router()
        .use(createCheckoutRoutes(controllers.checkout))
        .use(createAdminRoutes(controllers.financialReport, { adminToken }))
        .use(createUserRoutes(controllers.user));
}

module.exports = { createApiRoutes };
