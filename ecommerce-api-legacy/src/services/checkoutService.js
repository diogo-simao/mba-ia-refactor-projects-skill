const { PAYMENT_STATUS } = require('../models/paymentModel');
const { BusinessRuleError, DatabaseError, NotFoundError, ValidationError } = require('../errors');

async function attempt(operation, publicMessage) {
    try {
        return await operation();
    } catch (error) {
        throw new DatabaseError(publicMessage, error);
    }
}

function createCheckoutService({ db, userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, paymentGateway, passwords, logger }) {
    /**
     * Calcula o hash antes da transação. Sem senha, usa um valor aleatório.
     * Devolve null quando o valor não pode virar senha (ex.: número); isso só é erro
     * se o checkout precisar criar o usuário.
     */
    async function preparePasswordHash(password) {
        if (!password) return passwords.hashPassword(passwords.randomSecret());
        let secret;
        try {
            secret = Buffer.from(password);
        } catch {
            return null;
        }
        return passwords.hashPassword(secret);
    }

    async function findCourse(courseId) {
        try {
            return await courseModel.findActiveById(courseId);
        } catch (error) {
            logger.warn('Falha ao buscar o curso %j: %s', courseId, error.message);
            return null;
        }
    }

    /** Busca o curso e garante o usuário (o cadastro permanece mesmo se o pagamento for recusado). */
    function prepareBuyer({ name, email, courseId, cardNumber, passwordHash }) {
        return db.transaction(async () => {
            const course = await findCourse(courseId);
            if (!course) throw new NotFoundError('Curso não encontrado');
            if (typeof cardNumber !== 'string') throw new ValidationError();

            const existingUserId = await attempt(() => userModel.findIdByEmail(email), 'Erro DB');
            if (existingUserId !== null) return { course, userId: existingUserId };

            if (passwordHash === null) throw new ValidationError();
            const userId = await attempt(() => userModel.create({ name, email, passwordHash }), 'Erro ao criar usuário');
            return { course, userId };
        });
    }

    function enroll({ course, courseId, userId, status }) {
        return db.transaction(async () => {
            const enrollmentId = await attempt(() => enrollmentModel.create({ userId, courseId }), 'Erro Matrícula');
            await attempt(() => paymentModel.create({ enrollmentId, amount: course.price, status }), 'Erro Pagamento');
            try {
                await auditLogModel.create(`Checkout curso ${courseId} por ${userId}`);
            } catch (error) {
                logger.error('Falha ao gravar auditoria da matrícula %s: %s', enrollmentId, error.message);
            }
            return enrollmentId;
        });
    }

    return {
        /** Devolve o id da matrícula criada. */
        async checkout({ name, email, password, courseId, cardNumber }) {
            const passwordHash = await preparePasswordHash(password);
            const { course, userId } = await prepareBuyer({ name, email, courseId, cardNumber, passwordHash });

            const status = paymentGateway.charge({ cardNumber, amount: course.price });
            if (status !== PAYMENT_STATUS.PAID) throw new BusinessRuleError('Pagamento recusado');

            const enrollmentId = await enroll({ course, courseId, userId, status });
            logger.info('Checkout do curso %s concluído pelo usuário %s (matrícula %s)', course.id, userId, enrollmentId);
            return enrollmentId;
        },
    };
}

module.exports = { createCheckoutService };
