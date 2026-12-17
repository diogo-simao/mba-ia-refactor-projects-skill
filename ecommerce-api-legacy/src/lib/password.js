const crypto = require('node:crypto');
const { promisify } = require('node:util');

const scrypt = promisify(crypto.scrypt);
const SALT_BYTES = 16;
const KEY_LENGTH = 64;
const RANDOM_SECRET_BYTES = 32;

/** Gera "scrypt$<salt>$<hash>" a partir de uma string ou Buffer. */
async function hashPassword(secret) {
    const salt = crypto.randomBytes(SALT_BYTES);
    const key = await scrypt(secret, salt, KEY_LENGTH);
    return `scrypt$${salt.toString('hex')}$${key.toString('hex')}`;
}

/** Valor aleatório para contas criadas sem senha: ninguém conhece a senha resultante. */
function randomSecret() {
    return crypto.randomBytes(RANDOM_SECRET_BYTES).toString('hex');
}

module.exports = { hashPassword, randomSecret };
