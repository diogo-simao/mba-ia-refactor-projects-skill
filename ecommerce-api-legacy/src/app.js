const { loadConfig } = require('./config');
const { createLogger } = require('./lib/logger');
const { createApp } = require('./createApp');

async function main() {
    const config = loadConfig();
    const logger = createLogger(config.logLevel);
    const { app } = await createApp(config, logger);

    app.listen(config.port, () => {
        logger.info(`Frankenstein LMS rodando na porta ${config.port}...`);
    });
}

main().catch((error) => {
    console.error('Falha ao iniciar a aplicação', error);
    process.exit(1);
});
