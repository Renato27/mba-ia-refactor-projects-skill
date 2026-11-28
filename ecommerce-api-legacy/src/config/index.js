function loadConfig(env = process.env) {
    return {
        port: Number(env.PORT) || 3000,
        databasePath: env.DATABASE_PATH || ':memory:',
        // Sem ADMIN_TOKEN os endpoints administrativos ficam desabilitados (403).
        adminToken: env.ADMIN_TOKEN || null,
        seedPassword: env.SEED_USER_PASSWORD || '123',
    };
}

module.exports = { loadConfig };
