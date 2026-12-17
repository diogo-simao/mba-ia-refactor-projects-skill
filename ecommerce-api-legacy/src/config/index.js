const DEFAULT_PORT = 3000;

function loadConfig(env = process.env) {
    const port = Number.parseInt(env.PORT, 10);

    return {
        port: Number.isInteger(port) && port > 0 ? port : DEFAULT_PORT,
        adminToken: env.ADMIN_TOKEN || null,
        logLevel: env.LOG_LEVEL || 'info',
        databaseFile: ':memory:',
    };
}

module.exports = { loadConfig };
