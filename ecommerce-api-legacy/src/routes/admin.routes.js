const { Router } = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');
const { parsePagination } = require('../validators/pagination.validator');

function adminRoutes({ reportController, adminGuard }) {
    const router = Router();
    router.get('/financial-report', adminGuard, asyncHandler(async (req, res) => {
        res.json(await reportController.financialReport(parsePagination(req.query)));
    }));
    return router;
}

module.exports = adminRoutes;
