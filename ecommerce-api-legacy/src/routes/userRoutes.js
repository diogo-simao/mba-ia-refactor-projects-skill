const express = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');

function createUserRoutes(controller) {
    return express.Router().delete('/users/:id', asyncHandler(controller.destroy));
}

module.exports = { createUserRoutes };
