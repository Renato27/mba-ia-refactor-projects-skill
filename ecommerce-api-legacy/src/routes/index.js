const { Router } = require('express');
const checkoutRoutes = require('./checkout.routes');
const adminRoutes = require('./admin.routes');
const userRoutes = require('./user.routes');

function buildRoutes(deps) {
    const router = Router();
    router.use('/api/checkout', checkoutRoutes(deps));
    router.use('/api/admin', adminRoutes(deps));
    router.use('/api/users', userRoutes(deps));
    return router;
}

module.exports = buildRoutes;
