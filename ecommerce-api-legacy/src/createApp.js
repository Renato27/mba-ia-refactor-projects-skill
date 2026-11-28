const express = require('express');
const logger = require('./utils/logger');
const UserModel = require('./models/user.model');
const CourseModel = require('./models/course.model');
const EnrollmentModel = require('./models/enrollment.model');
const PaymentModel = require('./models/payment.model');
const AuditLogModel = require('./models/auditLog.model');
const ReportModel = require('./models/report.model');
const UserService = require('./services/user.service');
const PaymentGatewayService = require('./services/paymentGateway.service');
const CheckoutController = require('./controllers/checkout.controller');
const ReportController = require('./controllers/report.controller');
const UserController = require('./controllers/user.controller');
const { createAuth } = require('./middlewares/auth');
const { signToken } = require('./utils/token');
const { errorHandler } = require('./middlewares/errorHandler');
const buildRoutes = require('./routes');

function createApp({ config, db }) {
    const users = new UserModel(db);
    const userService = new UserService({ users, newUserPassword: config.newUserPassword, logger });
    const auth = createAuth({ adminToken: config.adminToken, secretKey: config.secretKey, users });

    const app = express();
    app.disable('x-powered-by');
    app.use(express.json());
    app.use(buildRoutes({
        adminGuard: auth.requireAdmin,
        userGuard: auth.requireSelfOrAdmin,
        pagination: config.pagination,
        checkoutController: new CheckoutController({
            userService,
            courses: new CourseModel(db),
            enrollments: new EnrollmentModel(db),
            payments: new PaymentModel(db),
            auditLogs: new AuditLogModel(db),
            paymentGateway: new PaymentGatewayService({ logger }),
            runInTransaction: (work) => db.transaction(work),
            issueToken: (userId) => signToken(config.secretKey, userId, config.tokenTtlSeconds),
            logger,
        }),
        reportController: new ReportController({ reports: new ReportModel(db) }),
        userController: new UserController({ users }),
    }));
    app.use(errorHandler);
    return app;
}

module.exports = createApp;
