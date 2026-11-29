const { Router } = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');
const { HTTP_STATUS } = require('../constants');
const { parseCheckoutInput } = require('../validators/checkout.validator');

function checkoutRoutes({ checkoutController }) {
    const router = Router();
    router.post('/', asyncHandler(async (req, res) => {
        const result = await checkoutController.checkout({ ...parseCheckoutInput(req.body), clientIp: req.ip });
        res.status(HTTP_STATUS.OK).json(result);
    }));
    return router;
}

module.exports = checkoutRoutes;
