"""Instância do SQLAlchemy e gravação com tratamento único de falha."""
import logging

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from errors import ApiError

logger = logging.getLogger(__name__)

db = SQLAlchemy()


def commit(error_message, conflict=None):
    """Confirma a transação da requisição.

    Em falha, desfaz tudo e levanta ApiError com a mensagem do endpoint.
    `conflict` é a exceção usada quando a falha é de restrição única.
    """
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        if conflict is not None:
            raise conflict
        logger.exception('Falha de integridade ao gravar')
        raise ApiError(error_message, 500)
    except SQLAlchemyError:
        db.session.rollback()
        logger.exception('Falha ao gravar')
        raise ApiError(error_message, 500)


class PersistenceMixin:
    """Gravação e exclusão de uma entidade numa transação."""

    def save(self, error_message, conflict=None):
        db.session.add(self)
        commit(error_message, conflict)
        return self

    def remove(self, error_message):
        db.session.delete(self)
        commit(error_message)
