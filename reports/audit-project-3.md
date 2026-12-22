================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python (versão não declarada; a execução vai usar 3.12)
Framework:     Flask 3.0.0 + Flask-SQLAlchemy 3.1.1 (SQLAlchemy 2.x, versão sem pin)
Dependencies:  flask 3.0.0, flask-sqlalchemy 3.1.1, flask-cors 4.0.0, marshmallow 3.20.1 (não usado), requests 2.31.0 (não usado), python-dotenv 1.0.0 (não usado)
Domain:        API de gerenciamento de tarefas (usuários, tarefas, categorias, relatórios)
Architecture:  Separada só no nome. `models/` tem ORM real, mas `routes/*.py` faz tudo o resto: HTTP, validação, regra de negócio, consultas e serialização. `services/` e `utils/` existem, mas nenhuma rota os chama. Não há controllers, tratador central de erros nem configuração externa.
Source files:  12 files analyzed (3 `__init__.py` vazios ficaram de fora, ~1.155 linhas)
DB tables:     users, tasks, categories (SQLite em arquivo `sqlite:///tasks.db`, persistente; o esquema vem de `db.create_all()` no import e os dados, do `seed.py`)
Endpoints:     22
================================

**Inventário de endpoints (lista de conferência da Fase 3)**

| # | Método e caminho | Arquivo:linha |
|---|---|---|
| 1 | GET /health | app.py:22 |
| 2 | GET / | app.py:26 |
| 3 | GET /tasks | routes/task_routes.py:11 |
| 4 | GET /tasks/<id> | routes/task_routes.py:65 |
| 5 | POST /tasks | routes/task_routes.py:85 |
| 6 | PUT /tasks/<id> | routes/task_routes.py:156 |
| 7 | DELETE /tasks/<id> | routes/task_routes.py:225 |
| 8 | GET /tasks/search | routes/task_routes.py:240 |
| 9 | GET /tasks/stats | routes/task_routes.py:273 |
| 10 | GET /users | routes/user_routes.py:10 |
| 11 | GET /users/<id> | routes/user_routes.py:27 |
| 12 | POST /users | routes/user_routes.py:42 |
| 13 | PUT /users/<id> | routes/user_routes.py:92 |
| 14 | DELETE /users/<id> | routes/user_routes.py:134 |
| 15 | GET /users/<id>/tasks | routes/user_routes.py:153 |
| 16 | POST /login | routes/user_routes.py:185 |
| 17 | GET /reports/summary | routes/report_routes.py:12 |
| 18 | GET /reports/user/<id> | routes/report_routes.py:103 |
| 19 | GET /categories | routes/report_routes.py:157 |
| 20 | POST /categories | routes/report_routes.py:167 |
| 21 | PUT /categories/<id> | routes/report_routes.py:190 |
| 22 | DELETE /categories/<id> | routes/report_routes.py:211 |

================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1, SQLite)
Files:   12 analyzed | ~1155 lines of code
Date:    2026-12-22

## Summary
CRITICAL: 5 | HIGH: 4 | MEDIUM: 7 | LOW: 4

As pastas sugerem camadas, mas toda a lógica está nos blueprints, e a API não tem controle de acesso nenhum. O login devolve um token falso que ninguém confere, qualquer pessoa vira admin pelo cadastro e as respostas de usuário trazem o hash MD5 da senha. O primeiro passo é resolver autenticação, autorização, o hash da senha e as credenciais no código. Depois vem separar controllers, services e o tratador de erros. Não há injeção: todas as consultas passam pelo ORM com parâmetros, inclusive o `like(f'%{query}%')` de `routes/task_routes.py:252-253`.

## Findings

### 1. [CRITICAL] Autenticação falsa ou ausente (AP-07)
File: routes/user_routes.py:185-211 (token em 210), routes/user_routes.py:10-25, routes/report_routes.py:12-101, routes/report_routes.py:103-155, routes/task_routes.py:156-238
Description: `login()` devolve `'fake-jwt-token-' + str(user.id)`, que é previsível e nenhuma rota confere. Nenhum dos 22 endpoints identifica quem chama. `GET /users` lista nome, e-mail e papel de todos, `GET /reports/user/<id>` mostra o e-mail e `PUT/DELETE /tasks/<id>` alteram e apagam tarefas de qualquer pessoa.
Impact: o cliente acha que está autenticado, mas não está. Qualquer pessoa na rede lê os dados pessoais e altera ou apaga os dados de todos. Por isso subi o finding para CRITICAL, como o catálogo manda quando o sistema finge autenticar.
Recommendation: RP-06. Token assinado com validade (`itsdangerous`, que já vem com o Flask) no mesmo campo `token`. Um decorator `require_auth` confere `Authorization: Bearer` (401) e o papel ou o dono lido do banco (403), conforme a classificação em "Proposed Behavior Changes".

### 2. [CRITICAL] Escalada de privilégio e operações destrutivas sem proteção (AP-06)
File: routes/user_routes.py:52, routes/user_routes.py:71-78, routes/user_routes.py:119-122, routes/user_routes.py:134-151, routes/report_routes.py:167-223
Description: `POST /users` aceita `role: "admin"` de qualquer pessoa (linhas 52 e 78). `PUT /users/<id>` troca o papel de qualquer conta (119-122). `DELETE /users/<id>` apaga o usuário e todas as tarefas dele (140-145), e o CRUD de categorias também não tem nenhuma verificação.
Impact: qualquer pessoa cria um administrador ou promove a própria conta, apaga contas com todo o histórico de tarefas e mexe no catálogo de categorias.
Recommendation: RP-06, item 4. Papel acima de `user` só com token de admin (403), troca de `role` só por admin, DELETE de usuário só pelo dono ou admin e escrita em categorias só por admin.

### 3. [CRITICAL] Hash da senha devolvido nas respostas (AP-05)
File: models/user.py:16-25 (campo em 21), routes/user_routes.py:33, routes/user_routes.py:85, routes/user_routes.py:129, routes/user_routes.py:209, routes/user_routes.py:89
Description: `User.to_dict()` inclui `'password': self.password`, e quatro respostas o usam: GET /users/<id>, POST /users, PUT /users/<id> e POST /login. Em `user_routes.py:89`, o `print(f"ERRO: {str(e)}")` grava a mensagem da exceção do SQLAlchemy, que costuma trazer os parâmetros do INSERT com o hash. Isso ainda precisa de teste.
Impact: o hash MD5 sem salt é quebrado em segundos por tabelas prontas (finding 4), então expor o hash equivale a expor a senha.
Recommendation: RP-05. Tirar `password` de `to_dict()` e registrar no log só o tipo do erro, sem os parâmetros.

### 4. [CRITICAL] Senha com MD5 sem salt (AP-04)
File: models/user.py:27-32, seed.py:19, seed.py:26, seed.py:33
Description: `set_password` usa `hashlib.md5(pwd.encode()).hexdigest()`, sem salt nem custo, e `check_password` compara com `==`, que não leva tempo constante. O seed cria contas, inclusive a de admin, com senhas de 4 caracteres (`1234`, `abcd`, `pass`).
Impact: se o banco ou o hash vazarem, as senhas aparecem na hora, e a comparação abre espaço para ataque de tempo.
Recommendation: RP-04. Usar `werkzeug.security.generate_password_hash`/`check_password_hash`, que vêm com o Flask (scrypt ou PBKDF2 com salt). Hashes MD5 antigos continuam valendo: o login confere o formato legado e regrava no formato novo, então ninguém perde o acesso.

### 5. [CRITICAL] Credenciais no código (AP-03)
File: app.py:13, services/notification_service.py:7-10
Description: `SECRET_KEY = 'supe***'` está fixo no código. O `NotificationService` traz servidor, porta, usuário `task***@gmail.com` e senha `senh***` do SMTP.
Impact: quem lê o repositório consegue assinar sessões ou tokens (quando houver tokens assinados) e usar a conta de e-mail. Os dois valores já estão no histórico do git.
Recommendation: RP-03. Criar `config.py` que lê do ambiente (`python-dotenv` já está nas dependências) e um `.env.example` sem valores. Sem `SECRET_KEY`, gerar uma chave aleatória e avisar no log. O serviço de notificação não é usado (finding 18) e sai junto com as credenciais. Vale trocar as duas credenciais fora do código.

### 6. [HIGH] Debug ligado em 0.0.0.0 e CORS aberto (AP-11)
File: app.py:34, app.py:15
Description: `app.run(debug=True, host='0.0.0.0', port=5000)` liga o depurador interativo do Werkzeug para qualquer interface. `CORS(app)` libera todas as origens. Sem `supports_credentials`, o risco do CORS é menor.
Impact: qualquer exceção sem tratamento (finding 9) devolve a página do depurador com traceback e código-fonte, e o console, protegido só por PIN, executa código Python no servidor.
Recommendation: debug desligado por padrão, controlado por variável de ambiente, com endereço e porta mantidos. Origens do CORS vindas de config, com padrão `*` para não quebrar clientes atuais (ver Pending Decisions).

### 7. [HIGH] Rotas acumulam todas as responsabilidades (AP-01)
File: routes/task_routes.py:1-299, routes/user_routes.py:1-211, routes/report_routes.py:1-223 (categorias em 157-223)
Description: cada blueprint lê a requisição, valida, consulta o banco, aplica regra e serializa. `report_routes.py` junta relatórios e o CRUD de categorias, e cobre as três entidades. Não existe camada de controller nem de service em uso.
Impact: nada se testa sem HTTP e banco, e cada mudança de regra exige mexer em vários handlers. Desci o finding para HIGH porque os models já isolam o mapeamento ORM e não há SQL solto.
Recommendation: RP-01. Rotas só com método, caminho e acesso. Controllers leem a requisição e montam a resposta, services ficam com a regra e os models com o dado. Categorias ganham blueprint, controller e service próprios.

### 8. [HIGH] Regra de negócio nas rotas (AP-08)
File: routes/task_routes.py:30-39, routes/task_routes.py:273-299, routes/report_routes.py:12-101, routes/report_routes.py:103-155, routes/user_routes.py:140-142, routes/user_routes.py:171-180
Description: o cálculo de atraso, as estatísticas por status e prioridade, a taxa de conclusão, a produtividade por usuário e a exclusão das tarefas de um usuário removido estão nos handlers. `summary_report` tem 89 linhas.
Impact: as regras ficam espalhadas e não dá para reaproveitá-las nem testá-las isoladas.
Recommendation: RP-07. `Task.is_overdue()` no model (já existe e ninguém chama), `ReportService` para estatísticas e `UserService.delete` para a remoção em cascata existente.

### 9. [HIGH] Entrada com tipo errado gera exceção sem tratamento (AP-12)
File: routes/task_routes.py:96, routes/task_routes.py:99, routes/task_routes.py:113, routes/task_routes.py:141-142, routes/task_routes.py:167-170, routes/task_routes.py:182, routes/task_routes.py:261, routes/task_routes.py:264, routes/user_routes.py:61, routes/user_routes.py:64, routes/user_routes.py:106, routes/user_routes.py:115, routes/report_routes.py:196-202
Description: o código chama `len()`, `<` e `re.match()` em campos do corpo sem checar o tipo (`priority: "a"`, `title: 123`, `email: 1`). `int(priority)` e `int(user_id)` na busca não tratam `ValueError`, e `','.join(tags)` falha se a lista tem algo que não é texto. `update_category` não confere se `data` é `None` antes de `'name' in data`.
Impact: o Flask devolve 500 em vez de 400, e com o debug ligado (finding 6) a resposta é a página do depurador. O processo não cai, porque o Flask isola a exceção por requisição.
Recommendation: RP-11 e RP-09. Validar tipo e presença na borda e levantar `ValidationError` (400) no formato `{'error': ...}`.

### 10. [MEDIUM] Consultas N+1 (AP-13)
File: routes/task_routes.py:41-57, routes/user_routes.py:22, routes/report_routes.py:53-56, routes/report_routes.py:163, routes/report_routes.py:15-28, routes/task_routes.py:275-281
Description: `GET /tasks` faz `User.query.get` e `Category.query.get` para cada tarefa. `len(u.tasks)` carrega a relação de cada usuário. A produtividade consulta as tarefas usuário a usuário, e `task_count` faz um COUNT por categoria. O resumo faz 11 COUNTs que dois `GROUP BY` resolveriam, e `/tasks/stats` faz 5.
Impact: o número de consultas cresce com a quantidade de registros.
Recommendation: RP-10. `GROUP BY` com `func.count` e carga das relações com `joinedload` ou `selectinload`.

### 11. [MEDIUM] Lógica duplicada (AP-16)
File: routes/task_routes.py:30-39, routes/task_routes.py:71-80, routes/task_routes.py:283-287, routes/user_routes.py:171-180, routes/report_routes.py:33-37, routes/report_routes.py:132-135, models/task.py:50-60, routes/task_routes.py:17-28, routes/user_routes.py:162-169, routes/task_routes.py:296, routes/report_routes.py:67, routes/report_routes.py:151, routes/user_routes.py:61, routes/user_routes.py:106, routes/task_routes.py:92-114, routes/task_routes.py:166-213
Description: o cálculo de atraso aparece 6 vezes, enquanto `Task.is_overdue()` existe e ninguém o chama. A serialização da tarefa é refeita à mão em vez de usar `to_dict()`, a taxa de conclusão é repetida 3 vezes (com `calculate_percentage` importado e sem uso) e a regex de e-mail, 2 vezes (com `validate_email` sem uso). A validação de tarefa é escrita duas vezes, e `process_task_data` repete tudo sem ser chamada.
Impact: uma regra muda num lugar e fica velha no outro, o que já aconteceu nas mensagens de data (finding 12).
Recommendation: RP-12. Uma função por regra, no model ou no service.

### 12. [MEDIUM] Validação ausente ou inconsistente (AP-15)
File: routes/task_routes.py:138, routes/task_routes.py:205, routes/user_routes.py:102-103, routes/user_routes.py:124-125, routes/report_routes.py:180, routes/report_routes.py:196-202, routes/task_routes.py:14, routes/user_routes.py:12, routes/report_routes.py:159
Description: criar e atualizar tarefa seguem regras diferentes, e a mensagem de data muda entre as duas ("... Use YYYY-MM-DD" e "Formato de data inválido"). `PUT /users` e `PUT /categories` aceitam `name` vazio ou `null` em coluna `nullable=False`, o que dá IntegrityError e 500. `active` aceita qualquer valor, e o efeito de um valor que não é booleano no SQLAlchemy precisa de teste. `color` não passa por `is_valid_color`, que existe. As listas não têm paginação.
Impact: dados inválidos viram 500, e as regras divergem entre criação e atualização.
Recommendation: RP-11. Validação única para criar e atualizar, mantendo cada mensagem atual. Nome vazio passa a ser recusado com 400 `Nome é obrigatório`. Paginação e cor ficam como pendência, porque mudariam o contrato.

### 13. [MEDIUM] Tratamento de erro repetido, genérico ou silencioso (AP-14)
File: routes/task_routes.py:13, routes/task_routes.py:62-63, routes/task_routes.py:137, routes/task_routes.py:151-154, routes/task_routes.py:204, routes/task_routes.py:221-223, routes/task_routes.py:236, routes/user_routes.py:87-90, routes/user_routes.py:130, routes/user_routes.py:149, routes/report_routes.py:186, routes/report_routes.py:207, routes/report_routes.py:221, utils/helpers.py:46, utils/helpers.py:49, utils/helpers.py:88
Description: são nove `except:` vazios e um `try/rollback/500` copiado em quase todos os handlers. `get_tasks` embrulha o handler inteiro num `except:` que esconde qualquer erro.
Impact: erros reais somem sem log, e o tratamento muda de rota para rota.
Recommendation: RP-09. Hierarquia `AppError` e tratador central (`{'error': msg}` com o status certo; exceção inesperada vira 500 `Erro interno` com log), com rollback da sessão no tratador.

### 14. [MEDIUM] API obsoleta (AP-18)
File: models/user.py:14, models/category.py:11, models/task.py:15, models/task.py:16, models/task.py:52, routes/task_routes.py:31, routes/task_routes.py:72, routes/task_routes.py:215, routes/task_routes.py:285, routes/user_routes.py:172, routes/report_routes.py:35, routes/report_routes.py:42, routes/report_routes.py:45, routes/report_routes.py:71, routes/report_routes.py:133, seed.py:66-74, services/notification_service.py:35, utils/helpers.py:38, routes/task_routes.py:42, routes/task_routes.py:51, routes/task_routes.py:67, routes/task_routes.py:117, routes/task_routes.py:122, routes/task_routes.py:158, routes/task_routes.py:188, routes/task_routes.py:195, routes/task_routes.py:227, routes/user_routes.py:29, routes/user_routes.py:94, routes/user_routes.py:136, routes/user_routes.py:155, routes/report_routes.py:105, routes/report_routes.py:192, routes/report_routes.py:213
Description: `datetime.utcnow()` está obsoleto no Python 3.12, e `Model.query.get(id)` emite `LegacyAPIWarning` no SQLAlchemy 2.x.
Impact: avisos hoje e quebra quando as APIs forem removidas.
Recommendation: RP-14. `db.session.get(Model, id)` e um helper `utc_now()` que devolve `datetime.now(timezone.utc)` sem fuso, para não mudar o formato das datas no banco nem nas respostas.

### 15. [MEDIUM] Aplicação sem fábrica, com banco criado no import (AP-10)
File: app.py:9-31, seed.py:2, services/notification_service.py:5-15
Description: `app` é global e a configuração é fixa. `db.create_all()` roda no import do módulo, e `seed.py` importa `app` direto. O `NotificationService` cria o `smtplib.SMTP` por dentro.
Impact: não dá para criar a aplicação com outra configuração (teste ou banco temporário), e importar o módulo já mexe no banco. Desci o finding para MEDIUM porque não há conexão manual nem estado compartilhado entre requisições.
Recommendation: RP-08. `create_app(config)` em `app.py`, com `python app.py` mantido, e o seed usando a fábrica.

### 16. [MEDIUM] Dependências fixadas em versões com falhas conhecidas e sem pin das transitivas (fora do catálogo)
File: requirements.txt:3, requirements.txt:5
Description: `flask-cors==4.0.0` e `requests==2.31.0` têm avisos públicos de segurança, corrigidos em flask-cors 4.0.2 e requests 2.32.0. Ainda não confirmei isso por ferramenta: vou rodar `pip-audit` na Fase 3. Werkzeug e SQLAlchemy não têm pin, então o build não é reproduzível.
Impact: falhas conhecidas instaladas por padrão.
Recommendation: subir flask-cors para 4.0.2, a mesma versão principal e a mesma API, e tirar `requests`, que não é usado.

### 17. [LOW] Números e textos mágicos (AP-20)
File: routes/task_routes.py:96, routes/task_routes.py:99, routes/task_routes.py:104, routes/task_routes.py:110, routes/task_routes.py:113, routes/task_routes.py:177, routes/task_routes.py:182, routes/user_routes.py:64, routes/user_routes.py:71, routes/user_routes.py:115, routes/user_routes.py:120, routes/report_routes.py:129, routes/report_routes.py:180, models/task.py:39, utils/helpers.py:110-116
Description: limites de título (3 e 200), prioridade (1 a 5), senha (4) e as listas de status e de papéis estão espalhados. As constantes de `helpers.py:110-116` existem e ninguém as usa.
Impact: mudar uma regra exige caçar literais.
Recommendation: RP-16. Constantes no model a que pertencem.

### 18. [LOW] Código morto e imports sem uso (AP-22)
File: app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, models/task.py:3, models/task.py:38-60, models/user.py:34-38, utils/helpers.py:1-116, services/notification_service.py:1-48, requirements.txt:4-6
Description: `os`, `sys`, `json`, `time`, `hashlib` e `re` são importados sem uso, assim como `format_date` e `calculate_percentage` em report_routes. Todo o `utils/helpers.py` e todo o `NotificationService` não são chamados (a busca no projeto não achou referências), nem `Task.validate_*`, `Task.is_overdue` e `User.is_admin`. `marshmallow` e `requests` não são importados em lugar nenhum.
Impact: ruído e uma segunda versão das regras (finding 11). O `NotificationService` ainda guarda uma lista em memória sem limite.
Recommendation: RP-16. Apagar o que não for reaproveitado. `is_overdue` vai para o service de tarefas e `python-dotenv` passa a ser usado pela config.

### 19. [LOW] Saída de console no lugar de log (AP-23)
File: routes/task_routes.py:149, routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, services/notification_service.py:21, services/notification_service.py:24, utils/helpers.py:39-41
Description: eventos e erros vão para o console com `print`.
Impact: não há nível, não dá para filtrar, e o print da linha 89 pode vazar dados (finding 3).
Recommendation: RP-16. `logging` via `current_app.logger`, sem dados pessoais. Os prints do `seed.py` são a saída do script e ficam.

### 20. [LOW] Nomes que não explicam (AP-21)
File: routes/report_routes.py:157-223, routes/report_routes.py:24-28, routes/task_routes.py:16, routes/user_routes.py:14, models/category.py:14
Description: o CRUD de categorias mora em `report_routes.py`. Há variáveis como `p1` a `p5`, `t`, `u`, `c`, `cat` e `d` fora de laços curtos.
Impact: fica difícil achar o código pelo nome.
Recommendation: RP-16. `category_routes.py` e nomes descritivos por dentro. Os campos da API não mudam.

## Deprecated APIs
| API em uso | Onde | Situação | Equivalente moderno |
|---|---|---|---|
| `datetime.utcnow()` | models/user.py:14, models/category.py:11, models/task.py:15-16, models/task.py:52, routes/task_routes.py:31, 72, 215, 285, routes/user_routes.py:172, routes/report_routes.py:35, 42, 45, 71, 133, seed.py:66-74, services/notification_service.py:35, utils/helpers.py:38 | Obsoleta desde Python 3.12 | `datetime.now(timezone.utc)` (gravado sem fuso para manter o formato) |
| `Model.query.get(id)` | routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227, routes/user_routes.py:29, 94, 136, 155, routes/report_routes.py:105, 192, 213 | Legada desde SQLAlchemy 2.0 (`LegacyAPIWarning`) | `db.session.get(Model, id)` |
| `Model.query` (filter_by, count, all) | todas as rotas e seed.py:11-13 | Legada no SQLAlchemy 2.x, sem remoção prevista | `db.select()` com `db.session.execute()`/`scalars()` |

Também verifiquei: Flask 3.0.0 (`before_first_request`, `FLASK_ENV` e `flask.__version__` não aparecem) e os módulos `imp`, `cgi` e `distutils` (sem uso). O projeto não tem lockfile.

## Proposed Architecture
```
task-manager-api/
├── app.py                  # ponto de entrada: create_app(), registra blueprints e erros; `python app.py` em 0.0.0.0:5000
├── config.py               # configuração do ambiente (.env via python-dotenv): banco, SECRET_KEY, TTL do token, debug, CORS
├── database.py             # instância db do Flask-SQLAlchemy (mantida)
├── errors.py               # AppError, ValidationError 400, AuthenticationError 401, ForbiddenError 403, NotFoundError 404, ConflictError 409
├── seed.py                 # carga inicial usando create_app e o hash novo
├── models/                 # entidades ORM, constantes e regras da própria entidade
│   ├── user.py             # hash seguro com migração do MD5, to_dict sem senha
│   ├── task.py             # is_overdue, status e prioridade válidos
│   └── category.py
├── services/               # regras de negócio e consultas compostas
│   ├── auth_service.py     # login, emissão e conferência do token assinado
│   ├── user_service.py
│   ├── task_service.py
│   ├── category_service.py
│   └── report_service.py   # estatísticas com GROUP BY
├── validators/             # validação de entrada, a mesma para criar e atualizar
├── controllers/            # leem request, chamam o service, montam a resposta
│   ├── auth_controller.py, user_controller.py, task_controller.py,
│   ├── category_controller.py, report_controller.py, system_controller.py
├── routes/                 # blueprints: só método, caminho e nível de acesso
│   ├── task_routes.py, user_routes.py, category_routes.py, report_routes.py, system_routes.py
└── middlewares/
    ├── auth.py             # require_auth(papéis, dono): 401 e 403
    └── error_handler.py    # tratador central de erros
```
Saem: `utils/helpers.py` e `services/notification_service.py` (código morto).

## Proposed Behavior Changes
Respostas novas: 401 `{"error": "Token inválido"}` (sem token, token adulterado ou vencido) e 403 `{"error": "Acesso negado"}`. "Dono" é o próprio usuário (`<id>` = id do token) ou, numa tarefa, o `user_id` dela. O papel é lido do banco a cada requisição.

| Endpoint | Hoje | Depois | Finding |
|---|---|---|---|
| GET /health, GET / | Público | **Público**, sem mudança | — |
| POST /login | `token: "fake-jwt-token-<id>"`; `user` traz `password` | **Público**; `token` assinado com validade no mesmo campo; `user` sem `password`; contas antigas entram com a mesma senha | 1, 3, 4 |
| POST /users | Público; aceita qualquer `role`; resposta com `password`; tipo errado gera 500 | **Público**; `role` diferente de `user` sem token de admin gera 403; resposta sem `password`; tipo errado gera 400 | 2, 3, 9 |
| GET /users | Público; lista e-mails de todos | **Administrador** | 1 |
| GET /users/<id> | Público; traz `password` | **Dono ou administrador**; sem `password` | 1, 3 |
| PUT /users/<id> | Público; troca `role`; nome vazio ou tipo errado gera 500 | **Dono ou administrador**; `role` só por admin (403); sem `password`; nome vazio ou tipo errado gera 400 | 2, 3, 9, 12 |
| DELETE /users/<id> | Público | **Dono ou administrador** (a remoção das tarefas continua) | 2 |
| GET /users/<id>/tasks | Público | **Usuário autenticado**, igual a GET /tasks, que já mostra essas tarefas | 1 |
| GET /tasks, GET /tasks/<id>, GET /tasks/stats | Público | **Usuário autenticado** | 1 |
| GET /tasks/search | Público; `priority` ou `user_id` não numérico gera 500 | **Usuário autenticado**; não numérico gera 400 | 1, 9 |
| POST /tasks | Público; tipo errado gera 500 | **Usuário autenticado**; tipo errado gera 400 | 1, 9 |
| PUT /tasks/<id> | Público; tipo errado gera 500 | **Dono da tarefa ou administrador**; tipo errado gera 400 | 1, 9 |
| DELETE /tasks/<id> | Público | **Dono da tarefa ou administrador** | 1 |
| GET /reports/summary | Público; produtividade de todos | **Administrador** | 1 |
| GET /reports/user/<id> | Público; traz e-mail | **Dono ou administrador** | 1 |
| GET /categories | Público | **Público**, sem mudança | — |
| POST /categories | Público | **Administrador** | 2 |
| PUT /categories/<id> | Público; sem corpo, nome vazio ou tipo errado gera 500 | **Administrador**; esses casos geram 400 | 2, 9, 12 |
| DELETE /categories/<id> | Público | **Administrador** | 2 |
| Qualquer rota com erro inesperado | Página do depurador Werkzeug com traceback | 500 `{"error": "Erro interno"}`, detalhe só no log | 6, 13 |

Mensagens dos 400 novos: reaproveito as que já existem (`Dados inválidos`, `Nome é obrigatório`, `Email inválido`, `Prioridade deve ser entre 1 e 5`, `Título é obrigatório`). Só a busca ganha a mensagem nova `Parâmetro inválido`. Nas rotas de dono, o token vem primeiro (401). Para quem não é admin e pede o id de outra pessoa, a resposta é 403 antes de qualquer 404.

## Pending Decisions
- **Papel `manager`:** o código não define nenhum privilégio para ele. Vou tratá-lo como `user` (menor privilégio). Se ele deve gerir tarefas de outros, é só incluí-lo nas rotas de dono ou admin.
- **Visibilidade das tarefas:** adotei o modelo de quadro da equipe, em que todo autenticado lê todas as tarefas. A alternativa (cada um vê só as próprias) muda os resultados de GET /tasks, /search e /stats, e é decisão de produto.
- **Tarefa sem `user_id`:** só um admin altera ou apaga.
- **Exclusão de usuário apaga as tarefas dele** (`routes/user_routes.py:140-142`). É uma regra existente e fica. Recomendo desativar (`active=false`) em vez de apagar o histórico.
- **Paginação** em GET /tasks, /users e /categories: mudaria o formato da resposta. Recomendo `?page=&per_page=` opcional num envelope versionado.
- **Política de senha** (mínimo de 4) e senhas fracas do seed: a regra fica. Recomendo pelo menos 8 caracteres e trocar as senhas do seed.
- **Validação de `color`** (`#RRGGBB`): hoje qualquer texto é aceito. Recomendo validar numa próxima versão.
- **CORS:** a origem passa a vir de `CORS_ORIGINS`, com padrão `*` para manter o comportamento atual. Recomendo restringir em produção.
- **Credenciais expostas no histórico** (`SECRET_KEY` e senha SMTP): trocar fora do código, porque continuam no git.
- **Notificações por e-mail:** o serviço nunca foi ligado e sai. Se a funcionalidade for desejada, ela volta com SMTP configurado pelo ambiente.
- **Busca com `%` e `_`:** esses caracteres funcionam como curinga no `LIKE`. Escapá-los muda os resultados, então fica como recomendação.
- **Execução:** `python app.py` em `0.0.0.0:5000` continua igual. O debug sai do padrão e passa a ser ligado com `FLASK_DEBUG=1`.

================================
Total: 20 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
