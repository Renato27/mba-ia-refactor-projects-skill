const { Router } = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');

function userRoutes({ userController, adminGuard }) {
    const router = Router();
    router.delete('/:id', adminGuard, asyncHandler(async (req, res) => {
        await userController.remove(req.params.id);
        res.send('Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.');
    }));
    return router;
}

module.exports = userRoutes;
