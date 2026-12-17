"""Conexão SQLite por requisição e transações explícitas."""
import sqlite3
from contextlib import contextmanager

from flask import current_app, g

TIMEOUT_BLOQUEIO_SEGUNDOS = 10


def abrir_conexao(caminho):
    # isolation_level=None: cada comando avulso faz commit sozinho; operações
    # de várias etapas usam transacao().
    conexao = sqlite3.connect(caminho, timeout=TIMEOUT_BLOQUEIO_SEGUNDOS, isolation_level=None)
    conexao.row_factory = sqlite3.Row
    return conexao


def get_db():
    if "db" not in g:
        g.db = abrir_conexao(current_app.config["DB_PATH"])
    return g.db


def fechar_db(_erro=None):
    conexao = g.pop("db", None)
    if conexao is not None:
        conexao.close()


@contextmanager
def transacao(conexao, imediata=False):
    """Tudo ou nada. imediata=True reserva a escrita já no início (leitura de estoque + baixa)."""
    conexao.execute("BEGIN IMMEDIATE" if imediata else "BEGIN")
    try:
        yield conexao
    except BaseException:
        conexao.execute("ROLLBACK")
        raise
    conexao.execute("COMMIT")
