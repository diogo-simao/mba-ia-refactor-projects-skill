# Playbook de refatoração

Cada padrão mostra o antes e o depois numa linguagem. A ideia vale para todas: traduza para os recursos da stack do projeto. Os nomes dos exemplos são ilustrativos.

## RP-01: dividir a God Class por domínio e camada
Resolve AP-01.

```javascript
// antes: uma classe faz tudo
class System {
  constructor() { this.db = new Database('library.db'); }
  routes(app) {
    app.get('/books/:id', (req, res) => {
      this.db.get('SELECT * FROM books WHERE id = ?', [req.params.id], (err, row) => res.json(row));
    });
  }
}
```

```javascript
// depois: models/bookModel.js
const createBookModel = (db) => ({
  findById: (id) => db.get('SELECT id, title FROM books WHERE id = ?', [id]),
});

// controllers/bookController.js
const createBookController = ({ bookModel }) => ({
  async show(req, res) {
    const book = await bookModel.findById(req.params.id);
    if (!book) throw new NotFoundError('Livro não encontrado');
    res.json(book);
  },
});

// routes/bookRoutes.js
const createBookRoutes = (controller) =>
  express.Router().get('/books/:id', asyncHandler(controller.show));
```

Passos: liste as responsabilidades, mova uma por vez e apague o original no fim.

## RP-02: parametrizar consultas
Resolve AP-02.

```python
# antes
cursor.execute("SELECT * FROM books WHERE title LIKE '%" + term + "%' AND year = " + str(year))
```

```python
# depois: o valor nunca entra no texto da consulta
conditions, params = [], []
if term:
    conditions.append("title LIKE ?")
    params.append(f"%{term}%")
if year is not None:
    conditions.append("year = ?")
    params.append(year)
where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
cursor.execute(f"SELECT id, title, year FROM books{where}", params)
```

Nome de coluna ou de tabela não aceita parâmetro: use uma lista fixa de valores permitidos.

## RP-03: levar a configuração para o ambiente
Resolve AP-03 e AP-11.

```python
# antes
app.config["SECRET_KEY"] = "chave-fixa"
app.run(host="0.0.0.0", debug=True)
```

```python
# depois: config/settings.py
import os
import secrets

def load_settings(env=os.environ):
    return {
        "SECRET_KEY": env.get("SECRET_KEY") or secrets.token_hex(32),
        "DEBUG": env.get("DEBUG", "false").lower() == "true",
        "HOST": env.get("HOST", "0.0.0.0"),
        "PORT": int(env.get("PORT", "5000")),
    }
```

- Sem a variável, gere um valor aleatório e avise no log, ou recuse a inicialização quando o segredo for indispensável. Nunca use o segredo antigo como padrão.
- O comando documentado precisa continuar funcionando sem configuração extra.
- Se o projeto já escutava em `0.0.0.0`, mantenha, porque mudar o endereço quebra quem roda em container. Com o debug desligado, o risco é outro.
- Credencial que o código nunca usa deve ser removida, e não movida.
- Avise que o segredo antigo continua no histórico do git e precisa ser trocado.

## RP-04: proteger senhas sem perder os usuários atuais
Resolve AP-04.

```python
# antes
def check(user, password):
    return user["password"] == md5(password)
```

```python
# depois: aceita o formato antigo uma última vez e regrava no novo
from hmac import compare_digest
from werkzeug.security import check_password_hash, generate_password_hash

def authenticate(users, email, password):
    user = users.find_by_email(email)
    if user is None:
        return None
    stored = user["password"]
    if stored.startswith(("scrypt:", "pbkdf2:")):
        return user if check_password_hash(stored, password) else None
    if not compare_digest(stored.encode(), legacy_hash(password).encode()):
        return None
    users.update_password(user["id"], generate_password_hash(password))
    return user
```

- `legacy_hash` é o formato antigo: MD5, o hash caseiro ou o próprio texto.
- Se havia texto puro, migre todos os registros na inicialização, sem esperar o login.
- Use o que a stack já oferece: `werkzeug.security`, `crypto.scrypt` do Node, `password_hash` do PHP, `BCryptPasswordEncoder` do Spring.
- Se o cadastro usava uma senha padrão quando o campo não vinha, continue aceitando a chamada e grave o hash de um valor aleatório. A conta só passa a ter acesso quando alguém definir uma senha.
- Confira se a coluna comporta o hash novo. Dados iniciais também são gravados com hash.
- Cuidado com a função assíncrona de hash dentro de transação: calcule o hash antes de abrir.

## RP-05: definir o que sai na resposta e no log
Resolve AP-05.

```python
# antes
def to_dict(self):
    return {"id": self.id, "email": self.email, "password": self.password}
logger.info("pagando com %s na chave %s", card_number, gateway_key)
```

```python
# depois: lista do que pode sair, e não do que deve ser escondido
def to_public_dict(self):
    return {"id": self.id, "email": self.email}
logger.info("pagando com cartão final %s", card_number[-4:])
```

Remova o campo inteiro da resposta em vez de mandar vazio ou mascarado. Registre a remoção nas mudanças de comportamento.

## RP-06: controlar o acesso às rotas sem apagar o endpoint
Resolve AP-06 e AP-07. A ideia é responder duas perguntas em toda rota protegida: **quem é** (token assinado, 401) e **o que pode** (papel ou dono, 403).

### 1. Classifique cada endpoint do inventário

| Nível | Quando | Exemplos |
|---|---|---|
| Público | Leitura de catálogo, saúde, login e cadastro do próprio usuário | `GET /books`, `GET /health`, `POST /login`, `POST /members` |
| Usuário autenticado | Cria algo em nome de quem chama ou lê dados do próprio usuário | `POST /loans`, `GET /members/me` |
| Dono ou administrador | Lê, altera ou apaga um registro de uma pessoa | `GET/PUT/DELETE /members/<id>`, `GET /members/<id>/loans` |
| Administrador | Altera o catálogo, lista dados pessoais de todos, relatório financeiro, operação em massa, troca de papel | `POST /books`, `GET /members`, `GET /reports/fines`, `/admin/*` |

Não feche rota pública de catálogo nem o cadastro só por fechar. Mostre a classificação na tabela "Proposed Behavior Changes", porque é ela que a pessoa aprova.

### 2. Emita um token de verdade no login

```python
# antes
@app.post('/login')
def login():
    member = Member.query.filter_by(email=request.json['email']).first()
    if member and member.password == request.json['password']:
        return {'token': f'token-{member.id}'}          # previsível e nunca conferido
    return {'error': 'Credenciais inválidas'}, 401
```

```python
# depois: services/auth_service.py (itsdangerous já vem com o Flask)
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

class AuthService:
    def __init__(self, secret_key, ttl_seconds):
        self._signer = URLSafeTimedSerializer(secret_key, salt='auth-token')
        self._ttl = ttl_seconds

    def issue_token(self, member):
        return self._signer.dumps({'member_id': member.id})

    def member_from_token(self, token):
        try:
            data = self._signer.loads(token, max_age=self._ttl)
        except (BadSignature, SignatureExpired):
            raise AuthenticationError('Token inválido')
        member = Member.find(data['member_id'])
        if member is None or not member.active:
            raise AuthenticationError('Token inválido')
        return member                                  # papel lido do banco, nunca do token
```

- Mantenha o nome do campo que o login já devolvia (`token`). Se o projeto não tem login, crie `POST /login` com e-mail e senha, conferindo o hash (RP-04).
- A chave vem da configuração (RP-03). Sem chave definida, gere uma aleatória e avise no log que os tokens caem no restart.

### 3. Confira o token e o papel num middleware

```javascript
// antes
router.delete('/members/:id', controller.remove);       // qualquer um apaga qualquer membro
router.get('/reports/fines', controller.fines);
```

```javascript
// depois: middlewares/auth.js (node:crypto, sem dependência nova)
const { createHmac, timingSafeEqual } = require('node:crypto');

function createAuth({ secret, ttlSeconds, memberModel }) {
  const sign = (payload) => createHmac('sha256', secret).update(payload).digest('base64url');

  const issueToken = (member) => {
    const payload = Buffer.from(JSON.stringify({ id: member.id, exp: Date.now() + ttlSeconds * 1000 })).toString('base64url');
    return `${payload}.${sign(payload)}`;
  };

  const authenticate = async (req, res, next) => {
    const [scheme, token] = (req.get('Authorization') || '').split(' ');
    const [payload, signature = ''] = (token || '').split('.');
    const expected = payload ? sign(payload) : '';
    if (scheme !== 'Bearer' || !payload || signature.length !== expected.length
        || !timingSafeEqual(Buffer.from(signature), Buffer.from(expected))) {
      return next(new AuthenticationError('Token inválido'));            // 401
    }
    const { id, exp } = JSON.parse(Buffer.from(payload, 'base64url').toString());
    if (exp < Date.now()) return next(new AuthenticationError('Token inválido'));
    req.member = await memberModel.findById(id);
    return req.member ? next() : next(new AuthenticationError('Token inválido'));
  };

  const requireRole = (...roles) => (req, res, next) =>
    roles.includes(req.member.role) ? next() : next(new ForbiddenError('Acesso negado')); // 403

  const requireSelfOrRole = (...roles) => (req, res, next) =>
    String(req.member.id) === req.params.id || roles.includes(req.member.role)
      ? next() : next(new ForbiddenError('Acesso negado'));

  return { issueToken, authenticate, requireRole, requireSelfOrRole };
}

router.delete('/members/:id', auth.authenticate, auth.requireSelfOrRole('admin'), controller.remove);
router.get('/reports/fines', auth.authenticate, auth.requireRole('admin'), controller.fines);
```

```python
# depois, a mesma ideia em Flask: middlewares/auth.py
from functools import wraps
from flask import current_app, g, request

def require_auth(*roles, owner_param=None):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            scheme, _, token = request.headers.get('Authorization', '').partition(' ')
            if scheme != 'Bearer' or not token:
                raise AuthenticationError('Token inválido')                 # 401
            g.member = current_app.extensions['auth'].member_from_token(token)
            is_owner = owner_param is not None and kwargs.get(owner_param) == g.member.id
            if roles and g.member.role not in roles and not is_owner:
                raise ForbiddenError('Acesso negado')                       # 403
            return view(*args, **kwargs)
        return wrapper
    return decorator

bp.add_url_rule('/members/<int:member_id>', view_func=require_auth('admin', owner_param='member_id')(controller.update), methods=['PUT'])
```

### 4. O cadastro não escolhe o próprio papel

```python
# antes
member = Member(name=data['name'], email=data['email'], role=data.get('role', 'reader'))
```

```python
# depois: services/member_service.py
def create_member(data, requester=None):
    role = data.get('role', DEFAULT_ROLE)
    if role != DEFAULT_ROLE and (requester is None or requester.role != ADMIN_ROLE):
        raise ForbiddenError('Somente administradores definem o papel')     # 403
    ...

def update_member(member, data, requester):
    if 'role' in data and requester.role != ADMIN_ROLE:
        raise ForbiddenError('Somente administradores definem o papel')
```

O controller lê o token de forma opcional no cadastro público: sem token, só o papel padrão; com token de administrador, qualquer papel válido.

### 5. Credencial de serviço quando não há papel

Se o projeto não tem usuários com papel, proteja as rotas de administrador com `X-Admin-Token` comparado em tempo constante com `ADMIN_TOKEN` (403). Sem `ADMIN_TOKEN` definido, a rota fica bloqueada.

```javascript
const requireAdminToken = (adminToken) => (req, res, next) => {
  const digest = (value) => createHash('sha256').update(value).digest();
  const received = req.get('X-Admin-Token') || '';
  return adminToken && timingSafeEqual(digest(received), digest(adminToken))
    ? next() : next(new ForbiddenError('Acesso negado'));
};
```

### Cuidados

- 401 é "não sei quem é você"; 403 é "sei, mas você não pode". Use o formato de erro do projeto nos dois.
- Leia o papel do banco a cada requisição. Um usuário rebaixado ou inativo perde o acesso na hora.
- Garanta um administrador para começar: o seed ou um usuário existente com papel de administrador. Diga no README como obter o primeiro token.
- Rota que executa SQL recebido: mesmo protegida, registre que a recomendação é removê-la.
- Atualize o README e o arquivo de exemplos de requisição (`.http`, coleção) com o login e o cabeçalho `Authorization`.

## RP-07: tirar a regra de negócio da rota
Resolve AP-08.

```python
# antes: a rota calcula, grava e notifica
@app.route("/loans", methods=["POST"])
def create_loan():
    data = request.get_json()
    book = Book.query.filter_by(id=data["book_id"]).first()
    if book.copies < 1:
        return jsonify({"error": "Sem exemplares"}), 400
    book.copies -= 1
    db.session.add(Loan(book_id=book.id))
    db.session.commit()
    print("enviando e-mail...")
    return jsonify({"ok": True}), 201
```

```python
# depois: services/loan_service.py
class LoanService:
    def __init__(self, books, loans, notifier):
        self.books, self.loans, self.notifier = books, loans, notifier

    def lend(self, book_id):
        book = self.books.get_or_raise(book_id)
        if book.copies < 1:
            raise BusinessRuleError("Sem exemplares")
        loan = self.loans.create_and_take_copy(book)
        self.notifier.loan_created(loan)
        return loan

# controllers/loan_controller.py
def create_loan(service, payload):
    loan = service.lend(validate_loan(payload)["book_id"])
    return {"ok": True, "id": loan.id}, 201
```

Regra de uma entidade só fica no próprio model, como `is_overdue()`. Cálculo puro, como faixa de desconto, vira função sem banco.

## RP-08: injetar dependências e acabar com o estado global
Resolve AP-09 e AP-10.

```python
# antes
connection = None
def get_db():
    global connection
    if connection is None:
        connection = sqlite3.connect("app.db", check_same_thread=False)
    return connection
```

```python
# depois: uma conexão por requisição, com caminho configurável
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()

app.teardown_appcontext(close_db)
```

- Esquema e dados iniciais rodam uma vez, na inicialização, e não na primeira requisição.
- Banco em memória vive numa conexão só. Mantenha uma conexão, criada no entry point e passada por parâmetro, e veja RP-13.
- Cache que ninguém lê deve ser removido. Cache útil ganha limite e prazo.

## RP-09: centralizar o tratamento de erros
Resolve AP-12 e AP-14.

```python
# antes, repetido em cada handler
try:
    ...
except Exception as e:
    return jsonify({"error": str(e)}), 500
```

```python
# depois: middlewares/error_handler.py
def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        return jsonify(error.to_dict()), error.status_code

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return jsonify({"error": error.description}), error.code

    @app.errorhandler(Exception)
    def handle_unexpected(error):
        app.logger.exception("erro não tratado")
        return jsonify({"error": "Erro interno"}), 500
```

- No Express 4, erro de função `async` não chega ao middleware sozinho: use um `asyncHandler` que faz `Promise.resolve(fn(req, res, next)).catch(next)`. O middleware de erro tem 4 argumentos e fica por último.
- Preserve o formato de erro do projeto: mesmo nome de campo, mesmos campos extras e texto puro onde a resposta era texto puro.
- Entrada inválida que antes virava 500 passa a ser 400. Registre nas mudanças de comportamento.
- `rollback` continua necessário quando a gravação falha.

## RP-10: trocar N+1 por uma consulta
Resolve AP-13.

```python
# antes: uma consulta por empréstimo
for loan in loans:
    loan["book"] = db.execute("SELECT title FROM books WHERE id = ?", (loan["book_id"],)).fetchone()
```

```python
# depois: junção e agrupamento em memória
rows = db.execute("""
    SELECT l.id, l.due_date, b.title
    FROM loans l
    LEFT JOIN books b ON b.id = l.book_id
    ORDER BY l.id
""").fetchall()
```

- Com ORM, use carregamento antecipado (`joinedload`, `selectinload`, `include`, `with`). Para contagens, use `GROUP BY`.
- Use `LEFT JOIN` para não perder registros cuja referência foi apagada, e mantenha o valor que a resposta mostrava nesse caso.
- Defina `ORDER BY`: a ordem faz parte do contrato.
- Confira o resultado quando há mais de um filho por pai, para não somar valores repetidos.

## RP-11: validar na borda, com a mesma regra para criar e atualizar
Resolve AP-15.

```python
# antes: regras copiadas e diferentes no POST e no PUT
if data["price"] < 0: ...
```

```python
# depois: uma função, com mensagens iguais às originais
def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)

def validate_book(data):
    if not isinstance(data, dict) or not data:
        raise ValidationError("Dados inválidos")
    for field, message in REQUIRED_FIELDS.items():
        if field not in data:
            raise ValidationError(message)
    if not is_number(data["price"]):
        raise ValidationError("Preço deve ser um número")
    if data["price"] < 0:
        raise ValidationError("Preço não pode ser negativo")
    return {**DEFAULTS, **{key: data[key] for key in FIELDS if key in data}}
```

- Mantenha a **ordem** das checagens, porque é ela que decide a mensagem quando há mais de um erro.
- Confira o tipo antes de comparar ou de chamar métodos do valor.
- Não passe a recusar o que antes era aceito e fazia sentido, como número enviado em texto que o banco convertia. Regra mais rígida entra nas mudanças de comportamento.

## RP-12: juntar a lógica duplicada
Resolve AP-16.

```python
# antes: o mesmo cálculo em 4 rotas
if loan.due and loan.due < now and loan.status not in ("returned", "lost"): late = True
```

```python
# depois: um lugar só, usado por todos
class Loan:
    def is_late(self, now=None):
        return bool(self.due) and self.due < (now or utcnow()) and self.status not in CLOSED_STATUSES
```

Compare as cópias antes de juntar. Diferenças pequenas podem ser contrato: um endpoint que não devolve certo campo continua sem devolver.

## RP-13: tornar a operação atômica
Resolve AP-17.

```javascript
// antes: três gravações independentes
await db.run('INSERT INTO loans ...');
await db.run('UPDATE books SET copies = copies - 1 ...');
```

```javascript
// depois: tudo ou nada
async function transaction(work) {
  await db.run('BEGIN IMMEDIATE');
  try {
    const result = await work(db);
    await db.run('COMMIT');
    return result;
  } catch (error) {
    await db.run('ROLLBACK');
    throw error;
  }
}
```

- **Conexão única e assíncrona:** duas requisições podem entrar na mesma transação ou falhar com "transaction within a transaction". Passe **todas** as transações por uma fila (`queue = queue.then(work, work)`) e teste com chamadas simultâneas.
- Saldo e estoque: faça a conferência dentro da gravação (`UPDATE ... SET copies = copies - ? WHERE id = ? AND copies >= ?`) e olhe quantas linhas mudaram.
- Não chame serviço externo nem envie notificação dentro da transação. Notifique depois do `COMMIT`.
- Registros órfãos: não apague dado financeiro ou histórico por conta própria. Proponha a regra no relatório e deixe a pessoa decidir.

## RP-14: substituir API obsoleta
Resolve AP-18.

```python
# antes
created_at = datetime.utcnow()
user = User.query.get(user_id)
```

```python
# depois
def utcnow():
    """UTC sem fuso, igual ao que já está gravado no banco."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

user = db.session.get(User, user_id)
```

- Confira se o substituto devolve o mesmo valor. Data com fuso muda o texto do JSON e não pode ser comparada com data sem fuso.
- Para ter certeza, rode a aplicação com os avisos ligados (`python -W error::DeprecationWarning`, `node --throw-deprecation`).
- Não suba a versão principal de uma dependência sem necessidade. Registre como pendência.

## RP-15: trocar callbacks por async/await
Resolve AP-19.

```javascript
// antes
let pending = shelves.length;
shelves.forEach((shelf) => db.all(SQL, [shelf.id], (err, books) => {
  out.push({ shelf: shelf.name, books });
  if (--pending === 0) res.json(out);
}));
```

```javascript
// depois: ordem garantida e erro que chega ao tratador central
const run = (sql, params = []) => new Promise((resolve, reject) => {
  db.run(sql, params, function onRun(err) {
    if (err) return reject(err);
    resolve({ lastID: this.lastID, changes: this.changes });
  });
});
const all = util.promisify(db.all.bind(db));

const rows = await all(`${SQL_WITH_JOIN} ORDER BY shelves.id, books.id`);
res.json(groupByShelf(rows));
```

Alguns drivers entregam dados em `this`, e o `promisify` perde essa informação: embrulhe à mão nesses casos.

## RP-16: limpar o que atrapalha a leitura
Resolve AP-20, AP-21, AP-22 e AP-23.

```python
# antes
import os, sys, json
def calc(d):
    if d > 30: return d * 1.5
    return 0
print("calculou " + str(d))
```

```python
# depois
logger = logging.getLogger(__name__)

GRACE_PERIOD_DAYS = 30
LATE_FEE_PER_DAY = 1.5

def calculate_late_fee(days_late):
    if days_late <= GRACE_PERIOD_DAYS:
        return 0
    return days_late * LATE_FEE_PER_DAY

logger.info("multa calculada para %s dias", days_late)
```

- Preserve o operador da comparação (`>` ou `>=`) e o arredondamento.
- Configure o nível do log no entry point: em Python, `logger.info` não aparece no nível padrão.
- Apague código sem uso só depois de confirmar com uma busca no projeto inteiro.
