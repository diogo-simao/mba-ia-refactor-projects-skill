import logging

from loja.database.conexao import transacao
from loja.seguranca import gerar_hash_senha, senha_tem_hash

logger = logging.getLogger(__name__)

ESQUEMA = [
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
]

PRODUTOS_INICIAIS = [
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
]

# Dados de exemplo. Troque as senhas antes de qualquer uso real.
USUARIOS_INICIAIS = [
    ("Admin", "admin@loja.com", "admin123", "admin"),
    ("João Silva", "joao@email.com", "123456", "cliente"),
    ("Maria Santos", "maria@email.com", "senha123", "cliente"),
]


def inicializar_banco(db):
    """Cria o esquema, semeia um banco vazio e migra senhas legadas em texto puro."""
    with transacao(db):
        for comando in ESQUEMA:
            db.execute(comando)
        if db.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] == 0:
            _semear(db)
    _migrar_senhas_em_texto_puro(db)


def _semear(db):
    db.executemany(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        PRODUTOS_INICIAIS,
    )
    db.executemany(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        [(nome, email, gerar_hash_senha(senha), tipo) for nome, email, senha, tipo in USUARIOS_INICIAIS],
    )
    logger.info("Banco vazio: dados de exemplo inseridos")


def _migrar_senhas_em_texto_puro(db):
    legados = [
        (row["id"], row["senha"])
        for row in db.execute("SELECT id, senha FROM usuarios WHERE senha IS NOT NULL AND senha != ''")
        if not senha_tem_hash(row["senha"])
    ]
    if not legados:
        return
    novos_hashes = [(gerar_hash_senha(str(senha)), usuario_id) for usuario_id, senha in legados]
    with transacao(db):
        db.executemany("UPDATE usuarios SET senha = ? WHERE id = ?", novos_hashes)
    logger.info("%s senha(s) em texto puro convertidas para hash", len(legados))
