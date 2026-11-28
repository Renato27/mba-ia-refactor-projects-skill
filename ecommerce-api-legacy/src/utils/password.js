const crypto = require('node:crypto');
const { promisify } = require('node:util');

const scrypt = promisify(crypto.scrypt);
const PREFIX = 'scrypt$';
const KEY_LENGTH = 64;
const SALT_BYTES = 16;

async function hashPassword(password) {
    const salt = crypto.randomBytes(SALT_BYTES);
    const hash = await scrypt(password, salt, KEY_LENGTH);
    return `${PREFIX}${salt.toString('hex')}$${hash.toString('hex')}`;
}

async function verifyPassword(password, stored) {
    if (typeof stored !== 'string' || !stored.startsWith(PREFIX)) return false;
    const [, saltHex, hashHex] = stored.split('$');
    const expected = Buffer.from(hashHex, 'hex');
    const actual = await scrypt(password, Buffer.from(saltHex, 'hex'), expected.length);
    return crypto.timingSafeEqual(actual, expected);
}

module.exports = { hashPassword, verifyPassword };
