const { randomBytes } = require('node:crypto');
const express = require('express');
const { openDatabase } = require('./database/connection');
const { initializeDatabase } = require('./database/schema');
const { createUserModel } = require('./models/userModel');
const { createCourseModel } = require('./models/courseModel');
const { createEnrollmentModel } = require('./models/enrollmentModel');
const { createPaymentModel } = require('./models/paymentModel');
const { createAuditLogModel } = require('./models/auditLogModel');
const { createPaymentGateway } = require('./services/paymentGateway');
const { createAuthService } = require('./services/authService');
const { createCheckoutService } = require('./services/checkoutService');
const { createFinancialReportService } = require('./services/financialReportService');
const { createUserService } = require('./services/userService');
const { createAuthController } = require('./controllers/authController');
const { createCheckoutController } = require('./controllers/checkoutController');
const { createFinancialReportController } = require('./controllers/financialReportController');
const { createUserController } = require('./controllers/userController');
const { createAuthMiddlewares } = require('./middlewares/auth');
const { createErrorHandler } = require('./middlewares/errorHandler');
const { createRoutes } = require('./routes');

function resolveAuthSecret(config, logger) {
    if (config.authSecret) return config.authSecret;
    logger.warn('AUTH_SECRET não definida: usando uma chave aleatória; os tokens deixam de valer no restart');
    return randomBytes(32).toString('hex');
}

// Composition root: cria as dependências uma vez e injeta em cada camada.
async function createApp(config, logger) {
    const db = await openDatabase(config.dbPath);
    await initializeDatabase(db);

    const models = {
        userModel: createUserModel(db),
        courseModel: createCourseModel(db),
        enrollmentModel: createEnrollmentModel(db),
        paymentModel: createPaymentModel(db),
        auditLogModel: createAuditLogModel(db),
    };
    if (!config.adminToken) logger.warn('ADMIN_TOKEN não definido: as rotas de administrador ficam bloqueadas');

    const authService = createAuthService({
        secret: resolveAuthSecret(config, logger),
        ttlSeconds: config.authTokenTtlSeconds,
        adminToken: config.adminToken,
        userModel: models.userModel,
    });
    const paymentGateway = createPaymentGateway({ apiKey: config.paymentGatewayKey, logger });

    const controllers = {
        auth: createAuthController({ authService }),
        checkout: createCheckoutController({
            checkoutService: createCheckoutService({ db, ...models, paymentGateway }),
        }),
        financialReport: createFinancialReportController({
            financialReportService: createFinancialReportService({ db, courseModel: models.courseModel }),
        }),
        user: createUserController({ userService: createUserService({ db, userModel: models.userModel }) }),
    };

    const app = express();
    app.disable('x-powered-by');
    app.use(express.json());
    app.use('/api', createRoutes({ controllers, auth: createAuthMiddlewares(authService) }));
    app.use(createErrorHandler(logger));

    return { app, db };
}

module.exports = { createApp };
