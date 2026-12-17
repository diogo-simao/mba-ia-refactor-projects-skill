const { PAYMENT_STATUS } = require('../models/paymentModel');

/** Gateway simulado: cartões que começam com este prefixo são aprovados. */
const APPROVED_CARD_PREFIX = '4';
const VISIBLE_CARD_DIGITS = 4;

function createPaymentGateway({ logger }) {
    return {
        charge({ cardNumber, amount }) {
            logger.info('Processando pagamento de %s no cartão final %s', amount, cardNumber.slice(-VISIBLE_CARD_DIGITS));
            return cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
        },
    };
}

module.exports = { createPaymentGateway };
