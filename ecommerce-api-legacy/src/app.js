const { loadConfig } = require('./config');
const { createLogger } = require('./lib/logger');
const { hashPassword } = require('./lib/password');
const { openDatabase } = require('./database/connection');
const { initializeDatabase } = require('./database/schema');
const { createApp } = require('./createApp');

async function main() {
    const config = loadConfig();
    const logger = createLogger(config.logLevel);

    if (!config.adminToken) {
        logger.warn('ADMIN_TOKEN não definido: /api/admin/financial-report responderá 403 a todas as chamadas');
    }

    const db = await openDatabase(config.databaseFile);
    await initializeDatabase(db, { hashPassword });

    const server = createApp({ db, config, logger }).listen(config.port, () => {
        logger.info(`LMS API rodando na porta ${config.port}...`);
    });

    const shutdown = (signal) => {
        logger.info(`${signal} recebido, encerrando`);
        server.close(() => db.close().finally(() => process.exit(0)));
    };
    process.once('SIGTERM', shutdown);
    process.once('SIGINT', shutdown);
}

main().catch((error) => {
    process.stderr.write(`Falha ao iniciar a aplicação: ${error.stack}\n`);
    process.exit(1);
});
