const { AppError, NotFoundError, ValidationError, UnauthorizedError, TooManyRequestsError } = require('../errors');
const { PAYMENT_STATUS, ERROR_MESSAGES, RESPONSE_MESSAGES } = require('../constants');

class CheckoutController {
    constructor({
        userService, courses, enrollments, payments, auditLogs, paymentGateway, runInTransaction, issueToken, logger,
        attempts, attemptLimits,
    }) {
        Object.assign(this, {
            userService, courses, enrollments, payments, auditLogs, paymentGateway, runInTransaction, issueToken, logger,
            attempts, attemptLimits,
        });
    }

    // Só falhas de senha contam: requisições válidas nunca são limitadas.
    // O bloqueio por e-mail também vale para quem digita o e-mail de outra pessoa (troca: protege a conta contra força bruta).
    async checkout(input) {
        const limits = [
            { key: `email:${input.email.toLowerCase()}`, max: this.attemptLimits.perEmail },
            { key: `ip:${input.clientIp}`, max: this.attemptLimits.perIp },
        ];
        if (limits.some(({ key, max }) => this.attempts.count(key) >= max)) {
            throw new TooManyRequestsError(ERROR_MESSAGES.TOO_MANY_REQUESTS);
        }
        try {
            const result = await this.process(input);
            this.attempts.reset(limits[0].key);
            return result;
        } catch (err) {
            if (err instanceof UnauthorizedError) limits.forEach(({ key }) => this.attempts.fail(key));
            throw err;
        }
    }

    async process({ name, email, password, courseId, card }) {
        const course = await this.courses.findActiveById(courseId);
        if (!course) throw new NotFoundError(ERROR_MESSAGES.COURSE_NOT_FOUND);

        const existingUserId = await this.userService.identify({ email, password });

        const status = this.paymentGateway.charge(card);
        if (status === PAYMENT_STATUS.DENIED) throw new ValidationError(ERROR_MESSAGES.PAYMENT_DENIED);

        const { userId, enrollmentId } = await this.enroll({ existingUserId, name, email, password, course, status, card });
        return { msg: RESPONSE_MESSAGES.CHECKOUT_SUCCESS, enrollment_id: enrollmentId, token: this.issueToken(userId) };
    }

    // Usuário (se novo), matrícula, pagamento e audit log numa única transação: falhou, nada fica gravado.
    // A cobrança já foi aprovada fora da transação (não segura a conexão única durante o gateway), então
    // qualquer falha aqui estorna a cobrança.
    async enroll({ existingUserId, name, email, password, course, status, card }) {
        let stage = ERROR_MESSAGES.ENROLLMENT;
        try {
            const passwordHash = existingUserId ? null : await this.userService.hashNewPassword(password);
            return await this.runInTransaction(async (tx) => {
                const userId = existingUserId
                    ?? await this.userService.register({ name, email, password, passwordHash }, tx);
                const enrollmentId = await this.enrollments.create(userId, course.id, tx);
                stage = ERROR_MESSAGES.PAYMENT;
                await this.payments.create(enrollmentId, course.price, status, tx);
                await this.auditLogs.record(`Checkout curso ${course.id} por ${userId}`, tx);
                return { userId, enrollmentId };
            });
        } catch (err) {
            await this.refund(card);
            if (err instanceof AppError) throw err;
            this.logger.error(`${stage}: ${err.message}`);
            throw new AppError(stage);
        }
    }

    async refund(card) {
        try {
            await this.paymentGateway.refund(card);
        } catch (err) {
            this.logger.error(`Falha ao estornar cobrança aprovada: ${err.message}`);
        }
    }
}

module.exports = CheckoutController;
