const { PAYMENT_STATUS, APPROVED_CARD_PREFIX, CARD_LOG_DIGITS } = require('../constants');

class PaymentGatewayService {
    constructor({ logger }) { this.logger = logger; }

    charge(card) {
        this.logger.info(`Processando cartão final ${card.slice(-CARD_LOG_DIGITS)}`);
        return card.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
    }

    // Gateway simulado: sem API de estorno, só registra. Num gateway real, chamaria o estorno/void da cobrança.
    refund(card) {
        this.logger.info(`Estornando cobrança do cartão final ${card.slice(-CARD_LOG_DIGITS)}`);
    }
}

module.exports = PaymentGatewayService;
