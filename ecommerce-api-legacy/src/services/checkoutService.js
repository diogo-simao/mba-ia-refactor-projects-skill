const { AuthenticationError, ForbiddenError, InternalError, NotFoundError, ValidationError } = require('../errors');
const { hashPassword, hashUnusablePassword } = require('../lib/password');
const { PAYMENT_STATUS } = require('../models/paymentModel');

function createCheckoutService({ db, userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, paymentGateway }) {
    const orFail = (message) => (error) => { throw new InternalError(message, error); };

    // Comprar com um e-mail já cadastrado é agir em nome daquela conta: só o dono ou o administrador.
    function assertCanActAs(requester, userId) {
        if (requester.isAdmin) return;
        if (requester.userId == null) throw new AuthenticationError();
        if (requester.userId !== userId) throw new ForbiddenError();
    }

    async function findOrCreateBuyer({ name, email, password, requester }) {
        const existing = await userModel.findByEmail(email).catch(orFail('Erro DB'));
        if (existing) {
            assertCanActAs(requester, existing.id);
            return existing;
        }

        const passwordHash = password ? await hashPassword(password) : await hashUnusablePassword();
        return db.transaction(async () => {
            // Confere de novo dentro da fila: outro checkout pode ter criado o mesmo e-mail.
            const createdMeanwhile = await userModel.findByEmail(email);
            if (createdMeanwhile) {
                assertCanActAs(requester, createdMeanwhile.id);
                return createdMeanwhile;
            }
            return userModel.create({ name, email, passwordHash }).catch(orFail('Erro ao criar usuário'));
        });
    }

    async function checkout({ name, email, password, courseId, cardNumber, requester }) {
        const course = await courseModel.findActiveById(courseId).catch(orFail('Erro DB'));
        if (!course) throw new NotFoundError('Curso não encontrado');

        const buyer = await findOrCreateBuyer({ name, email, password, requester });

        const status = paymentGateway.charge({ cardNumber, amount: course.price });
        if (status === PAYMENT_STATUS.DENIED) throw new ValidationError('Pagamento recusado');

        return db.transaction(async () => {
            const enrollment = await enrollmentModel.create({ userId: buyer.id, courseId: course.id })
                .catch(orFail('Erro Matrícula'));
            await paymentModel.create({ enrollmentId: enrollment.id, amount: course.price, status })
                .catch(orFail('Erro Pagamento'));
            await auditLogModel.record(`Checkout curso ${course.id} por ${buyer.id}`)
                .catch(orFail('Erro Pagamento'));
            return { enrollmentId: enrollment.id };
        });
    }

    return { checkout };
}

module.exports = { createCheckoutService };
