const express = require('express');
const logger = require('./utils/logger');
const UserModel = require('./models/user.model');
const CourseModel = require('./models/course.model');
const EnrollmentModel = require('./models/enrollment.model');
const PaymentModel = require('./models/payment.model');
const AuditLogModel = require('./models/auditLog.model');
const PaymentGatewayService = require('./services/paymentGateway.service');
const CheckoutController = require('./controllers/checkout.controller');
const ReportController = require('./controllers/report.controller');
const UserController = require('./controllers/user.controller');
const { requireAdminToken } = require('./middlewares/auth');
const { errorHandler } = require('./middlewares/errorHandler');
const buildRoutes = require('./routes');

function createApp({ config, db }) {
    const users = new UserModel(db);
    const courses = new CourseModel(db);
    const enrollments = new EnrollmentModel(db);
    const payments = new PaymentModel(db);
    const auditLogs = new AuditLogModel(db);
    const paymentGateway = new PaymentGatewayService({ logger });

    const app = express();
    app.use(express.json());
    app.use(buildRoutes({
        adminGuard: requireAdminToken(config.adminToken),
        checkoutController: new CheckoutController({
            db, users, courses, enrollments, payments, auditLogs, paymentGateway, logger,
        }),
        reportController: new ReportController({ enrollments }),
        userController: new UserController({ users }),
    }));
    app.use(errorHandler);
    return app;
}

module.exports = createApp;
