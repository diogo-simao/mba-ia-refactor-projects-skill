class AppError extends Error {
    constructor(status, message, cause) {
        super(message);
        this.name = this.constructor.name;
        this.status = status;
        if (cause) this.cause = cause;
    }
}

class ValidationError extends AppError {
    constructor(message = 'Bad Request') { super(400, message); }
}

class AuthenticationError extends AppError {
    constructor(message = 'Token inválido') { super(401, message); }
}

class ForbiddenError extends AppError {
    constructor(message = 'Acesso negado') { super(403, message); }
}

class NotFoundError extends AppError {
    constructor(message) { super(404, message); }
}

// Falha interna com a mensagem que o contrato já usava ("Erro DB", "Erro Matrícula"...).
class InternalError extends AppError {
    constructor(message, cause) { super(500, message, cause); }
}

module.exports = { AppError, ValidationError, AuthenticationError, ForbiddenError, NotFoundError, InternalError };
