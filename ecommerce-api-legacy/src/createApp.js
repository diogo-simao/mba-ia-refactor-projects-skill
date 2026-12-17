const express = require('express');
const passwords = require('./lib/password');
const { createUserModel } = require('./models/userModel');
const { createCourseModel } = require('./models/courseModel');
const { createEnrollmentModel } = require('./models/enrollmentModel');
const { createPaymentModel } = require('./models/paymentModel');
const { createAuditLogModel } = require('./models/auditLogModel');
const { createPaymentGateway } = require('./services/paymentGateway');
const { createCheckoutService } = require('./services/checkoutService');
const { createFinancialReportService } = require('./services/financialReportService');
const { createUserService } = require('./services/userService');
const { createCheckoutController } = require('./controllers/checkoutController');
const { createFinancialReportController } = require('./controllers/financialReportController');
const { createUserController } = require('./controllers/userController');
const { createApiRoutes } = require('./routes');
const { createErrorHandler } = require('./middlewares/errorHandler');

/** Monta a aplicação Express a partir das dependências recebidas (composition root). */
function createApp({ db, config, logger, paymentGateway = createPaymentGateway({ logger }) }) {
    const models = {
        userModel: createUserModel(db),
        courseModel: createCourseModel(db),
        enrollmentModel: createEnrollmentModel(db),
        paymentModel: createPaymentModel(db),
        auditLogModel: createAuditLogModel(db),
    };

    const checkoutService = createCheckoutService({ db, ...models, paymentGateway, passwords, logger });
    const financialReportService = createFinancialReportService({ db, ...models });
    const userService = createUserService({ db, ...models });

    const controllers = {
        checkout: createCheckoutController({ checkoutService }),
        financialReport: createFinancialReportController({ financialReportService }),
        user: createUserController({ userService }),
    };

    const app = express();
    app.use(express.json());
    app.use('/api', createApiRoutes(controllers, { adminToken: config.adminToken }));
    app.use(createErrorHandler(logger));
    return app;
}

module.exports = { createApp };
