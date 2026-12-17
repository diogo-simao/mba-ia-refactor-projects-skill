================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python (versão não declarada; o ambiente indicado usa 3.12)
Framework:     Flask 3.0.0 + Flask-SQLAlchemy 3.1.1 (SQLAlchemy 2.x)
Dependencies:  flask-cors 4.0.0, marshmallow 3.20.1 (sem uso), requests 2.31.0 (sem uso), python-dotenv 1.0.0 (sem uso)
Domain:        API de gerenciamento de tarefas (tasks, usuários, categorias, relatórios)
Architecture:  Parcial / separada só no nome: há `models/`, `routes/`, `services/` e `utils/`, mas as rotas fazem tudo (HTTP, validação, regra, consulta e serialização), não há controllers, o service e os helpers não são usados e não existe tratador central de erros
Source files:  12 files analyzed (1155 linhas; 3 `__init__.py` vazios fora da conta)
DB tables:     users, tasks, categories (SQLite `sqlite:///tasks.db`, persistente, criado por `db.create_all()` no import de `app.py`, com dados iniciais vindos de `seed.py`)
Endpoints:     22
================================

**Inventário de endpoints** (lista de conferência da Fase 3)

| # | Método | Caminho | Arquivo:linha |
|---|---|---|---|
| 1 | GET | `/health` | app.py:22 |
| 2 | GET | `/` | app.py:26 |
| 3 | GET | `/tasks` | routes/task_routes.py:11 |
| 4 | GET | `/tasks/<id>` | routes/task_routes.py:65 |
| 5 | POST | `/tasks` | routes/task_routes.py:85 |
| 6 | PUT | `/tasks/<id>` | routes/task_routes.py:156 |
| 7 | DELETE | `/tasks/<id>` | routes/task_routes.py:225 |
| 8 | GET | `/tasks/search` | routes/task_routes.py:240 |
| 9 | GET | `/tasks/stats` | routes/task_routes.py:273 |
| 10 | GET | `/users` | routes/user_routes.py:10 |
| 11 | GET | `/users/<id>` | routes/user_routes.py:27 |
| 12 | POST | `/users` | routes/user_routes.py:42 |
| 13 | PUT | `/users/<id>` | routes/user_routes.py:92 |
| 14 | DELETE | `/users/<id>` | routes/user_routes.py:134 |
| 15 | GET | `/users/<id>/tasks` | routes/user_routes.py:153 |
| 16 | POST | `/login` | routes/user_routes.py:185 |
| 17 | GET | `/reports/summary` | routes/report_routes.py:12 |
| 18 | GET | `/reports/user/<id>` | routes/report_routes.py:103 |
| 19 | GET | `/categories` | routes/report_routes.py:157 |
| 20 | POST | `/categories` | routes/report_routes.py:167 |
| 21 | PUT | `/categories/<id>` | routes/report_routes.py:190 |
| 22 | DELETE | `/categories/<id>` | routes/report_routes.py:211 |

================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 / Flask-SQLAlchemy 3.1.1
Files:   12 analyzed | ~1155 lines of code
Date:    2026-12-16

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 6 | LOW: 4

As camadas existem só no nome. Os três arquivos de rotas concentram validação, regra de negócio, consultas e serialização, e a segurança é fraca de ponta a ponta: login com token falso, hash MD5 da senha devolvido nas respostas, segredos no código e servidor com debug ligado. A ordem de correção começa pela segurança (findings 1 a 5), depois a entrada que derruba requisições (6) e por último a redistribuição em controllers e services (7 a 9).

## Findings

### 1. [CRITICAL] Autenticação falsa (AP-07)
File: routes/user_routes.py:207-211, routes/user_routes.py:52, routes/user_routes.py:71-72, routes/user_routes.py:119-122
Description: `login` devolve `'token': 'fake-jwt-token-' + str(user.id)`. O token é previsível e nenhuma rota o confere. `POST /users` aceita `role` do corpo (`'admin'` incluso), e `PUT /users/<id>` troca o `role` de qualquer usuário sem saber quem chama.
Impact: quem consome a API acredita estar autenticado, mas qualquer um forja o token de qualquer usuário trocando o número. Qualquer pessoa se cadastra como admin ou promove outra conta.
Recommendation: emitir um token assinado com `SECRET_KEY` (o `itsdangerous` já vem com o Flask) no mesmo campo `token`. Exigir o token nas rotas e restringir `role` no cadastro mudaria o contrato, por isso ficam em Pending Decisions.

### 2. [CRITICAL] Hash de senha na resposta (AP-05)
File: models/user.py:16-25 (campo na linha 21), usado em routes/user_routes.py:33, routes/user_routes.py:85-86, routes/user_routes.py:129, routes/user_routes.py:209
Description: `User.to_dict()` inclui `'password': self.password`, que é o hash MD5. Ele sai em `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e no `user` de `POST /login`.
Impact: qualquer chamador obtém o hash MD5 sem salt de qualquer usuário. Isso se quebra em segundos com tabelas prontas (o seed usa `1234`, `abcd`, `pass`).
Recommendation: tirar `password` do `to_dict()` (RP-05).

### 3. [CRITICAL] Senha com MD5 sem salt (AP-04)
File: models/user.py:27-32, routes/user_routes.py:64, routes/user_routes.py:115
Description: `set_password` grava `hashlib.md5(pwd.encode()).hexdigest()` e `check_password` compara com `==`, sem tempo constante. O mínimo é de 4 caracteres.
Impact: os hashes vazados (finding 2) ou um dump do banco revelam as senhas na hora.
Recommendation: usar `werkzeug.security.generate_password_hash` / `check_password_hash` (a lib já vem com o Flask). No login, aceitar o hash MD5 antigo com `hmac.compare_digest` e regravar no formato novo, para que os usuários de bancos existentes continuem entrando.

### 4. [CRITICAL] Credenciais no código (AP-03)
File: app.py:13, services/notification_service.py:7-10
Description: `SECRET_KEY = 'supe***'` fixo. `NotificationService` traz servidor, usuário (`task***`) e senha SMTP (`senh***`) literais.
Impact: quem lê o repositório assina tokens e sessões válidos e usa a conta de e-mail.
Recommendation: ler `SECRET_KEY` do ambiente em `config.py`, via `python-dotenv` (que já é dependência), e criar `.env.example` sem valores. Sem a variável, gerar uma chave aleatória por processo, para não quebrar `python app.py`. As credenciais SMTP saem junto com o serviço morto (finding 17).

### 5. [HIGH] Debug ligado em 0.0.0.0 (AP-11)
File: app.py:34
Description: `app.run(debug=True, host='0.0.0.0', port=5000)`.
Impact: qualquer exceção (ver finding 6) mostra a página do debugger Werkzeug com stack trace e o console interativo, acessível pela rede.
Recommendation: debug desligado por padrão e ligado só por `FLASK_DEBUG`, mantendo host e porta.

### 6. [HIGH] Entrada do cliente que vira exceção não tratada (AP-12)
File: routes/task_routes.py:87-96, routes/task_routes.py:99, routes/task_routes.py:113, routes/task_routes.py:140-144, routes/task_routes.py:162-169, routes/task_routes.py:182, routes/task_routes.py:209-213, routes/task_routes.py:261, routes/task_routes.py:264, routes/user_routes.py:44-49, routes/user_routes.py:61, routes/user_routes.py:64, routes/user_routes.py:102-103, routes/user_routes.py:106, routes/user_routes.py:115, routes/user_routes.py:124-125, routes/user_routes.py:187-201, models/user.py:29, models/user.py:32, routes/report_routes.py:196-202
Description: os campos são usados sem conferir o tipo. `len(title)` com número, `priority < 1` com string ou `null`, `int(request.args['priority'])` com texto, `re.match` com email não-string, `pwd.encode()` com senha numérica no login, `data.get` com corpo JSON em lista e `'name' in data` com corpo `null` em `PUT /categories` geram `TypeError`/`AttributeError`/`ValueError`. `tags` numérico (`task_routes.py:144`) é gravado e depois quebra `to_dict()` (`models/task.py:35`) em toda listagem. `name: null` em `PUT /users` vira `IntegrityError` → 500.
Impact: erro do cliente vira 500 (com página do debugger, finding 5). Um `tags` inválido grava um registro que derruba `GET /tasks` para todo mundo (precisa de teste na linha de base).
Recommendation: validar tipo e presença numa camada de validação e devolver 400 no formato `{"error": ...}` (RP-09/RP-11).

### 7. [HIGH] Regra de negócio nas rotas (AP-08)
File: routes/task_routes.py:30-39, routes/task_routes.py:71-80, routes/task_routes.py:274-299, routes/user_routes.py:140-142, routes/user_routes.py:171-180, routes/report_routes.py:13-101, routes/report_routes.py:104-155
Description: o cálculo de atraso, as estatísticas, a taxa de conclusão, a classificação de prioridade (`priority <= 2`) e a exclusão em cascata das tasks do usuário estão nos handlers. `summary_report` tem 89 linhas, e `create_task` (70), `update_task` (68), `get_tasks` (52) e `user_report` (52) passam de 40. O model já tem `Task.is_overdue()` (models/task.py:50-60) e ninguém o chama.
Impact: a regra não se testa sem HTTP e fica divergente entre endpoints.
Recommendation: mover para o model (`is_overdue`) e para services (`report_service`, `task_service`, `user_service`) (RP-07).

### 8. [HIGH] Rotas como camada única e domínio misturado (AP-01, rebaixado para HIGH)
File: routes/task_routes.py:1-299, routes/user_routes.py:1-211, routes/report_routes.py:157-223
Description: cada arquivo de rota declara URL, lê a requisição, valida, consulta o ORM, decide regra e serializa. `report_routes.py` ainda contém o CRUD de categorias. Não existem controllers. Rebaixado de CRITICAL porque models e configuração do banco já estão separados.
Impact: qualquer mudança mexe em tudo, e não há como testar regra ou acesso a dados isoladamente.
Recommendation: separar em `routes/` (só URL), `controllers/` (HTTP) e `services/` (regra e consultas), com `categories` em arquivos próprios (RP-01).

### 9. [HIGH] Dependências criadas internamente e efeitos no import (AP-10)
File: services/notification_service.py:5-10, services/notification_service.py:15, app.py:9-31, seed.py:2
Description: `NotificationService` cria `smtplib.SMTP` dentro do método com configuração fixa. `app.py` cria a aplicação, registra tudo e roda `db.create_all()` no import do módulo, sem fábrica. `seed.py` depende desse efeito colateral.
Impact: não dá para subir a aplicação com outra configuração (teste, outro banco) sem editar o código, e importar `app` já toca o banco.
Recommendation: `create_app(config)` em `app.py`, com `config.py` (RP-08).

### 10. [MEDIUM] Tratamento de erro repetido, genérico e silencioso (AP-14)
File: routes/task_routes.py:13, routes/task_routes.py:62-63, routes/task_routes.py:137, routes/task_routes.py:146-154, routes/task_routes.py:204, routes/task_routes.py:217-223, routes/task_routes.py:231-238, routes/user_routes.py:67-69, routes/user_routes.py:80-90, routes/user_routes.py:127-132, routes/user_routes.py:144-151, routes/report_routes.py:182-188, routes/report_routes.py:204-209, routes/report_routes.py:217-223, utils/helpers.py:46, utils/helpers.py:49, utils/helpers.py:88
Description: são nove `except:` vazios e o mesmo bloco `try/commit/rollback` repetido em oito handlers. `get_tasks` engole qualquer erro em `'Erro interno'` sem log. Não existe tratador central: exceções não previstas viram a página HTML do Flask. A checagem de email duplicado (`user_routes.py:67-69`) seguida do insert não trata o `IntegrityError` da constraint `unique`, e uma corrida vira 500.
Impact: as falhas somem sem rastro, o formato de erro é inconsistente e conflito do cliente vira 500.
Recommendation: exceção de domínio (`ApiError`) + `errorhandler` central em JSON, com log da exceção; `IntegrityError` de email → 409 (RP-09).

### 11. [MEDIUM] Validação ausente e inconsistente (AP-15)
File: routes/task_routes.py:92-100, routes/task_routes.py:113, routes/task_routes.py:136-138, routes/task_routes.py:166-171, routes/task_routes.py:203-205, routes/user_routes.py:102-103, routes/user_routes.py:124-125, routes/report_routes.py:173-180, routes/report_routes.py:196-202, routes/task_routes.py:14, routes/user_routes.py:12, routes/report_routes.py:159
Description: `priority` 2.5 passa (`1 <= 2.5 <= 5`) e é gravado numa coluna `Integer`. Criação e atualização de task validam de jeitos diferentes, com mensagens diferentes para a mesma falha (`'Formato de data inválido. Use YYYY-MM-DD'` × `'Formato de data inválido'`). `PUT /users` aceita `name` vazio e `active` de qualquer tipo. Categoria não valida `color` (`is_valid_color` existe e não é usado) nem `name` no update. As listas não têm paginação.
Impact: dados inválidos no banco e comportamento diferente para a mesma entrada.
Recommendation: um validador por entidade, usado na criação e na atualização, mantendo as mensagens atuais de cada endpoint (RP-11). O que hoje é aceito e não corrompe dados (formato de cor, paginação) fica em Pending Decisions.

### 12. [MEDIUM] Consultas N+1 (AP-13)
File: routes/task_routes.py:41-57, routes/user_routes.py:22, routes/report_routes.py:19-28, routes/report_routes.py:53-56, routes/report_routes.py:163, routes/task_routes.py:275-281
Description: `User.query.get`/`Category.query.get` para cada task, `len(u.tasks)` carregado sob demanda para cada usuário, `Task.query.filter_by(user_id=u.id)` para cada usuário e `count()` para cada categoria. `summary_report` faz 12 `COUNT` em sequência, e `task_stats` mais 5, além de carregar todas as tasks.
Impact: o número de consultas cresce linearmente com usuários, categorias e tasks.
Recommendation: `GROUP BY` com `func.count` e `joinedload`/`selectinload` (RP-10).

### 13. [MEDIUM] Lógica duplicada (AP-16)
File: routes/task_routes.py:30-39, routes/task_routes.py:71-80, routes/task_routes.py:284-287, routes/user_routes.py:171-180, routes/report_routes.py:33-43, routes/report_routes.py:132-135, models/task.py:50-60, routes/task_routes.py:17-28, models/task.py:23-36, routes/task_routes.py:296, routes/report_routes.py:67, routes/report_routes.py:151, utils/helpers.py:14-17, routes/user_routes.py:61, routes/user_routes.py:106, utils/helpers.py:19-23, utils/helpers.py:57-108
Description: o cálculo de atraso aparece em seis lugares, além do `is_overdue` não usado. `get_tasks` reescreve o `to_dict()` campo a campo. A taxa de conclusão está em três lugares, e `calculate_percentage` é importado e não é chamado. A regex de email está duplicada, com `validate_email` sem uso. `process_task_data` repete a validação de task das rotas.
Impact: uma mudança de regra precisa ser feita em vários pontos e eles já divergem.
Recommendation: uma única fonte para cada regra (RP-12).

### 14. [MEDIUM] APIs obsoletas (AP-18)
File: models/category.py:11, models/task.py:15-16, models/task.py:52, models/user.py:14, routes/report_routes.py:35, routes/report_routes.py:42, routes/report_routes.py:45, routes/report_routes.py:71, routes/report_routes.py:133, routes/task_routes.py:31, routes/task_routes.py:72, routes/task_routes.py:215, routes/task_routes.py:285, routes/user_routes.py:172, seed.py:66-74, services/notification_service.py:35, utils/helpers.py:38, routes/task_routes.py:42, routes/task_routes.py:51, routes/task_routes.py:67, routes/task_routes.py:117, routes/task_routes.py:122, routes/task_routes.py:158, routes/task_routes.py:188, routes/task_routes.py:195, routes/task_routes.py:227, routes/user_routes.py:29, routes/user_routes.py:94, routes/user_routes.py:136, routes/user_routes.py:155, routes/report_routes.py:105, routes/report_routes.py:192, routes/report_routes.py:213
Description: `datetime.utcnow()` (obsoleto no Python 3.12) e `Model.query.get()` (legado no SQLAlchemy 2.0, gera `LegacyAPIWarning`).
Impact: avisos em execução e remoção futura.
Recommendation: um `utcnow()` próprio, com `datetime.now(timezone.utc).replace(tzinfo=None)` para manter o formato naive das datas no JSON, e `db.session.get(Model, id)` (RP-14).

### 15. [MEDIUM] Dependências desatualizadas com vulnerabilidades públicas (fora do catálogo)
File: requirements.txt:3, requirements.txt:5
Description: `flask-cors==4.0.0` tem avisos públicos corrigidos em versões posteriores (por exemplo, CVE-2024-1681, corrigida na 4.0.1). `requests==2.31.0` tem CVE-2024-35195, mas o pacote nem é usado (finding 17). Ainda falta confirmar com `pip-audit`.
Impact: risco herdado de terceiros.
Recommendation: rodar `pip-audit` no container da Fase 3. Se confirmar, subir `flask-cors` para a versão de correção da mesma linha (4.0.x). Saltos de versão maior ficam em Pending Decisions.

### 16. [LOW] Números e textos mágicos (AP-20)
File: routes/task_routes.py:96, routes/task_routes.py:99, routes/task_routes.py:110, routes/task_routes.py:113, routes/task_routes.py:167, routes/task_routes.py:169, routes/task_routes.py:177, routes/task_routes.py:182, models/task.py:39, models/task.py:46, utils/helpers.py:75, routes/user_routes.py:64, routes/user_routes.py:71, routes/user_routes.py:115, routes/user_routes.py:120, routes/report_routes.py:24-28, routes/report_routes.py:45, routes/report_routes.py:129, routes/report_routes.py:180, utils/helpers.py:110-116
Description: a lista de status aparece em quatro lugares e a de roles em dois. Os limites 3/200 (título), 4 (senha), 1–5 (prioridade), 7 dias e `<= 2` (alta prioridade) estão soltos, e há `'#000000'` duplicado. As constantes de `helpers.py:110-116` existem e ninguém as usa.
Impact: as regras divergem quando alguém altera só um dos lugares.
Recommendation: constantes nos models (RP-16).

### 17. [LOW] Código morto e imports sem uso (AP-22)
File: app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, models/task.py:3, models/task.py:38-48, models/user.py:34-38, utils/helpers.py:3-7, utils/helpers.py:9-116, services/notification_service.py:1-48, requirements.txt:4-6
Description: há imports sem uso (`os`, `sys`, `json`, `time`, `hashlib`, `math`, `format_date`, `calculate_percentage`) e funções que ninguém chama (`validate_status`, `validate_priority`, `is_admin`, todo o `helpers.py`). `NotificationService` nunca é instanciado. `marshmallow`, `requests` e `python-dotenv` não são importados (confirmado por busca no projeto).
Impact: ruído, uma segunda versão das regras e superfície de ataque (credenciais SMTP).
Recommendation: remover. `python-dotenv` passa a ser usado em `config.py`, e `NotificationService` é removido (ver Pending Decisions).

### 18. [LOW] `print` no lugar de log (AP-23)
File: routes/task_routes.py:149, routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, services/notification_service.py:21, services/notification_service.py:24, utils/helpers.py:39-41
Description: os eventos e erros são registrados com `print`. As saídas do `seed.py` são de CLI e não entram aqui.
Impact: sem nível nem destino configurável, e os erros se perdem.
Recommendation: `logging` / `current_app.logger` (RP-16).

### 19. [LOW] Nomes que não explicam (AP-21)
File: routes/report_routes.py:1-223, routes/report_routes.py:24-28, routes/task_routes.py:16, routes/user_routes.py:14, routes/report_routes.py:161, utils/helpers.py:83, models/category.py:14
Description: `report_routes.py` também guarda o CRUD de categorias. Há `p1`…`p5`, `t`, `u`, `c`, `cat`, `d` e `p` fora de laços curtos.
Impact: o código e os arquivos são mais difíceis de ler e de achar.
Recommendation: renomear por dentro, sem mudar campos do contrato (RP-16).

Itens do catálogo verificados sem ocorrência: AP-02 (todas as consultas usam o ORM com parâmetros; o `like(f'%{query}%')` em task_routes.py:252-253 é bind parameter), AP-06 (não há rota administrativa, de debug nem de reset), AP-09 (só a lista `notifications` do serviço morto), AP-17 (`delete_user` apaga tasks e usuário num único commit com rollback; a exclusão de categoria depende do `relationship` padrão gravar `NULL` em `tasks.category_id`, o que será conferido na linha de base) e AP-19 (não aplicável).

## Deprecated APIs
| API em uso | Onde | Situação | Equivalente moderno |
|---|---|---|---|
| `datetime.utcnow()` | models/category.py:11, models/task.py:15-16, 52, models/user.py:14, routes/task_routes.py:31, 72, 215, 285, routes/user_routes.py:172, routes/report_routes.py:35, 42, 45, 71, 133, seed.py:66-74, services/notification_service.py:35, utils/helpers.py:38 | Obsoleta desde o Python 3.12 | `datetime.now(timezone.utc)` (sem tzinfo, para manter o formato) |
| `Model.query.get(id)` | routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227, routes/user_routes.py:29, 94, 136, 155, routes/report_routes.py:105, 192, 213 | Legada desde o SQLAlchemy 2.0 (`LegacyAPIWarning`) | `db.session.get(Model, id)` |
| `Model.query` (filter_by/count/all) | rotas em geral | Legada no SQLAlchemy 2.0, sem remoção prevista | `db.select()` + `db.session.execute()` |

## Proposed Architecture
```
task-manager-api/
├── app.py              # ponto de entrada: create_app() e app.run (continua `python app.py`, porta 5000)
├── config.py           # configuração a partir de variáveis de ambiente / .env
├── database.py         # instância do SQLAlchemy (mantido)
├── errors.py           # ApiError e tratador central de erros em JSON
├── models/             # Task, User, Category: colunas, to_dict, regras da entidade (is_overdue, hash de senha, constantes)
├── services/           # regra de negócio e consultas: task, user, auth, category, report
├── controllers/        # lê a requisição, valida, chama o service e monta a resposta
├── routes/             # blueprints só com URL → controller (tasks, users, auth, categories, reports, health)
├── utils/              # validação de payload e utilitário de data (utcnow)
├── seed.py             # carga inicial via create_app()
├── .env.example        # variáveis sem valores reais
└── README.md
```

## Proposed Behavior Changes
| Endpoint | Hoje | Depois | Finding |
|---|---|---|---|
| GET /users/<id>, POST /users, PUT /users/<id>, POST /login (`user`) | Devolve `password` (hash MD5) | Campo `password` removido da resposta | 2 |
| POST /login | `token` = `fake-jwt-token-<id>` | `token` = valor assinado com `SECRET_KEY` (mesmo campo) | 1 |
| POST/PUT /tasks, /users, /categories, POST /login | Corpo JSON que não é objeto (lista, string, número) → 500 | 400 `{"error": "Dados inválidos"}` | 6 |
| PUT /categories/<id> | Corpo `null` → 500 | 400 `{"error": "Dados inválidos"}` | 6 |
| POST/PUT /tasks | `title` não-string → 500 | 400 `{"error": "Título inválido"}` | 6 |
| POST/PUT /tasks | `priority` string, `null` ou não inteiro → 500 (ou 201 gravando 2.5) | 400 `{"error": "Prioridade inválida"}` | 6, 11 |
| POST/PUT /tasks | `tags` que não é string nem lista de strings → 500 ou registro que quebra a listagem | 400 `{"error": "Tags inválidas"}` | 6 |
| POST/PUT /tasks | `user_id`/`category_id` de tipo inesperado (objeto, lista) → 500 | 404 com a mensagem atual de não encontrado | 6 |
| GET /tasks/search | `priority`/`user_id` não numéricos → 500 | 400 `{"error": "Prioridade inválida"}` / `{"error": "Usuário inválido"}` | 6 |
| POST/PUT /users | `email`/`password`/`name` não-string → 500 | 400 com `Email inválido` / `Senha inválida` / `Nome é obrigatório` | 6 |
| PUT /users/<id> | `name` vazio ou `null` → 500 | 400 `{"error": "Nome é obrigatório"}` | 6, 11 |
| PUT /users/<id> | `active` não booleano → 500 | 400 `{"error": "Campo active inválido"}` (0/1 continuam aceitos, se a linha de base confirmar que hoje funcionam) | 6 |
| PUT /categories/<id>, POST /categories | `name` vazio/`null`, ou `name`/`color`/`description` de tipo inválido → 500 | 400 `{"error": "Nome é obrigatório"}` / `{"error": "Dados inválidos"}` | 6 |
| POST /login | `email`/`password` não-string → 500 | 400 `{"error": "Dados inválidos"}` | 6 |
| POST /users | Corrida com email duplicado → 500 | 409 `{"error": "Email já cadastrado"}` | 10 |
| Qualquer rota | Exceção inesperada → página HTML do debugger Werkzeug (500) | 500 `{"error": "Erro interno"}`, com debug desligado por padrão (`FLASK_DEBUG=1` religa) | 5, 10 |

Erros do próprio Flask (404 de rota inexistente, 405, 415 sem `Content-Type: application/json`, 400 de JSON malformado) continuam como hoje.

## Pending Decisions
- **Autenticação nas rotas:** todas as rotas, inclusive as que alteram e apagam usuários, continuam abertas, e o token assinado ainda não é exigido. Recomendação: exigir `Authorization: Bearer <token>` nas rotas de escrita numa versão nova da API.
- **`role` no cadastro público:** `POST /users` continua aceitando `admin`/`manager`, e `PUT /users` continua trocando `role`. Recomendação: só admin autenticado define papel.
- **Usuários com hash MD5 antigo:** eles migram no próximo login. Quem nunca entrar fica com MD5. Recomendação: forçar a troca de senha.
- **Senha mínima de 4 caracteres:** mantida. Recomendação: 8 ou mais.
- **Paginação** em `/tasks`, `/users` e `/categories`: mantido o retorno completo.
- **Formato de `color` (`#RRGGBB`) e limites de tamanho de nome e descrição de categoria:** hoje aceitos. Recomendação: validar numa versão nova.
- **`DELETE /users/<id>` apaga as tasks do usuário:** regra atual mantida. Recomendação: avaliar reatribuição ou soft delete.
- **`NotificationService`:** será removido por não ter nenhuma chamada e conter credenciais. Se for necessário, reintroduzir com configuração por ambiente e ligado a um evento definido.
- **CORS aberto a qualquer origem** (sem credenciais): mantido. Recomendação: lista de origens por `CORS_ORIGINS`.
- **Atualizações de versão maior de dependências** (por exemplo, `flask-cors` 5/6): fora do escopo.

================================
Total: 19 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
