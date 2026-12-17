"""Avisos de pedido. Hoje só registram no log; aqui entraria a integração real (e-mail, SMS, push)."""
import logging

logger = logging.getLogger(__name__)


def pedido_criado(pedido_id, usuario_id):
    logger.info("Notificação de pedido criado: pedido %s, usuário %s (e-mail, SMS e push)", pedido_id, usuario_id)


def status_alterado(pedido_id, status):
    if status == "aprovado":
        logger.info("Notificação: pedido %s aprovado, preparar envio", pedido_id)
    elif status == "cancelado":
        logger.info("Notificação: pedido %s cancelado", pedido_id)
