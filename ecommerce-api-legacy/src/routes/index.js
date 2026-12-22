const express = require('express');
const { createAuthRoutes } = require('./authRoutes');
const { createCheckoutRoutes } = require('./checkoutRoutes');
const { createAdminRoutes } = require('./adminRoutes');
const { createUserRoutes } = require('./userRoutes');

function createRoutes({ controllers, auth }) {
    return express.Router()
        .use(createAuthRoutes({ controller: controllers.auth }))
        .use(createCheckoutRoutes({ controller: controllers.checkout, auth }))
        .use(createAdminRoutes({ controller: controllers.financialReport, auth }))
        .use(createUserRoutes({ controller: controllers.user, auth }));
}

module.exports = { createRoutes };
