const { AppError, NotFoundError, ValidationError } = require('../errors');
const { PAYMENT_STATUS, ERROR_MESSAGES } = require('../constants');

class CheckoutController {
    constructor({
        userController, courses, enrollments, payments, auditLogs, paymentGateway, runInTransaction, issueToken, logger,
    }) {
        Object.assign(this, {
            userController, courses, enrollments, payments, auditLogs, paymentGateway, runInTransaction, issueToken, logger,
        });
    }

    async checkout({ name, email, password, courseId, card }) {
        const course = await this.courses.findActiveById(courseId);
        if (!course) throw new NotFoundError('Curso não encontrado');

        const existingUserId = await this.userController.identify({ email, password });

        const status = this.paymentGateway.charge(card);
        if (status === PAYMENT_STATUS.DENIED) throw new ValidationError('Pagamento recusado');

        const { userId, enrollmentId } = await this.enroll({ existingUserId, name, email, password, course, status });

        try {
            await this.auditLogs.record(`Checkout curso ${courseId} por ${userId}`);
        } catch (err) {
            this.logger.error(`Falha ao gravar audit log: ${err.message}`);
        }
        return { msg: 'Sucesso', enrollment_id: enrollmentId, token: this.issueToken(userId) };
    }

    // Usuário (se novo), matrícula e pagamento numa única transação: falhou, nada fica gravado.
    async enroll({ existingUserId, name, email, password, course, status }) {
        let stage = ERROR_MESSAGES.ENROLLMENT;
        try {
            return await this.runInTransaction(async (tx) => {
                const userId = existingUserId
                    ?? await this.userController.register({ name, email, password }, tx);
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
