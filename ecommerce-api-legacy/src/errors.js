/** Erros da aplicação. O tratador central traduz `statusCode` e devolve `message` em texto puro. */
class AppError extends Error {
    constructor(message, statusCode, options) {
        super(message, options);
        this.name = this.constructor.name;
        this.statusCode = statusCode;
    }
}

class ValidationError extends AppError {
    constructor(message = 'Bad Request') {
        super(message, 400);
    }
}

class BusinessRuleError extends AppError {
    constructor(message) {
        super(message, 400);
    }
}

class ForbiddenError extends AppError {
    constructor(message = 'Acesso negado') {
        super(message, 403);
    }
}

class NotFoundError extends AppError {
    constructor(message) {
        super(message, 404);
    }
}

/** Falha de banco com a mensagem pública da etapa; a causa vai só para o log. */
class DatabaseError extends AppError {
    constructor(message, cause) {
        super(message, 500, { cause });
    }
}

module.exports = { AppError, ValidationError, BusinessRuleError, ForbiddenError, NotFoundError, DatabaseError };
