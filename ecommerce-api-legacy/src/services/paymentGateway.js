const { PAYMENT_STATUS } = require('../models/paymentModel');

// Simulador do gateway: cartões que começam com este prefixo são aprovados.
const APPROVED_CARD_PREFIX = '4';
const VISIBLE_CARD_DIGITS = 4;

function createPaymentGateway({ apiKey, logger }) {
    if (!apiKey) logger.warn('PAYMENT_GATEWAY_KEY não definida: o gateway roda só como simulador');

    return {
        charge({ cardNumber, amount }) {
            logger.info(`Processando cartão final ${cardNumber.slice(-VISIBLE_CARD_DIGITS)} no valor ${amount}`);
            return cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
        },
    };
}

module.exports = { createPaymentGateway };
