const { STATUS_CODES } = require('node:http');
const { AppError } = require('../errors');

/** Tratador central: registra o detalhe no log e responde em texto puro, como a API sempre fez. */
const createErrorHandler = (logger) => (err, req, res, next) => {
    if (res.headersSent) return next(err);

    if (err instanceof AppError) {
        if (err.statusCode >= 500) logger.error('%s %s: %s', req.method, req.path, err.message, err.cause || '');
        return res.status(err.statusCode).send(err.message);
    }

    // Erros do express.json (JSON malformado, corpo grande demais, charset inválido)
    if (err.expose && err.status >= 400 && err.status < 500) {
        logger.warn('%s %s: corpo recusado (%s)', req.method, req.path, err.message);
        return res.status(err.status).send(err.status === 400 ? 'Bad Request' : STATUS_CODES[err.status]);
    }

    logger.error('%s %s: erro não tratado', req.method, req.path, err);
    res.status(500).send('Erro interno');
};

module.exports = { createErrorHandler };
