================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python (versão não declarada; a imagem alvo é 3.12)
Framework:     Flask 3.1.1
Dependencies:  flask==3.1.1, flask-cors==5.0.1, sqlite3 (biblioteca padrão)
Domain:        API de e-commerce (produtos, usuários, pedidos, itens de pedido, relatório de vendas)
Architecture:  Separada só no nome: `app.py` cuida da config, das rotas, do SQL administrativo e da inicialização; `controllers.py` mistura HTTP, validação, notificações e SQL (health); `models.py` concentra SQL de 4 domínios e regra de desconto; `database.py` cria uma conexão global, o esquema e o seed
Source files:  4 files analyzed (780 linhas, todos lidos por inteiro)
DB tables:     produtos, usuarios, pedidos, itens_pedido (SQLite persistente em `loja.db`)
Endpoints:     19
================================

**Inventário de endpoints** (é a lista que a Fase 3 vai conferir)

| # | Método | Caminho | Arquivo:linha |
|---|---|---|---|
| 1 | GET | `/produtos` | app.py:11 → controllers.py:5 |
| 2 | GET | `/produtos/busca` (`q`, `categoria`, `preco_min`, `preco_max`) | app.py:12 → controllers.py:111 |
| 3 | GET | `/produtos/<int:id>` | app.py:13 → controllers.py:14 |
| 4 | POST | `/produtos` | app.py:14 → controllers.py:24 |
| 5 | PUT | `/produtos/<int:id>` | app.py:15 → controllers.py:64 |
| 6 | DELETE | `/produtos/<int:id>` | app.py:16 → controllers.py:98 |
| 7 | GET | `/usuarios` | app.py:18 → controllers.py:128 |
| 8 | GET | `/usuarios/<int:id>` | app.py:19 → controllers.py:136 |
| 9 | POST | `/usuarios` | app.py:20 → controllers.py:146 |
| 10 | POST | `/login` | app.py:21 → controllers.py:167 |
| 11 | POST | `/pedidos` | app.py:23 → controllers.py:188 |
| 12 | GET | `/pedidos` | app.py:24 → controllers.py:229 |
| 13 | GET | `/pedidos/usuario/<int:usuario_id>` | app.py:25 → controllers.py:222 |
| 14 | PUT | `/pedidos/<int:pedido_id>/status` | app.py:26 → controllers.py:237 |
| 15 | GET | `/relatorios/vendas` | app.py:28 → controllers.py:257 |
| 16 | GET | `/health` | app.py:30 → controllers.py:264 |
| 17 | GET | `/` | app.py:32 |
| 18 | POST | `/admin/reset-db` | app.py:47 |
| 19 | POST | `/admin/query` | app.py:59 |

================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code
Date:    2026-12-16

## Summary
CRITICAL: 5 | HIGH: 6 | MEDIUM: 5 | LOW: 4

A API está exposta: qualquer pessoa pode rodar SQL arbitrário ou apagar o banco pelas rotas `/admin`, entrar como Admin por SQL injection no `/login` e ler as senhas em texto puro de todos os usuários em `/usuarios`. A prioridade é fechar `/admin`, parametrizar todo o SQL, aplicar hash nas senhas e tirá-las das respostas. Depois disso vêm a conexão global compartilhada entre threads e a separação em camadas.

## Findings

### 1. [CRITICAL] Operação perigosa ou privilegiada sem proteção (AP-06)
File: app.py:47-57, app.py:59-78
Description: `reset_database` apaga as 4 tabelas, e `executar_query` executa e faz commit de qualquer SQL vindo em `{"sql": ...}`. Nenhuma das duas confere quem chamou.
Impact: qualquer cliente da rede (o servidor escuta em `0.0.0.0`) lê, altera ou apaga o banco inteiro com uma requisição, por exemplo `{"sql": "SELECT email, senha FROM usuarios"}`.
Recommendation: exigir o cabeçalho `X-Admin-Token` igual à variável `ADMIN_TOKEN` (comparação em tempo constante) e responder 403 `{"erro": ...}` quando ele faltar ou estiver errado. Sem `ADMIN_TOKEN` definido, as rotas ficam sempre bloqueadas.

### 2. [CRITICAL] Injeção de SQL (AP-02)
File: models.py:28, models.py:47-50, models.py:57-61, models.py:68, models.py:92, models.py:109-111, models.py:126-129, models.py:140, models.py:149-151, models.py:155, models.py:158-161, models.py:163-166, models.py:174, models.py:188, models.py:192, models.py:220, models.py:224, models.py:280, models.py:289-299
Description: todo o SQL é montado com `+`. Os casos mais graves usam texto do cliente sem conversão nenhuma: `login_usuario` (email e senha), `criar_produto` e `atualizar_produto` (nome, descrição e categoria), `criar_usuario`, `buscar_produtos` (`q` e `categoria`) e `criar_pedido` (`produto_id` e `quantidade` vêm do JSON sem conversão para número). Os ids das rotas passam pelo conversor `<int:>`, então o risco ali é menor, mas o padrão é o mesmo.
Impact: o e-mail `' OR 1=1 --` no `/login` devolve o primeiro usuário (Admin) sem senha. Em `/produtos/busca?q=` dá para ler qualquer tabela via `UNION`. Um nome com apóstrofo (`Pão d'água`) gera erro 500 em vez de ser gravado.
Recommendation: usar parâmetros `?` em todas as consultas, incluindo os filtros dinâmicos de `buscar_produtos`, e validar os tipos de `produto_id`, `quantidade` e `usuario_id` antes de chegar ao banco.

### 3. [CRITICAL] Dado sensível em resposta (AP-05)
File: models.py:83, models.py:99, controllers.py:286-289
Description: `get_todos_usuarios` e `get_usuario_por_id` serializam o campo `senha`, que vai em `GET /usuarios` e `GET /usuarios/<id>`. O `health_check` devolve `secret_key` (`minh***`), `db_path` e `debug`.
Impact: qualquer cliente obtém a senha de todos os usuários (hoje em texto puro, ver #4) e a configuração interna do servidor.
Recommendation: tirar `senha` do serializador de usuário e `secret_key`, `db_path` e `debug` do `/health`.

### 4. [CRITICAL] Senha sem proteção adequada (AP-04)
File: models.py:109-111, models.py:126-129, database.py:76-78
Description: `criar_usuario` grava a senha como veio, e `login_usuario` compara texto puro dentro do SQL. O seed também grava as senhas (`admi***`, `1234***`, `senh***`) em claro.
Impact: um vazamento do `loja.db` ou da API (#3) expõe todas as senhas, que os usuários costumam reaproveitar em outros serviços.
Recommendation: usar `werkzeug.security` (`generate_password_hash` e `check_password_hash`, com scrypt e salt), que já vem instalado com o Flask. Na inicialização, migrar uma vez as senhas em texto puro de bancos existentes, para que os logins atuais continuem funcionando.

### 5. [CRITICAL] God File / responsabilidades misturadas (AP-01)
File: models.py:1-314, app.py:1-88, database.py:7-86, controllers.py:264-292
Description: `models.py` cobre produtos, usuários, pedidos e relatório, com SQL, serialização e regra de desconto. `app.py` junta config, registro de rotas, SQL administrativo e bootstrap. `get_db` abre a conexão, cria o esquema e faz o seed. `health_check` executa SQL dentro do controller.
Impact: qualquer mudança mexe em arquivos que servem a todos os domínios, e não dá para testar uma regra sem banco real nem HTTP.
Recommendation: criar a fábrica `create_app`, um Blueprint por domínio, controllers, models por entidade, services para pedido e relatório, a camada de banco separada do seed e um tratador central de erros.

### 6. [HIGH] Autenticação ausente (AP-07)
File: controllers.py:167-186, app.py:14-16, app.py:18-19, app.py:24, app.py:26, app.py:28
Description: `/login` só confirma a credencial e devolve os dados do usuário, sem token. Nenhuma rota confere identidade: criar, editar e apagar produto, mudar status de pedido, listar todos os pedidos, listar usuários e ver o relatório financeiro estão abertos.
Impact: qualquer cliente altera o catálogo, aprova ou cancela pedidos alheios e lê dados pessoais e o faturamento.
Recommendation: exigir login ou papel nessas rotas quebraria o contrato atual, então fica como pendência (ver Pending Decisions). Na Fase 3 só as rotas `/admin` ganham proteção.

### 7. [HIGH] Configuração insegura de execução (AP-11)
File: app.py:8, app.py:88
Description: `DEBUG = True` e `app.run(host="0.0.0.0", debug=True)`. Uma exceção fora do `try`, como `/admin/query` com corpo `null` (app.py:61-62, `dados.get` sobre `None`), mostra a página do depurador Werkzeug com stack trace e código-fonte para quem estiver na rede.
Impact: vaza código e caminhos internos e abre o console de depuração (protegido só por PIN) num servidor exposto.
Recommendation: deixar o debug desligado por padrão, ligado só por variável de ambiente, e manter `0.0.0.0:5000`, porque quem roda em container depende disso.

### 8. [HIGH] Estado global mutável e conexão compartilhada (AP-09)
File: database.py:4-11, models.py:133-169
Description: uma única `db_connection` global com `check_same_thread=False` atende todas as threads do servidor (o Flask 3 roda com threads por padrão). As transações implícitas de requisições diferentes se misturam: um `commit()` de uma requisição grava as escritas pendentes de outra.
Impact: se `criar_pedido` falhar no meio (por exemplo, `KeyError` num item, models.py:158-161), o pedido já inserido fica pendente sem rollback e é gravado pelo próximo `commit()` de qualquer outra rota. O resultado é um pedido sem itens ou com estoque parcialmente baixado.
Recommendation: abrir uma conexão por requisição em `flask.g`, fechar no `teardown_appcontext` e usar transações explícitas com rollback.

### 9. [HIGH] Credencial no código (AP-03)
File: app.py:7, controllers.py:289
Description: `SECRET_KEY = "minh***"` fixo no código e repetido em texto na resposta do `/health`.
Impact: severidade reduzida de CRITICAL para HIGH porque hoje nada assina com essa chave (não há sessão nem token). Mas ela está publicada e seria aproveitada no dia em que alguém ativar `session` ou assinatura.
Recommendation: ler `SECRET_KEY` do ambiente. Sem a variável, gerar um valor aleatório por processo, sem padrão fixo no código.

### 10. [HIGH] Regra de negócio no lugar errado (AP-08)
File: models.py:256-262, models.py:139-166, controllers.py:208-210, controllers.py:247-250, controllers.py:28-54
Description: a faixa de desconto do relatório (10%, 5%, 2%) está no acesso a dados. A conferência e a baixa de estoque estão dentro do SQL de `criar_pedido`. As "notificações" de e-mail, SMS e push e os avisos de aprovação e cancelamento estão nos controllers. As regras de produto (categorias válidas, limites de nome) também estão no controller.
Impact: a regra não pode ser reaproveitada nem testada sem HTTP ou banco, e cada mudança de política exige mexer em SQL ou em handler.
Recommendation: mover as regras de produto para o model `Produto`, a criação de pedido e o desconto para services (`pedido_service`, `relatorio_service`) e as notificações para um `notificacao_service` chamado pelo service.

### 11. [HIGH] Dependência criada dentro do código, sem injeção (AP-10)
File: database.py:7-86, models.py:5, models.py:25, models.py:44, models.py:55, models.py:66, models.py:73, models.py:90, models.py:106, models.py:123, models.py:134, models.py:172, models.py:204, models.py:236, models.py:276, models.py:286, controllers.py:266, app.py:49, app.py:66, app.py:82
Description: cada função chama `get_db()` direto, e a primeira chamada cria o esquema e faz o seed como efeito colateral.
Impact: não dá para usar outro banco (teste ou memória) sem trocar o módulo, e o seed roda escondido dentro de uma leitura.
Recommendation: deixar a conexão em `database` com caminho vindo da config e a inicialização (esquema, seed e migração) chamada só pela fábrica `create_app`.

### 12. [MEDIUM] Operação em várias etapas sem transação e com corrida de estoque (AP-17)
File: models.py:133-169
Description: `criar_pedido` lê o estoque, insere o pedido, os itens e baixa o estoque sem transação explícita nem rollback. A conferência de estoque é por item e não soma itens repetidos do mesmo produto.
Impact: duas compras simultâneas passam pela checagem e deixam o estoque negativo. O mesmo acontece com `[{"produto_id":1,"quantidade":6},{"produto_id":1,"quantidade":6}]` quando há 10 unidades.
Recommendation: fazer tudo em `BEGIN IMMEDIATE ... COMMIT` (rollback em erro) e conferir a quantidade somada por produto.

### 13. [MEDIUM] Validação ausente ou inconsistente (AP-15)
File: controllers.py:28-54, controllers.py:72-90, controllers.py:118-121, controllers.py:153-158, controllers.py:169-171, controllers.py:194-201, controllers.py:239-245, models.py:139-146
Description: não há conferência de tipo. `preco: "10"` gera `TypeError` (500), e `nome: 123` gera 500. `atualizar_produto` não aplica os limites de nome nem a lista de categorias que `criar_produto` aplica. `quantidade` aceita zero, negativo ou texto: com valor negativo, o pedido *aumenta* o estoque e gera total negativo. `usuario_id` não é conferido no banco, e um pedido para usuário inexistente é gravado. `produto_id` ausente gera `KeyError` (500). `preco_min=abc` gera 500. `PUT /pedidos/<id>/status` responde 200 para pedido inexistente, e corpo ausente em `login` ou `status` vira 500. Nenhuma listagem tem paginação.
Impact: dados corrompidos (estoque e total), erros 500 para entrada de cliente e regras diferentes entre criar e atualizar.
Recommendation: criar validadores por entidade usados nos dois fluxos, responder 400 ou 404 no formato `{"erro": ...}` do projeto e conferir que o usuário e o pedido existem.

### 14. [MEDIUM] Tratamento de erro repetido e genérico (AP-14)
File: controllers.py:10-12, controllers.py:21-22, controllers.py:60-62, controllers.py:95-96, controllers.py:108-109, controllers.py:125-126, controllers.py:133-134, controllers.py:143-144, controllers.py:164-165, controllers.py:185-186, controllers.py:218-220, controllers.py:226-227, controllers.py:234-235, controllers.py:254-255, controllers.py:261-262, app.py:77-78
Description: os 16 handlers repetem `except Exception as e: return jsonify({"erro": str(e)}), 500`. Isso captura até as exceções HTTP do Werkzeug: um corpo sem `Content-Type: application/json` faz `get_json()` lançar 415 e o cliente recebe 500 com a mensagem do 415.
Impact: erro do cliente vira 500, e mensagens internas (SQL, tipos Python) chegam ao cliente.
Recommendation: usar exceções de domínio (`ErroValidacao`, `NaoEncontrado`, `AcessoNegado`) e um `errorhandler` central que registra o detalhe no log e devolve mensagem segura.

### 15. [MEDIUM] Consultas N+1 (AP-13)
File: models.py:187-199, models.py:219-231, models.py:154-156, models.py:239-254
Description: as listagens de pedidos fazem 1 consulta por pedido e 1 por item para buscar o nome do produto. `criar_pedido` consulta o preço de novo para cada item. O relatório faz 5 consultas que um único `SELECT` com `SUM(CASE ...)` resolveria.
Impact: o tempo de `GET /pedidos` cresce com pedidos × itens, e tudo isso passa pela conexão única (#8).
Recommendation: usar uma consulta de pedidos e uma de itens com `LEFT JOIN produtos`, agrupar em Python, reaproveitar o preço lido na validação e montar o relatório agregado numa consulta só.

### 16. [MEDIUM] Lógica duplicada (AP-16)
File: models.py:12-21, models.py:31-40, models.py:304-313, models.py:79-86, models.py:95-102, models.py:171-201, models.py:203-233, controllers.py:28-50, controllers.py:72-90
Description: o dicionário de produto aparece 3 vezes e o de usuário 2 vezes. `get_pedidos_usuario` e `get_todos_pedidos` são a mesma função, mudando só o `WHERE`. A validação de produto está copiada entre criar e atualizar, e as cópias já divergem (#13).
Impact: uma correção feita num lugar não chega ao outro, como já aconteceu com a validação de produto.
Recommendation: um serializador por entidade, uma função de listagem de pedidos com filtro opcional e um validador de produto único.

### 17. [LOW] Saída de console no lugar de log (AP-23)
File: controllers.py:8, controllers.py:11, controllers.py:57, controllers.py:61, controllers.py:106, controllers.py:161, controllers.py:179, controllers.py:182, controllers.py:208-210, controllers.py:219, controllers.py:248, controllers.py:250, app.py:56
Description: eventos e erros vão para `print`, inclusive o e-mail de quem tentou logar (179, 182).
Impact: não há nível, data nem destino configurável, e dado pessoal vai para a saída padrão.
Recommendation: usar `logging` com um logger por módulo, sem registrar o e-mail nas tentativas de login.

### 18. [LOW] Números e textos mágicos (AP-20)
File: controllers.py:52, controllers.py:242, models.py:257-262, controllers.py:47-50, app.py:36, controllers.py:285, database.py:5, controllers.py:287, app.py:85, app.py:88
Description: a lista de categorias, a lista de status, as faixas de desconto (10000/5000/1000 e 0.1/0.05/0.02), os limites de nome (2/200), a versão `"1.0.0"` repetida, `"loja.db"` repetido e a porta 5000 estão soltos no código.
Impact: mudar uma regra exige caçar cada cópia.
Recommendation: criar constantes nomeadas no model ou service do domínio e mover o caminho do banco e a porta para a config.

### 19. [LOW] Nomes que não explicam (AP-21)
File: controllers.py:14, controllers.py:56, controllers.py:64, controllers.py:98, controllers.py:136, controllers.py:160, models.py:24, models.py:54, models.py:65, models.py:89, models.py:187-193, models.py:219-225
Description: `id` esconde a função nativa. `cursor2`, `cursor3` e `prod` não dizem o que contêm.
Impact: leitura mais difícil e risco de usar o `id` nativo por engano.
Recommendation: renomear internamente para `produto_id`, `usuario_id` e afins. O parâmetro da rota continua `<int:id>` por fora.

### 20. [LOW] Código morto e imports sem uso (AP-22)
File: models.py:2, database.py:2
Description: `import sqlite3` em models.py e `import os` em database.py não são usados (busca no projeto inteiro).
Impact: ruído na leitura.
Recommendation: remover.

## Deprecated APIs
Nenhuma API obsoleta encontrada. Verifiquei: (1) a tabela do catálogo, sem `before_first_request`, `FLASK_ENV`, `flask.__version__`, `datetime.utcnow` nem `imp`, `cgi` ou `distutils`; (2) as APIs usadas com Flask 3.1.1 e flask-cors 5.0.1 (`add_url_rule`, `jsonify`, `request.get_json`, `app.run`, `CORS(app)`), que estão em uso corrente; (3) o `sqlite3` no Python 3.12, onde os adaptadores padrão de datetime estão obsoletos mas não são usados (sem `detect_types` nem parâmetros `datetime`). O projeto não tem lockfile para procurar avisos `deprecated`.

## Proposed Architecture
```
app.py                       entry point: create_app() e app.run em 0.0.0.0:5000 (comando "python app.py" mantido)
loja/
├── __init__.py              fábrica create_app(): config, banco, blueprints e tratador de erros
├── config.py                lê DB_PATH, SECRET_KEY, ADMIN_TOKEN, APP_DEBUG do ambiente
├── database/
│   ├── conexao.py           conexão por requisição em g, teardown, transacao()
│   └── inicializacao.py     esquema, seed e migração das senhas em texto puro
├── models/                  um arquivo por entidade: SQL parametrizado, serialização, regras da entidade
│   ├── produto.py
│   ├── usuario.py
│   └── pedido.py
├── services/                regras entre entidades e integrações
│   ├── pedido_service.py    criação de pedido em transação, estoque e status
│   ├── relatorio_service.py agregação e faixas de desconto
│   └── notificacao_service.py  avisos de pedido (hoje via log)
├── controllers/             leem a requisição, validam, chamam model/service e escolhem o status
│   ├── produto_controller.py, usuario_controller.py, pedido_controller.py,
│   ├── relatorio_controller.py, sistema_controller.py (index e health), admin_controller.py
├── routes/                  um Blueprint por domínio, só o mapeamento método+caminho → controller
└── middlewares/
    ├── erros.py             exceções de domínio e errorhandler central
    └── admin.py             exige X-Admin-Token == ADMIN_TOKEN
.env.example                 variáveis novas, sem valores reais
```

## Proposed Behavior Changes
| Endpoint | Hoje | Depois | Finding |
|---|---|---|---|
| POST /admin/reset-db, POST /admin/query | Abertas a qualquer cliente | Exigem `X-Admin-Token` igual a `ADMIN_TOKEN`. Sem ele, ou sem a variável definida: 403 `{"erro": "Acesso negado"}` | 1 |
| POST /admin/query | SQL inválido → 500 `{"erro": str(e)}` | 400 com a mesma mensagem. Corpo ausente ou inválido → 400 `{"erro": "Query não informada"}` em vez de 500 ou página de debug | 1, 14 |
| GET /usuarios, GET /usuarios/&lt;id&gt; | Devolvem `senha` | Campo `senha` removido | 3 |
| GET /health | Devolve `secret_key`, `db_path`, `debug` | Esses 3 campos removidos (o resto continua igual) | 3, 9 |
| POST /login | Aceita `' OR 1=1 --` | Injeção não funciona mais. Os logins válidos continuam iguais, também nos bancos antigos (senhas migradas para hash) | 2, 4 |
| POST/PUT /produtos, POST /usuarios | Texto com apóstrofo → 500 | Gravado normalmente | 2 |
| Rotas com corpo JSON (produtos, usuários, login, pedidos, status) | Corpo ausente, sem `Content-Type` JSON ou JSON malformado → 500 | 400 `{"erro": "Dados inválidos"}` | 13, 14 |
| POST/PUT /produtos | `preco`/`estoque` não numéricos ou `nome`/`descricao`/`categoria` não texto → 500 | 400 `{"erro": "<campo> inválido"}`. `estoque` precisa ser inteiro | 13 |
| PUT /produtos/&lt;id&gt; | Aceita nome com menos de 2 ou mais de 200 caracteres e categoria fora da lista | Mesmas regras e mensagens do POST (`Nome muito curto`, `Nome muito longo`, `Categoria inválida...`) | 13, 16 |
| GET /produtos/busca | `preco_min`/`preco_max` não numéricos → 500 | 400 `{"erro": "Parâmetro preco_min inválido"}` (idem `preco_max`) | 13 |
| POST /pedidos | `quantidade` ≤ 0, não inteira ou texto é aceita (estoque sobe, total negativo) ou dá 500. `produto_id` ausente ou texto → 500. `usuario_id` inexistente é gravado | 400 `{"erro": "Quantidade inválida", "sucesso": false}`, 400 `{"erro": "Produto inválido", "sucesso": false}`, 400 `{"erro": "Usuario ID inválido"}` para id não inteiro e 400 `{"erro": "Usuário não encontrado", "sucesso": false}` | 13 |
| POST /pedidos | Itens repetidos do mesmo produto, ou compras simultâneas, deixam o estoque negativo | Estoque conferido pela soma e dentro de transação: 400 `Estoque insuficiente para <nome>` | 12 |
| PUT /pedidos/&lt;id&gt;/status | Pedido inexistente → 200 | 404 `{"erro": "Pedido não encontrado"}` | 13 |
| Qualquer rota, erro inesperado | 500 `{"erro": str(e)}` (texto interno) ou página do depurador | 500 `{"erro": "Erro interno do servidor"}`, com o detalhe no log | 7, 14 |

## Pending Decisions
- **Autenticação nas rotas comuns (#6):** exigir login ou papel em escrita de produto, status de pedido, `/pedidos`, `/usuarios` e `/relatorios/vendas` quebra quem chama hoje. Recomendo emitir um token assinado no `/login` (campo novo) e, numa versão nova da API, exigir esse token nas rotas.
- **`/admin/query`:** mesmo protegida, executar SQL arbitrário pela API é arriscado. Recomendo remover numa versão futura.
- **CORS liberado para qualquer origem (app.py:9):** sem cookies nem credenciais o risco é baixo, e restringir quebraria front-ends atuais. Recomendo configurar a lista de origens por ambiente.
- **Cancelamento não devolve estoque (controllers.py:249-250):** a mensagem diz "Devolver estoque", mas nada é devolvido. É regra de negócio, então fica para decisão de produto.
- **`DELETE /produtos/<id>` apaga fisicamente (models.py:65-70):** os itens de pedido passam a mostrar "Desconhecido". A coluna `ativo` existe e não é usada. Recomendo exclusão lógica, mas isso muda o que `GET /produtos/<id>` devolve.
- **E-mail duplicado em `/usuarios`:** hoje é aceito. Torná-lo único muda uma regra de negócio e exige limpar dados existentes.
- **Paginação nas listagens:** precisa de parâmetro novo e muda o formato da resposta. Fica para uma versão nova.

================================
Total: 20 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
