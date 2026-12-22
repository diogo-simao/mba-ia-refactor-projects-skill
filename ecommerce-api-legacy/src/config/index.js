const DEFAULT_PORT = 3000;
const DEFAULT_TOKEN_TTL_SECONDS = 3600;

function toPositiveInteger(value, fallback) {
    const parsed = Number(value);
    return Number.isInteger(parsed) && parsed > 0 ? parsed : fallback;
}

function loadConfig(env = process.env) {
    return {
        port: toPositiveInteger(env.PORT, DEFAULT_PORT),
        dbPath: env.DB_PATH || ':memory:',
        logLevel: env.LOG_LEVEL || 'info',
        authSecret: env.AUTH_SECRET || null,
        authTokenTtlSeconds: toPositiveInteger(env.AUTH_TOKEN_TTL_SECONDS, DEFAULT_TOKEN_TTL_SECONDS),
        adminToken: env.ADMIN_TOKEN || null,
        paymentGatewayKey: env.PAYMENT_GATEWAY_KEY || null,
    };
}

module.exports = { loadConfig };
