const { AppError, NotFoundError, UnauthorizedError, ValidationError } = require('../errors');
const { PAYMENT_STATUS, DEFAULT_NEW_USER_PASSWORD } = require('../constants');
const { hashPassword, verifyPassword } = require('../utils/password');

class CheckoutController {
    constructor({ db, users, courses, enrollments, payments, auditLogs, paymentGateway, logger }) {
        Object.assign(this, { db, users, courses, enrollments, payments, auditLogs, paymentGateway, logger });
    }

    async checkout({ name, email, password, courseId, card }) {
        const course = await this.courses.findActiveById(courseId);
        if (!course) throw new NotFoundError('Curso não encontrado');

        const existing = await this.users.findByEmail(email);
        const userId = existing
            ? await this.authenticate(existing, password)
            : await this.register({ name, email, password });

        const status = this.paymentGateway.charge(card);
        if (status === PAYMENT_STATUS.DENIED) throw new ValidationError('Pagamento recusado');

        const enrollmentId = await this.enroll({ userId, course, status });

        try {
            await this.auditLogs.record(`Checkout curso ${courseId} por ${userId}`);
        } catch (err) {
            this.logger.error(`Falha ao gravar audit log: ${err.message}`);
        }
        return { msg: 'Sucesso', enrollment_id: enrollmentId };
    }

    async authenticate(user, password) {
        if (!password || !(await verifyPassword(password, user.pass))) {
            throw new UnauthorizedError('Credenciais inválidas');
        }
        return user.id;
    }

    async register({ name, email, password }) {
        const passwordHash = await hashPassword(password || DEFAULT_NEW_USER_PASSWORD);
        try {
            return await this.users.create({ name, email, passwordHash });
        } catch (err) {
            this.logger.error(`Falha ao criar usuário: ${err.message}`);
            throw new AppError('Erro ao criar usuário');
        }
    }

    async enroll({ userId, course, status }) {
        let stage = 'Erro Matrícula';
        try {
            return await this.db.transaction(async () => {
                const enrollmentId = await this.enrollments.create(userId, course.id);
                stage = 'Erro Pagamento';
                await this.payments.create(enrollmentId, course.price, status);
                return enrollmentId;
            });
        } catch (err) {
            this.logger.error(`${stage}: ${err.message}`);
            throw new AppError(stage);
        }
    }
}

module.exports = CheckoutController;
