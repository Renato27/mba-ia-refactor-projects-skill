const { Router } = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');
const { parseUserId } = require('../validators/user.validator');

function userRoutes({ userController, userGuard }) {
    const router = Router();
    router.delete('/:id', userGuard, asyncHandler(async (req, res) => {
        await userController.remove(parseUserId(req.params.id));
        res.send('Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.');
    }));
    return router;
}

module.exports = userRoutes;
