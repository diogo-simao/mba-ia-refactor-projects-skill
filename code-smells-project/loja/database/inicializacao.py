"""Esquema, dados iniciais e migração de senhas. Roda uma vez, na criação da aplicação."""
import logging

from loja.database.conexao import abrir_conexao, transacao
from loja.seguranca import e_hash_senha, gerar_hash_senha

logger = logging.getLogger(__name__)

# Esquema igual ao original, para continuar abrindo bancos já existentes.
ESQUEMA = (
    """
    CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        descricao TEXT,
        preco REAL,
        estoque INTEGER,
        categoria TEXT,
        ativo INTEGER DEFAULT 1,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        email TEXT,
        senha TEXT,
        tipo TEXT DEFAULT 'cliente',
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS pedidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER,
        status TEXT DEFAULT 'pendente',
        total REAL,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS itens_pedido (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pedido_id INTEGER,
        produto_id INTEGER,
        quantidade INTEGER,
        preco_unitario REAL
    )
    """,
)

PRODUTOS_INICIAIS = (
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
    ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
    ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
    ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
    ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
    ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
    ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
    ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
    ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
    ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
)

# Contas de demonstração. As senhas são gravadas com hash.
USUARIOS_INICIAIS = (
    ("Admin", "admin@loja.com", "admin123", "admin"),
    ("João Silva", "joao@email.com", "123456", "cliente"),
    ("Maria Santos", "maria@email.com", "senha123", "cliente"),
)


def inicializar_banco(caminho):
    conexao = abrir_conexao(caminho)
    try:
        with transacao(conexao, imediata=True):
            for comando in ESQUEMA:
                conexao.execute(comando)
            _semear(conexao)
            _migrar_senhas_em_texto_puro(conexao)
    finally:
        conexao.close()


def _semear(conexao):
    if conexao.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] > 0:
        return
    conexao.executemany(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        PRODUTOS_INICIAIS,
    )
    conexao.executemany(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        [(nome, email, gerar_hash_senha(senha), tipo) for nome, email, senha, tipo in USUARIOS_INICIAIS],
    )
    logger.info("Banco vazio: dados iniciais criados")


def _migrar_senhas_em_texto_puro(conexao):
    linhas = conexao.execute("SELECT id, senha FROM usuarios WHERE senha IS NOT NULL").fetchall()
    pendentes = [(gerar_hash_senha(linha["senha"]), linha["id"]) for linha in linhas if not e_hash_senha(linha["senha"])]
    if pendentes:
        conexao.executemany("UPDATE usuarios SET senha = ? WHERE id = ?", pendentes)
        logger.info("%s senha(s) em texto puro migradas para hash", len(pendentes))
