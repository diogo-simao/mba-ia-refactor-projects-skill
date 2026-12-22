function createFinancialReportController({ financialReportService }) {
    return {
        async show(req, res) {
            res.json(await financialReportService.build());
        },
    };
}

module.exports = { createFinancialReportController };
