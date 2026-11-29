const { AppError, NotFoundError, ValidationError } = require('../errors');
const { PAYMENT_STATUS, ERROR_MESSAGES, RESPONSE_MESSAGES } = require('../constants');

class CheckoutController {
    constructor({
        userService, courses, enrollments, payments, auditLogs, paymentGateway, runInTransaction, issueToken, logger,
    }) {
        Object.assign(this, {
            userService, courses, enrollments, payments, auditLogs, paymentGateway, runInTransaction, issueToken, logger,
        });
    }

    async checkout({ name, email, password, courseId, card }) {
        const course = await this.courses.findActiveById(courseId);
        if (!course) throw new NotFoundError(ERROR_MESSAGES.COURSE_NOT_FOUND);

        const existingUserId = await this.userService.identify({ email, password });

        const status = this.paymentGateway.charge(card);
        if (status === PAYMENT_STATUS.DENIED) throw new ValidationError(ERROR_MESSAGES.PAYMENT_DENIED);

        const { userId, enrollmentId } = await this.enroll({ existingUserId, name, email, password, course, status });

        try {
            await this.auditLogs.record(`Checkout curso ${courseId} por ${userId}`);
        } catch (err) {
            this.logger.error(`Falha ao gravar audit log: ${err.message}`);
        }
        return { msg: RESPONSE_MESSAGES.CHECKOUT_SUCCESS, enrollment_id: enrollmentId, token: this.issueToken(userId) };
    }

    // Usuário (se novo), matrícula e pagamento numa única transação: falhou, nada fica gravado.
    async enroll({ existingUserId, name, email, password, course, status }) {
        let stage = ERROR_MESSAGES.ENROLLMENT;
        try {
            const passwordHash = existingUserId ? null : await this.userService.hashNewPassword(password);
            return await this.runInTransaction(async (tx) => {
                const userId = existingUserId
                    ?? await this.userService.register({ name, email, password, passwordHash }, tx);
                const enrollmentId = await this.enrollments.create(userId, course.id, tx);
                stage = ERROR_MESSAGES.PAYMENT;
                await this.payments.create(enrollmentId, course.price, status, tx);
                return { userId, enrollmentId };
            });
        } catch (err) {
            if (err instanceof AppError) throw err;
            this.logger.error(`${stage}: ${err.message}`);
            throw new AppError(stage);
        }
    }
}

module.exports = CheckoutController;
