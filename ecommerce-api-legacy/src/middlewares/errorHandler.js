const { STATUS_CODES } = require('node:http');
const { AppError } = require('../errors');

const MALFORMED_REQUEST_MESSAGE = 'Bad Request';
const UNEXPECTED_ERROR_MESSAGE = 'Erro interno';

// Tratador central: respostas em texto puro, como o restante da API, e nunca com stack trace.
function createErrorHandler(logger) {
    // eslint-disable-next-line no-unused-vars
    return (err, req, res, next) => {
        if (err instanceof AppError) {
            if (err.status >= 500) logger.error(`${req.method} ${req.path}: ${err.message}`, err.cause || err);
            return res.status(err.status).send(err.message);
        }

        // Erros do próprio Express, como JSON malformado (400) ou corpo grande demais (413).
        if (Number.isInteger(err.status) && err.status >= 400 && err.status < 500) {
            return res.status(err.status).send(err.status === 400 ? MALFORMED_REQUEST_MESSAGE : STATUS_CODES[err.status]);
        }

        logger.error(`${req.method} ${req.path}: erro não tratado`, err);
        return res.status(500).send(UNEXPECTED_ERROR_MESSAGE);
    };
}

module.exports = { createErrorHandler };
