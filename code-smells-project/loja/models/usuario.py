TIPO_CLIENTE = "cliente"
TIPO_ADMIN = "admin"
TIPOS_VALIDOS = (TIPO_CLIENTE, TIPO_ADMIN)

# A senha nunca sai do model: só as colunas abaixo são serializadas.
_CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")
_SELECT_PUBLICO = "SELECT " + ", ".join(_CAMPOS_PUBLICOS) + " FROM usuarios"


def _serializar(row):
    return {campo: row[campo] for campo in _CAMPOS_PUBLICOS}


def listar(db):
    return [_serializar(row) for row in db.execute(_SELECT_PUBLICO + " ORDER BY id")]


def buscar_por_id(db, usuario_id):
    row = db.execute(_SELECT_PUBLICO + " WHERE id = ?", (usuario_id,)).fetchone()
    return _serializar(row) if row else None


def existe(db, usuario_id):
    return db.execute("SELECT 1 FROM usuarios WHERE id = ?", (usuario_id,)).fetchone() is not None


def email_cadastrado(db, email):
    return db.execute("SELECT 1 FROM usuarios WHERE email = ?", (email,)).fetchone() is not None


def credenciais_por_email(db, email):
    """Uso interno do login: devolve (usuário público, senha gravada) de cada cadastro com o e-mail."""
    rows = db.execute(
        "SELECT " + ", ".join(_CAMPOS_PUBLICOS) + ", senha FROM usuarios WHERE email = ? ORDER BY id",
        (email,),
    )
    return [(_serializar(row), row["senha"]) for row in rows]


def criar(db, nome, email, senha_hash, tipo):
    cursor = db.execute(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        (nome, email, senha_hash, tipo),
    )
    return cursor.lastrowid


def atualizar_senha(db, usuario_id, senha_hash):
    db.execute("UPDATE usuarios SET senha = ? WHERE id = ?", (senha_hash, usuario_id))


def contar(db):
    return db.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
