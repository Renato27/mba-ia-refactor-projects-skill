const { PAYMENT_STATUS, APPROVED_CARD_PREFIX } = require('../constants');

class PaymentGatewayService {
    constructor({ logger }) { this.logger = logger; }

    charge(card) {
        this.logger.info(`Processando cartão final ${card.slice(-4)}`);
        return card.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
    }
}

module.exports = PaymentGatewayService;
