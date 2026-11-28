const { loadConfig } = require('./config');
const { Database, initSchema } = require('./database');
const createApp = require('./createApp');
const logger = require('./utils/logger');

async function main() {
    const config = loadConfig();
    const db = new Database(config.databasePath);
    await initSchema(db, config);

    if (!config.adminToken) logger.warn('ADMIN_TOKEN não definido: endpoints administrativos desabilitados');

    createApp({ config, db }).listen(config.port, () => {
        logger.info(`Frankenstein LMS rodando na porta ${config.port}...`);
    });
}

main().catch((err) => {
    logger.error(err.stack || String(err));
    process.exit(1);
});
