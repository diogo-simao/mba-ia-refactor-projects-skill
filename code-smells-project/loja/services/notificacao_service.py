"""Notificações do pedido. Hoje só registram no log, como a versão original fazia com print."""
import logging

from loja.models.pedido import STATUS_APROVADO, STATUS_CANCELADO

logger = logging.getLogger(__name__)


def pedido_criado(pedido_id, usuario_id):
    logger.info("Notificação por e-mail: pedido %s criado para o usuário %s", pedido_id, usuario_id)
    logger.info("Notificação por SMS: pedido %s recebido", pedido_id)
    logger.info("Notificação push: novo pedido %s recebido pelo sistema", pedido_id)


def status_alterado(pedido_id, status):
    if status == STATUS_APROVADO:
        logger.info("Notificação: pedido %s aprovado, preparar envio", pedido_id)
    elif status == STATUS_CANCELADO:
        logger.info("Notificação: pedido %s cancelado", pedido_id)
