================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python (versão não declarada)
Framework:     Flask 3.1.1
Dependencies:  flask==3.1.1, flask-cors==5.0.1, sqlite3 (biblioteca padrão)
Domain:        API de e-commerce (produtos, usuários, pedidos, itens de pedido, relatório de vendas)
Architecture:  separada só no nome. `app.py` junta config, rotas, handlers com SQL e ponto de entrada. `controllers.py` junta HTTP, validação e notificação. `models.py` tem o SQL das 4 tabelas e regras de negócio. `database.py` tem a conexão global, o esquema e o seed.
Source files:  4 files analyzed (780 linhas)
DB tables:     produtos, usuarios, pedidos, itens_pedido (SQLite em arquivo `loja.db`, persistente)
Endpoints:     19
================================

**Inventário de endpoints** (é a lista de conferência da Fase 3)

| # | Método | Caminho | Arquivo:linha |
|---|---|---|---|
| 1 | GET | `/` | app.py:32-45 |
| 2 | GET | `/produtos` | app.py:11 → controllers.py:5 |
| 3 | GET | `/produtos/busca` | app.py:12 → controllers.py:111 |
| 4 | GET | `/produtos/<int:id>` | app.py:13 → controllers.py:14 |
| 5 | POST | `/produtos` | app.py:14 → controllers.py:24 |
| 6 | PUT | `/produtos/<int:id>` | app.py:15 → controllers.py:64 |
| 7 | DELETE | `/produtos/<int:id>` | app.py:16 → controllers.py:98 |
| 8 | GET | `/usuarios` | app.py:18 → controllers.py:128 |
| 9 | GET | `/usuarios/<int:id>` | app.py:19 → controllers.py:136 |
| 10 | POST | `/usuarios` | app.py:20 → controllers.py:146 |
| 11 | POST | `/login` | app.py:21 → controllers.py:167 |
| 12 | POST | `/pedidos` | app.py:23 → controllers.py:188 |
| 13 | GET | `/pedidos` | app.py:24 → controllers.py:229 |
| 14 | GET | `/pedidos/usuario/<int:usuario_id>` | app.py:25 → controllers.py:222 |
| 15 | PUT | `/pedidos/<int:pedido_id>/status` | app.py:26 → controllers.py:237 |
| 16 | GET | `/relatorios/vendas` | app.py:28 → controllers.py:257 |
| 17 | GET | `/health` | app.py:30 → controllers.py:264 |
| 18 | POST | `/admin/reset-db` | app.py:47-57 |
| 19 | POST | `/admin/query` | app.py:59-78 |

================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code
Date:    2026-12-22

## Summary
CRITICAL: 6 | HIGH: 6 | MEDIUM: 5 | LOW: 4

A API está aberta de ponta a ponta. Quase todo SQL é montado por concatenação, o que permite entrar como administrador sem senha. Qualquer pessoa pode rodar SQL arbitrário e zerar o banco por `/admin/*`. As senhas ficam em texto puro e voltam nas respostas de `/usuarios`. O primeiro passo é fechar a injeção, as rotas `/admin`, o vazamento de senha e chave e o controle de acesso. Depois vem a separação em camadas, com conexão por requisição e transação no pedido.

## Findings

### 1. [CRITICAL] Injeção de SQL (AP-02)
File: models.py:28, models.py:47-50, models.py:57-61, models.py:68, models.py:92, models.py:109-111, models.py:126-129, models.py:140, models.py:148-151, models.py:155, models.py:157-161, models.py:163-166, models.py:174, models.py:188, models.py:192, models.py:220, models.py:224, models.py:279-281, models.py:289-299
Description: todas as consultas com valor externo são montadas com `+`. Os casos mais graves recebem texto direto da requisição: `login_usuario` (email e senha), `criar_produto` e `atualizar_produto` (nome, descricao, categoria), `criar_usuario`, `buscar_produtos` (`q` e `categoria` da query string) e `atualizar_status_pedido`. Em `criar_pedido`, `item["produto_id"]`, `item["quantidade"]` e `usuario_id` vêm do JSON sem conversão de tipo e também são concatenados. Nos `id` de rota (`<int:>`) o risco é menor, mas o padrão é o mesmo.
Impact: com o email `' OR 1=1 --` no `/login`, a consulta devolve o primeiro usuário, que é o Admin do seed, sem senha. Pela busca (`/produtos/busca?q=`) dá para ler a tabela `usuarios` inteira com `UNION`. Pelos campos de produto dá para alterar qualquer registro.
Recommendation: usar consultas parametrizadas (`?` com tupla de parâmetros) em todos os pontos e montar os filtros da busca como lista de cláusulas fixas com parâmetros separados.

### 2. [CRITICAL] Operação perigosa sem proteção (AP-06)
File: app.py:47-57, app.py:59-78
Description: `POST /admin/reset-db` apaga as 4 tabelas e `POST /admin/query` executa o SQL recebido em `dados["sql"]`, com `commit` quando não é `SELECT`. Nenhuma das duas confere quem chamou.
Impact: qualquer cliente da rede lê senhas (`SELECT * FROM usuarios`), altera preços, cria administradores ou apaga o banco com uma requisição.
Recommendation: exigir token de usuário com `tipo = 'admin'` (401/403) nas duas rotas. Para `/admin/query`, a recomendação é remover a rota (fica em Pending Decisions, porque remover endpoint quebra o contrato).

### 3. [CRITICAL] Autenticação ausente (AP-07)
File: controllers.py:167-186, controllers.py:195-203, app.py:11-30
Description: o `/login` confere a senha e responde "Login OK", mas não emite nenhuma credencial. Nenhuma rota identifica quem chama. `POST/PUT/DELETE /produtos`, `PUT /pedidos/<id>/status`, `GET /usuarios`, `GET /pedidos` e `GET /relatorios/vendas` ficam abertos. `POST /pedidos` aceita qualquer `usuario_id` do corpo.
Impact: qualquer pessoa altera o catálogo e o status de pedidos, lista dados pessoais e o faturamento e cria pedidos em nome de outro usuário. A severidade sobe de HIGH para CRITICAL porque o sistema tem login e papel `admin`, o que passa a impressão de uma área protegida que não existe.
Recommendation: RP-06. O login emite um token assinado com validade (itsdangerous, que já vem com o Flask). Um decorator confere `Authorization: Bearer` (401) e o papel ou o dono lido do banco (403), conforme a classificação em Proposed Behavior Changes.

### 4. [CRITICAL] Dado sensível na resposta (AP-05)
File: models.py:83, models.py:99, controllers.py:128-144, controllers.py:285-289
Description: `get_todos_usuarios` e `get_usuario_por_id` serializam o campo `senha`, que vai direto para `GET /usuarios` e `GET /usuarios/<id>`. O `/health` devolve `secret_key`, `debug` e `db_path`.
Impact: as senhas de todos os usuários (em texto puro, ver #5) e a chave da aplicação ficam a uma requisição de distância, sem autenticação.
Recommendation: tirar `senha` da serialização de usuário e tirar `secret_key`, `debug` e `db_path` do `/health`.

### 5. [CRITICAL] Senha sem proteção (AP-04)
File: database.py:75-83, models.py:109-111, models.py:126-129
Description: as senhas são gravadas e comparadas em texto puro, inclusive no SQL do login. O seed cria usuários com senhas fracas (`admi***`, `1234***`, `senh***`).
Impact: quem lê o banco (por #1, #2 ou #4) obtém as senhas reais, que costumam ser reutilizadas em outros serviços.
Recommendation: hash com salt via `werkzeug.security` (PBKDF2, já instalado com o Flask), com comparação pelo `check_password_hash`. As senhas em texto puro de um banco existente são migradas na inicialização, para que os usuários atuais continuem conseguindo entrar.

### 6. [CRITICAL] Credenciais no código (AP-03)
File: app.py:7, controllers.py:289
Description: `SECRET_KEY = "minh***"` está fixa no código e repetida na resposta do `/health`.
Impact: quem tem acesso ao repositório ou ao `/health` consegue forjar qualquer token assinado com essa chave.
Recommendation: ler `SECRET_KEY` de variável de ambiente. Sem ela, gerar uma chave aleatória no boot e avisar no log que os tokens caem no restart.

### 7. [HIGH] Pedido aceita quantidade inválida e usuário inexistente (AP-15)
File: controllers.py:195-203, models.py:139-146, models.py:157-166
Description: `criar_pedido` não confere o tipo nem o sinal de `quantidade`, nem se `usuario_id` existe. Com `quantidade: -5`, a checagem `produto["estoque"] < item["quantidade"]` passa, o total fica negativo e o `UPDATE ... estoque - -5` aumenta o estoque. Item sem `produto_id` ou `quantidade` vira `KeyError` (500).
Impact: corrompe o estoque e o faturamento do relatório e grava pedidos de usuários que não existem. Sobe de MEDIUM para HIGH porque altera dado financeiro.
Recommendation: validar `itens` como lista não vazia, `produto_id` e `quantidade` inteiros com `quantidade > 0`, e conferir que o usuário existe. Responder 400 no formato atual.

### 8. [HIGH] Conexão única e global compartilhada entre threads (AP-09)
File: database.py:4-11, database.py:86
Description: `get_db` guarda uma só conexão em `global db_connection` com `check_same_thread=False`. O servidor do Flask atende cada requisição numa thread, e todas usam a mesma conexão e a mesma transação.
Impact: o `commit` de uma requisição pode gravar o trabalho pela metade de outra (por exemplo, um `criar_pedido` em andamento). O efeito depende de concorrência e precisa de teste para ser demonstrado.
Recommendation: abrir uma conexão por requisição em `flask.g` e fechá-la no `teardown_appcontext` (RP-08).

### 9. [HIGH] Configuração insegura de execução (AP-11)
File: app.py:8, app.py:88, controllers.py:288
Description: `DEBUG = True` e `app.run(host="0.0.0.0", debug=True)` estão fixos no código. Erros fora de `try`, como `/admin/query` sem corpo, mostram o traceback do Werkzeug.
Impact: stack trace e o console do debugger (protegido por PIN) ficam expostos na rede.
Recommendation: debug lido de variável de ambiente e desligado por padrão, mantendo `0.0.0.0:5000`.

### 10. [HIGH] God File, com camadas só no nome (AP-01)
File: app.py:6-9, app.py:11-30, app.py:47-78, app.py:80-88, models.py:1-314, database.py:7-86
Description: `app.py` faz configuração, rotas, handlers com SQL e ponto de entrada. `models.py` tem o SQL de 4 tabelas, serialização e regras de negócio. `database.py` junta conexão, criação de esquema e seed. Fica em HIGH, e não CRITICAL, porque já existe uma separação parcial entre controllers e models.
Impact: mudar uma entidade exige mexer em arquivos que cobrem todas as outras, e nada pode ser testado isoladamente.
Recommendation: separar por camada e por entidade (ver Proposed Architecture).

### 11. [HIGH] Regra de negócio no lugar errado (AP-08)
File: models.py:256-262, models.py:137-146, controllers.py:52-54, controllers.py:208-210, controllers.py:247-250, app.py:47-78
Description: a faixa de desconto do relatório fica na função de acesso a dados. A checagem de estoque e o cálculo do total estão no model, misturados com o SQL. As notificações (e-mail, SMS, push) estão no controller. A lista de categorias está no handler, e há SQL direto no arquivo de rotas.
Impact: a regra não pode ser reaproveitada nem testada sem o banco e o HTTP.
Recommendation: services `pedido_service`, `relatorio_service` e `notificacao_service`, com o model restrito a dados (RP-07).

### 12. [HIGH] Dependência criada por dentro, sem injeção (AP-10)
File: models.py:5, 25, 44, 55, 66, 73, 90, 106, 123, 134, 172, 204, 236, 276, 286; controllers.py:266; app.py:49, app.py:66; database.py:5
Description: cada função chama `get_db()`, que abre o arquivo fixo `"loja.db"` relativo ao diretório atual e cria o esquema e o seed na primeira chamada.
Impact: não dá para apontar outro banco (teste, container) sem editar o código. O arquivo muda conforme o diretório de onde se roda.
Recommendation: caminho do banco vindo da config, conexão fornecida pela camada de dados da aplicação e inicialização explícita na fábrica do app.

### 13. [MEDIUM] Pedido em várias etapas sem transação (AP-17)
File: models.py:137-168, models.py:65-70, models.py:196
Description: `criar_pedido` lê o estoque, insere o pedido, insere os itens e baixa o estoque sem `BEGIN`, lock ou `rollback`. Duas compras simultâneas podem ler o mesmo estoque e vender além do disponível. `deletar_produto` apaga o produto e deixa `itens_pedido` apontando para um id inexistente (o histórico passa a mostrar "Desconhecido").
Impact: estoque negativo por concorrência. Se houver falha no meio, sobram escritas pendentes na conexão compartilhada.
Recommendation: transação `BEGIN IMMEDIATE` com `rollback` em erro e baixa condicional (`UPDATE ... WHERE estoque >= ?`). A exclusão do produto fica em Pending Decisions.

### 14. [MEDIUM] Validação ausente ou inconsistente (AP-15)
File: controllers.py:43-46, controllers.py:72-90, controllers.py:118-121, controllers.py:153-158, controllers.py:169-170, controllers.py:239-245, app.py:61-62, models.py:275-283, database.py:27-34
Description: `preco` e `estoque` em texto viram `TypeError` (500). A atualização de produto não aplica as regras de tamanho do nome e de categoria que a criação aplica. `preco_min=abc` vira 500. `/login`, `PUT .../status` e `/admin/query` sem corpo chamam `.get` em `None` (500). Não há checagem de e-mail duplicado (sem `UNIQUE`), e o login pega a primeira linha que bater. Mudar o status de um pedido inexistente responde 200 "Status atualizado". As listas não têm paginação.
Impact: erro do cliente aparece como falha do servidor, e dados inconsistentes entram no banco.
Recommendation: um módulo de validação usado pela criação e pela atualização, com 400 ou 404 no formato atual.

### 15. [MEDIUM] Tratamento de erro repetido e genérico (AP-14)
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292; app.py:77-78
Description: o mesmo `try/except Exception` está em todos os handlers e devolve `str(e)` com 500.
Impact: detalhes internos (mensagens do SQLite, nomes de colunas) vão para o cliente, e erros do cliente viram 500.
Recommendation: exceções da aplicação e um tratador central (`errorhandler`). Erros inesperados respondem uma mensagem genérica e o detalhe fica no log.

### 16. [MEDIUM] Consultas N+1 (AP-13)
File: models.py:186-199, models.py:219-231, models.py:154-156, models.py:239-254, controllers.py:269-274
Description: para cada pedido há uma consulta de itens e, para cada item, outra consulta do nome do produto. `criar_pedido` consulta o preço duas vezes por item. O relatório faz 5 consultas que um `GROUP BY` resolve.
Impact: o número de consultas cresce com pedidos × itens em `GET /pedidos`.
Recommendation: um `JOIN` de itens com produtos para todos os pedidos de uma vez e um agrupamento por status no relatório.

### 17. [MEDIUM] Lógica duplicada (AP-16)
File: models.py:12-21, models.py:31-40, models.py:304-313, models.py:79-86, models.py:95-102, models.py:171-201, models.py:203-233, controllers.py:28-46, controllers.py:72-90
Description: a serialização de produto aparece 3 vezes, a de usuário 2 vezes, a montagem de pedido com itens 2 vezes quase idênticas, e a validação de produto aparece duas vezes, com regras diferentes.
Impact: as correções divergem. Isso já aconteceu: a atualização não valida categoria.
Recommendation: uma função de serialização por entidade, uma montagem de pedidos e uma validação de produto.

### 18. [LOW] Saída de console no lugar de log (AP-23)
File: controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250; app.py:56
Description: os eventos e as "notificações" são `print`. Os prints de login gravam o e-mail de quem tenta entrar.
Impact: não há nível nem formato, não dá para desligar, e dado pessoal vai para a saída padrão.
Recommendation: `logging` (ou `app.logger`) sem e-mail nas mensagens.

### 19. [LOW] Números e textos mágicos (AP-20)
File: controllers.py:47-50, controllers.py:52, controllers.py:242, models.py:150, models.py:247-254, models.py:257-262, app.py:36, controllers.py:285
Description: a lista de categorias, a lista de status, as faixas de desconto (10000/5000/1000 e 10%/5%/2%), os limites do nome (2 e 200) e a versão "1.0.0" estão soltos em vários lugares.
Impact: mudar uma regra exige caçar literais.
Recommendation: constantes nomeadas no model ou service do domínio.

### 20. [LOW] Código morto e imports sem uso (AP-22)
File: models.py:2, database.py:2, app.py:7
Description: `import sqlite3` em models.py e `import os` em database.py não são usados. `SECRET_KEY` é definida, mas nada no app a usa (não há sessão).
Impact: ruído na leitura.
Recommendation: remover os imports. A `SECRET_KEY` passa a ser usada para assinar o token.

### 21. [LOW] Nomes que não explicam (AP-21)
File: controllers.py:14, 56, 64, 98, 136, 160; models.py:24, 54, 65, 89, 187-193, 219-225
Description: `id` esconde a função nativa, e `cursor2`, `cursor3` e `prod` não dizem o que contêm.
Impact: leitura mais difícil e risco de sombrear `id()`.
Recommendation: renomear só por dentro (`produto_id`, `cursor_itens`) e manter o parâmetro da rota igual.

## Deprecated APIs
Nenhuma API obsoleta encontrada. Verifiquei a tabela do catálogo para Python e Flask (`before_first_request`, `FLASK_ENV`, `flask.__version__`, `datetime.utcnow`, `imp`, `cgi`, `distutils`): nenhuma ocorrência. Também verifiquei o uso do `sqlite3`, onde os adaptadores padrão de `datetime` são obsoletos no 3.12, mas o código não passa `datetime` para o driver. As versões declaradas (flask 3.1.1, flask-cors 5.0.1) não chamam nada obsoleto. Não há lockfile com avisos.

## Proposed Architecture
```
app.py                         ponto de entrada: create_app() e app.run(0.0.0.0:5000), debug por variável de ambiente
loja/
  __init__.py                  fábrica create_app: config, CORS, banco, blueprints e tratador de erros
  config.py                    configuração lida do ambiente (SECRET_KEY, DATABASE_PATH, DEBUG, TOKEN_TTL)
  erros.py                     exceções da aplicação (400, 401, 403, 404)
  database/
    conexao.py                 conexão por requisição em flask.g, fechada no teardown
    inicializacao.py           esquema, seed e migração de senhas em texto puro para hash
  models/
    produto.py                 SQL parametrizado e serialização de produto
    usuario.py                 SQL e serialização de usuário (sem senha)
    pedido.py                  SQL de pedidos e itens com JOIN
  services/
    auth_service.py            hash de senha, emissão e conferência do token assinado
    pedido_service.py          criação de pedido em transação e troca de status
    relatorio_service.py       faixas de desconto e relatório
    notificacao_service.py     notificações (log)
  validacao.py                 regras de entrada compartilhadas por criação e atualização
  middlewares/
    auth.py                    decorator require_auth (401/403, papel ou dono)
    tratador_erros.py          errorhandlers centrais no formato {"erro": ...}
  controllers/                 leem a requisição e montam a resposta, um arquivo por domínio
  routes/                      blueprints com os mesmos caminhos e métodos de hoje
```

## Proposed Behavior Changes
Formato dos novos erros, igual ao do projeto: 401 `{"erro": "Token ausente ou inválido"}`, 403 `{"erro": "Acesso negado"}`. Admin é o usuário com `tipo = 'admin'`, que já existe no seed.

| Endpoint | Hoje | Depois | Finding |
|---|---|---|---|
| `POST /login` (público) | 200 com `dados` do usuário, sem credencial; sem corpo → 500 | Mesma resposta com o campo novo `dados.token` (assinado, com validade); senha conferida por hash; sem corpo → 400 | 3, 5, 14 |
| `POST /usuarios` (público) | `tipo` ignorado (sempre cliente); e-mail duplicado aceito | Sem `tipo` ou com `"cliente"` → igual a hoje; outro `tipo` sem token admin → 403; com token admin → cria com o papel (`cliente`/`admin`); e-mail já cadastrado → 400 | 3, 14 |
| `GET /`, `GET /produtos`, `GET /produtos/<id>` (públicos) | — | Sem mudança | — |
| `GET /produtos/busca` (público) | `preco_min` inválido → 500 | 400 | 14 |
| `GET /health` (público) | Devolve `secret_key`, `debug`, `db_path` | Esses 3 campos saem; o resto fica igual | 4 |
| `POST /produtos` (admin) | Aberto; preço ou estoque em texto → 500 | 401/403; tipo inválido → 400 | 3, 14 |
| `PUT /produtos/<id>` (admin) | Aberto; aceita categoria inválida e nome de qualquer tamanho | 401/403; mesmas regras da criação (400) | 3, 14, 17 |
| `DELETE /produtos/<id>` (admin) | Aberto | 401/403 | 3 |
| `GET /usuarios` (admin) | Aberto, com `senha` | 401/403; sem `senha` | 3, 4 |
| `GET /usuarios/<id>` (dono ou admin) | Aberto, com `senha` | 401/403; sem `senha` | 3, 4 |
| `POST /pedidos` (usuário autenticado) | Aberto, qualquer `usuario_id`; quantidade negativa aceita | 401; `usuario_id` diferente de quem chama e quem chama não é admin → 403; usuário inexistente, quantidade ≤ 0 ou não inteira, item incompleto → 400; estoque baixado em transação | 3, 7, 13 |
| `GET /pedidos` (admin) | Aberto | 401/403 | 3 |
| `GET /pedidos/usuario/<usuario_id>` (dono ou admin) | Aberto | 401/403 | 3 |
| `PUT /pedidos/<id>/status` (admin) | Aberto; pedido inexistente → 200; sem corpo → 500 | 401/403; inexistente → 404 `"Pedido não encontrado"`; sem corpo → 400 | 3, 14 |
| `GET /relatorios/vendas` (admin) | Aberto | 401/403 | 3 |
| `POST /admin/reset-db` (admin) | Aberto | 401/403 | 2 |
| `POST /admin/query` (admin) | Aberto; sem corpo → 500 com traceback; SQL com erro → 500 | 401/403; sem corpo → 400; SQL com erro → 400 com a mensagem do SQLite | 2, 9, 14 |
| Todos | Erro inesperado → 500 com `str(e)` ou traceback do debugger | 500 `{"erro": "Erro interno do servidor"}`; detalhe só no log | 9, 15 |

## Pending Decisions
- **`/admin/query`**: executar SQL arbitrário pela API é perigoso mesmo com admin. Recomendação: remover a rota. Fica no ar, restrita a admin, porque remover endpoint quebra o contrato.
- **`/admin/reset-db`**: recomendo desligar por configuração em produção. Fica restrita a admin.
- **Cancelamento não devolve o estoque**: o código só imprime "Devolver estoque" (controllers.py:249-250). Devolver o estoque é mudança de regra de negócio e precisa de decisão.
- **Transições de status livres** (por exemplo, `entregue` → `pendente`): é regra de negócio e fica como está.
- **`DELETE /produtos/<id>` é exclusão física** e deixa o histórico de pedidos com "Desconhecido". Recomendo exclusão lógica pelo campo `ativo`, que já existe, e filtrar o catálogo por ele. Isso muda o comportamento do catálogo, então fica para decisão.
- **Paginação** nas listas: recomendo parâmetros opcionais. Não entra agora.
- **`UNIQUE` em `usuarios.email`** no esquema: depende de limpar duplicados em bancos existentes. Na Fase 3 a checagem fica só na aplicação.
- **CORS** liberado para qualquer origem (sem credenciais): recomendo restringir por variável de ambiente. Fica igual para não quebrar clientes.
- **Senhas do seed** são fracas e conhecidas: continuam iguais (com hash) para os dados de exemplo funcionarem. Troque antes de qualquer uso real.

================================
Total: 21 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
