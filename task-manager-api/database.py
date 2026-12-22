import logging

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import SQLAlchemyError

from errors import PersistenceError

logger = logging.getLogger(__name__)

db = SQLAlchemy()


def commit(error_message):
    """Grava a transação atual; em falha, desfaz e levanta erro com a mensagem pública."""
    try:
        db.session.commit()
    except SQLAlchemyError as error:
        db.session.rollback()
        logger.error('falha ao gravar no banco: %s', type(error).__name__)
        raise PersistenceError(error_message) from error
