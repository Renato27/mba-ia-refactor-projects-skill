const { Router } = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');
const { parseCheckoutInput } = require('../validators/checkout.validator');

function checkoutRoutes({ checkoutController }) {
    const router = Router();
    router.post('/', asyncHandler(async (req, res) => {
        const result = await checkoutController.checkout(parseCheckoutInput(req.body));
        res.status(200).json(result);
    }));
    return router;
}

module.exports = checkoutRoutes;
