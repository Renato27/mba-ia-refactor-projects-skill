const { loadConfig } = require('./config');
const { Database, initSchema } = require('./database');
const { seedDemoData } = require('./database/seed');
const createApp = require('./createApp');
const logger = require('./utils/logger');
const { APP_NAME } = require('./constants');

async function main() {
    const config = loadConfig();
    const db = new Database(config.databasePath);
    await initSchema(db);
    await seedDemoData(db, config);

    if (!config.adminToken) logger.warn('ADMIN_TOKEN não definido: endpoints administrativos desabilitados');

    if (config.usingDevPasswords) {
        logger.warn('SEED_USER_PASSWORD/NEW_USER_DEFAULT_PASSWORD não definidas: usando senhas padrão de desenvolvimento');
    }
    if (!config.seedPassword) logger.warn('SEED_USER_PASSWORD não definida em produção: usuário demo não criado');
    if (config.secretKeyGenerated) logger.warn('SECRET_KEY não definida: tokens de usuário valem só até reiniciar');

    createApp({ config, db }).listen(config.port, config.host, () => {
        logger.info(`${APP_NAME} rodando na porta ${config.port}...`);
    });
}

main().catch((err) => {
    logger.error(err.stack || String(err));
    process.exit(1);
});
