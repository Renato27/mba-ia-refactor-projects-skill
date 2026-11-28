const crypto = require('node:crypto');
const { MS_PER_SECOND } = require('../constants');

const mac = (secret, payload) => crypto.createHmac('sha256', secret).update(payload).digest('hex');

// Token assinado: `<userId>.<expiraEmSegundos>.<hmac>`.
function signToken(secret, userId, ttlSeconds, nowMs = Date.now()) {
    const payload = `${userId}.${Math.floor(nowMs / MS_PER_SECOND) + ttlSeconds}`;
    return `${payload}.${mac(secret, payload)}`;
}

// Devolve o id do usuário ou null (assinatura inválida ou token expirado).
function verifyToken(secret, token, nowMs = Date.now()) {
    const [userId, expires, signature] = String(token).split('.');
    if (!/^\d+$/.test(userId || '') || !/^\d+$/.test(expires || '') || !signature) return null;
    const expected = Buffer.from(mac(secret, `${userId}.${expires}`));
    const supplied = Buffer.from(signature);
    if (supplied.length !== expected.length || !crypto.timingSafeEqual(supplied, expected)) return null;
    return Number(expires) > nowMs / MS_PER_SECOND ? Number(userId) : null;
}

module.exports = { signToken, verifyToken };
