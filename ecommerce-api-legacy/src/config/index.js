const crypto = require('node:crypto');
const { PRODUCTION_ENV, DEVELOPMENT_ENV } = require('../constants');

// Senhas demo: fixtures de desenvolvimento, usadas só fora de produção e só sem a env correspondente.
const DEV_SEED_PASSWORD = '123';
const DEV_NEW_USER_PASSWORD = '123456';
const DEFAULT_PORT = 3000;
const DEFAULT_HOST = '127.0.0.1';
const DEFAULT_PAGE_SIZE = 100;
const MAX_PAGE_SIZE = 500;
const DEFAULT_STUDENTS_PAGE_SIZE = 1000;
const MAX_STUDENTS_PAGE_SIZE = 5000;
const DEFAULT_TOKEN_TTL_SECONDS = 3600;
const DEFAULT_LOGIN_MAX_FAILURES_PER_EMAIL = 5;
const DEFAULT_LOGIN_MAX_FAILURES_PER_IP = 20;
const DEFAULT_LOGIN_WINDOW_SECONDS = 900;
const NEW_USER_PASSWORD_BYTES = 16;
const SECRET_KEY_BYTES = 32;

const randomSecret = (bytes) => crypto.randomBytes(bytes).toString('hex');

function loadConfig(env = process.env) {
    const production = (env.APP_ENV || env.NODE_ENV || DEVELOPMENT_ENV) === PRODUCTION_ENV;
    const devFallback = (value) => (production ? null : value);

    return {
        port: Number(env.PORT) || DEFAULT_PORT,
        host: env.HOST || DEFAULT_HOST,
        databasePath: env.DATABASE_PATH || ':memory:',
        // Sem ADMIN_TOKEN os endpoints administrativos ficam desabilitados (403).
        adminToken: env.ADMIN_TOKEN || null,
        // Em produção sem SEED_USER_PASSWORD o usuário demo não é criado.
        seedPassword: env.SEED_USER_PASSWORD || devFallback(DEV_SEED_PASSWORD),
        // Em produção sem a env, contas registradas sem senha recebem uma senha aleatória irrecuperável.
        newUserPassword: env.NEW_USER_DEFAULT_PASSWORD || devFallback(DEV_NEW_USER_PASSWORD) || randomSecret(NEW_USER_PASSWORD_BYTES),
        usingDevPasswords: !production && !(env.SEED_USER_PASSWORD && env.NEW_USER_DEFAULT_PASSWORD),
        secretKey: env.SECRET_KEY || randomSecret(SECRET_KEY_BYTES),
        secretKeyGenerated: !env.SECRET_KEY,
        tokenTtlSeconds: Number(env.TOKEN_TTL_SECONDS) || DEFAULT_TOKEN_TTL_SECONDS,
        // Falhas de senha no checkout: bloqueio (429) ao passar do limite dentro da janela.
        loginAttempts: {
            maxFailuresPerEmail: Number(env.LOGIN_MAX_FAILURES_PER_EMAIL) || DEFAULT_LOGIN_MAX_FAILURES_PER_EMAIL,
            maxFailuresPerIp: Number(env.LOGIN_MAX_FAILURES_PER_IP) || DEFAULT_LOGIN_MAX_FAILURES_PER_IP,
            windowSeconds: Number(env.LOGIN_WINDOW_SECONDS) || DEFAULT_LOGIN_WINDOW_SECONDS,
        },
        pagination: {
            defaultLimit: Number(env.DEFAULT_PAGE_SIZE) || DEFAULT_PAGE_SIZE,
            maxLimit: Number(env.MAX_PAGE_SIZE) || MAX_PAGE_SIZE,
            defaultStudentsLimit: Number(env.DEFAULT_STUDENTS_PAGE_SIZE) || DEFAULT_STUDENTS_PAGE_SIZE,
            maxStudentsLimit: Number(env.MAX_STUDENTS_PAGE_SIZE) || MAX_STUDENTS_PAGE_SIZE,
        },
    };
}

module.exports = { loadConfig };
