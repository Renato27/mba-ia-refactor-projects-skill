const { Router } = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');
const { RESPONSE_MESSAGES } = require('../constants');
const { parseUserId } = require('../validators/user.validator');

function userRoutes({ userController, userGuard }) {
    const router = Router();
    router.delete('/:id', userGuard, asyncHandler(async (req, res) => {
        await userController.remove(parseUserId(req.params.id));
        res.send(RESPONSE_MESSAGES.USER_DELETED);
    }));
    return router;
}

module.exports = userRoutes;
