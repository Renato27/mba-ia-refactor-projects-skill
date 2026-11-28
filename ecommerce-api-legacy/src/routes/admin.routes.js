const { Router } = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');
const { parsePagination } = require('../validators/pagination.validator');

function adminRoutes({ reportController, adminGuard, pagination }) {
    const router = Router();
    router.get('/financial-report', adminGuard, asyncHandler(async (req, res) => {
        res.json(await reportController.financialReport(parsePagination(req.query, pagination)));
    }));
    return router;
}

module.exports = adminRoutes;
