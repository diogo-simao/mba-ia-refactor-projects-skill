import sqlite3
from contextlib import contextmanager

from flask import current_app, g

TIMEOUT_BLOQUEIO_SEGUNDOS = 10


def abrir_conexao(caminho):
    # isolation_level=None: cada comando solto é confirmado na hora e
    # operações de várias etapas usam transacao() de forma explícita.
    conexao = sqlite3.connect(caminho, timeout=TIMEOUT_BLOQUEIO_SEGUNDOS, isolation_level=None)
    conexao.row_factory = sqlite3.Row
    return conexao


def get_db():
    """Conexão da requisição atual, fechada no teardown."""
    if "db" not in g:
        g.db = abrir_conexao(current_app.config["DATABASE_PATH"])
    return g.db


def fechar_db(_erro=None):
    conexao = g.pop("db", None)
    if conexao is not None:
        conexao.close()


@contextmanager
def transacao(db):
    """Tudo ou nada. BEGIN IMMEDIATE reserva a escrita antes das leituras de conferência."""
    db.execute("BEGIN IMMEDIATE")
    try:
        yield db
    except BaseException:
        db.execute("ROLLBACK")
        raise
    db.execute("COMMIT")
