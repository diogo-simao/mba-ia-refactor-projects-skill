const { randomBytes, scrypt, timingSafeEqual } = require('node:crypto');
const { promisify } = require('node:util');

const scryptAsync = promisify(scrypt);
const SALT_BYTES = 16;
const KEY_BYTES = 64;
const PREFIX = 'scrypt';

async function hashPassword(password) {
    const salt = randomBytes(SALT_BYTES);
    const key = await scryptAsync(password, salt, KEY_BYTES);
    return `${PREFIX}$${salt.toString('base64')}$${key.toString('base64')}`;
}

// Conta criada sem senha: grava o hash de um valor aleatório, que ninguém conhece.
function hashUnusablePassword() {
    return hashPassword(randomBytes(32).toString('base64'));
}

async function verifyPassword(password, stored) {
    const [prefix, saltText, keyText] = String(stored || '').split('$');
    if (prefix !== PREFIX || !saltText || !keyText) return false;
    const expected = Buffer.from(keyText, 'base64');
    const actual = await scryptAsync(password, Buffer.from(saltText, 'base64'), expected.length);
    return timingSafeEqual(actual, expected);
}

module.exports = { hashPassword, hashUnusablePassword, verifyPassword };
