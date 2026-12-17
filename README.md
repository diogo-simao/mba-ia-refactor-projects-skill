# Skill de auditoria e refatoração arquitetural

Uma skill do Claude Code, `refactor-arch`, que analisa um projeto de backend, gera um relatório de problemas com arquivo e linha, pede confirmação e refatora o código para MVC. Ela foi executada em 3 projetos legados, 2 em Python/Flask e 1 em Node.js/Express.

Desafio técnico do MBA em Engenharia de Software com IA da Full Cycle.

| Pasta | Conteúdo |
|---|---|
| [`code-smells-project/`](code-smells-project/) | Projeto 1, API de e-commerce, já refatorado |
| [`ecommerce-api-legacy/`](ecommerce-api-legacy/) | Projeto 2, API de cursos com checkout, já refatorado |
| [`task-manager-api/`](task-manager-api/) | Projeto 3, API de tarefas, já refatorado |
| `<projeto>/.claude/skills/refactor-arch/` | A skill, idêntica nos 3 projetos |
| [`reports/`](reports/) | Relatórios da Fase 2 |
| [`validation/`](validation/) | Docker Compose e script que comparam as respostas antes e depois |

## Análise Manual

Os 3 projetos foram lidos por inteiro antes de a skill existir, e parte dos problemas foi testada com a aplicação original no ar. As linhas são as do código original, no commit inicial do repositório.

### Projeto 1: code-smells-project (Python/Flask)

| # | Severidade | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | SQL montado por concatenação em quase todas as consultas | `models.py:28`, `47-50`, `57-61`, `68`, `92`, `109-111`, `126-129`, `140`, `148-166`, `174`, `188`, `192`, `220`, `224`, `279-281`, `289-297` | Permite SQL injection. No teste com o original, o login com `admin@loja.com' --` e qualquer senha entra como admin. Um simples `d'água` na descrição também quebra o cadastro com erro 500. |
| 2 | CRITICAL | Rotas administrativas sem autenticação, e uma delas executa qualquer SQL | `app.py:47-57`, `59-78` | Qualquer pessoa na rede apaga ou lê o banco inteiro. |
| 3 | CRITICAL | `SECRET_KEY` fixa no código e devolvida pelo `/health` | `app.py:7`, `controllers.py:289` | A chave que assina sessões fica pública no repositório e na própria API. |
| 4 | CRITICAL | Senhas em texto puro, devolvidas em `GET /usuarios` | `database.py:76-78`, `models.py:83`, `99`, `109-111`, `126-129` | Um `GET` sem login entrega a senha de todo mundo. |
| 5 | HIGH | Modo debug ligado para qualquer ambiente | `app.py:8`, `88` | O debugger do Werkzeug fica exposto em `0.0.0.0`. |
| 6 | HIGH | Regra de negócio misturada com SQL e com HTTP | `models.py:133-169`, `256-262`, `controllers.py:208-210` | Estoque, desconto e notificação não podem ser testados sem banco e sem requisição. |
| 7 | HIGH | Conexão única e global, dividida entre threads | `database.py:4-10` | O `commit` de uma requisição grava o trabalho pela metade de outra. |
| 8 | MEDIUM | Consultas N+1 na listagem de pedidos | `models.py:187-199`, `219-231` | Cada pedido gera uma consulta de itens, e cada item gera outra de produto. |
| 9 | MEDIUM | Validação copiada e diferente entre criar e atualizar produto | `controllers.py:28-55`, `72-90` | O `PUT` aceita uma categoria que o `POST` recusa. |
| 10 | MEDIUM | `except Exception` repetido que devolve o erro interno | `controllers.py:10-12`, `21-22`, `60-62` e nos demais handlers | O cliente vê mensagens do SQLite, e um erro do cliente vira 500. |
| 11 | MEDIUM | Pedido aceita quantidade negativa e usuário inexistente | `models.py:139-146` | Uma quantidade negativa aumenta o estoque e gera total negativo. |
| 12 | LOW | Números mágicos nas faixas de desconto | `models.py:257-262` | Ninguém sabe de onde vieram 10000, 5000 e 1000. |
| 13 | LOW | `print` no lugar de log | `controllers.py:8`, `57`, `208-210`, `app.py:56` | Sem nível nem horário, não serve para investigar um problema. |
| 14 | LOW | Imports sem uso | `models.py:2`, `database.py:2` | Ruído na leitura. |

### Projeto 2: ecommerce-api-legacy (Node.js/Express)

| # | Severidade | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | God Class: banco, rotas, pagamento e relatório na mesma classe | `src/AppManager.js:4-139` | Nada pode ser testado em separado, e toda mudança passa pelo mesmo arquivo. |
| 2 | CRITICAL | Senha de banco e chave de pagamento fixas no código | `src/utils.js:2-5` | Quem lê o repositório tem acesso à produção. |
| 3 | CRITICAL | Número do cartão e chave do gateway gravados no log | `src/AppManager.js:45` | Dado de cartão em log é vazamento e fere o PCI DSS. |
| 4 | CRITICAL | Criptografia de senha caseira | `src/utils.js:17-23`, `src/AppManager.js:68` | O resultado repete os 2 primeiros caracteres do base64, então senhas com o mesmo começo ficam iguais. Sem senha, o usuário recebe `123456`. |
| 5 | HIGH | Erro dentro de callback derruba o processo | `src/AppManager.js:46`, `92-93` | No teste com o original, `card` enviado como número encerra o servidor inteiro. |
| 6 | HIGH | Relatório financeiro e exclusão de usuário sem autenticação | `src/AppManager.js:80`, `131` | Dados de faturamento e exclusão ficam abertos. |
| 7 | HIGH | Estado global mutável | `src/utils.js:9-15` | O cache cresce para sempre e nunca é lido. |
| 8 | MEDIUM | N+1 com contadores manuais de callbacks | `src/AppManager.js:89-127` | Duas consultas por matrícula, e a ordem do resultado muda de uma chamada para outra (aconteceu na gravação do original). |
| 9 | MEDIUM | Checkout sem transação | `src/AppManager.js:50-62` | Se o pagamento falhar ao gravar, a matrícula fica sem pagamento. |
| 10 | MEDIUM | Exclusão deixa registros órfãos e ignora o erro | `src/AppManager.js:131-137` | Responde sucesso até para um usuário que não existe. |
| 11 | LOW | Nomes de uma ou duas letras | `src/AppManager.js:29-33` | `u`, `e`, `p`, `cid` e `cc` obrigam a adivinhar. |
| 12 | LOW | `totalRevenue` exportado e importado sem uso | `src/utils.js:10`, `src/AppManager.js:2` | Código morto que sugere uma função que não existe. |

### Projeto 3: task-manager-api (Python/Flask)

| # | Severidade | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | `SECRET_KEY` e senha de e-mail fixas no código | `app.py:13`, `services/notification_service.py:9-10` | Credenciais no repositório. |
| 2 | CRITICAL | Senha com MD5 sem salt, e o hash vai na resposta | `models/user.py:21`, `27-32` | MD5 é quebrado em segundos, e a API entrega o hash em `GET /users/<id>`, no login e no cadastro. |
| 3 | CRITICAL | Token de login falso e nenhuma rota protegida | `routes/user_routes.py:210` | `fake-jwt-token-1` é previsível, e nada confere. Qualquer um se cadastra como `admin` (`routes/user_routes.py:52`, `71-78`). |
| 4 | HIGH | Regra de negócio e cálculo dentro das rotas | `routes/report_routes.py:12-101`, `103-155`, `routes/task_routes.py:85-154` | As rotas têm até 90 linhas com validação, consulta e montagem da resposta. |
| 5 | HIGH | `debug=True` em `0.0.0.0` | `app.py:34` | Um erro 500 devolve a página do debugger. Aconteceu na gravação do original. |
| 6 | MEDIUM | Consultas N+1 | `routes/task_routes.py:41-57`, `routes/report_routes.py:53-68`, `161-163`, `routes/user_routes.py:22` | 10 tasks geram mais de 20 consultas. |
| 7 | MEDIUM | Cálculo de atraso copiado em 6 lugares | `routes/task_routes.py:30-39`, `71-80`, `283-287`, `routes/user_routes.py:171-180`, `routes/report_routes.py:33-43`, `132-135` | `Task.is_overdue()` já existe em `models/task.py:50` e ninguém usa. |
| 8 | MEDIUM | `except:` vazio esconde o erro | `routes/task_routes.py:62`, `137`, `204`, `236`, `routes/user_routes.py:130`, `149`, `routes/report_routes.py:186`, `207`, `221` | O erro some sem registro e captura até interrupção do processo. |
| 9 | MEDIUM | APIs obsoletas: `Query.get()` e `datetime.utcnow()` | `routes/task_routes.py:42`, `67`, `31`, `models/task.py:15-16` e outros | Legada no SQLAlchemy 2.0 e obsoleta desde o Python 3.12. |
| 10 | LOW | Imports sem uso | `app.py:7`, `routes/task_routes.py:7`, `routes/user_routes.py:6`, `utils/helpers.py:3-7` | Ruído, e esconde as dependências reais. |
| 11 | LOW | Código morto e constantes ignoradas | `utils/helpers.py:57-116` | As listas de status e os limites existem como constantes, mas as rotas repetem os valores. |
| 12 | LOW | Rotas de categoria dentro do arquivo de relatórios | `routes/report_routes.py:157-223` | Quem procura categoria não vai olhar em relatórios. |

## Construção da Skill

### Estrutura

```
refactor-arch/
├── SKILL.md                        as 3 fases, as regras e os limites do que pode mudar
└── references/
    ├── project-analysis.md         detecção de linguagem, framework, banco e arquitetura
    ├── anti-patterns.md            23 anti-patterns com sinais e severidade, e tabela de APIs obsoletas
    ├── report-template.md          formato do relatório
    ├── mvc-guidelines.md           camadas do MVC e direção das dependências
    └── refactoring-playbook.md     16 transformações com código de antes e depois
```

O `SKILL.md` diz **o que fazer e em que ordem**. As referências trazem **o conhecimento** e são lidas só na fase que precisa delas, para não ocupar o contexto à toa.

### Decisões de design

- **A pausa encerra o turno.** Na Fase 2, a skill publica o relatório, faz a pergunta `[y/n]` e para. Argumentos passados na chamada não valem como confirmação.
- **O contrato da API é preservado.** O `SKILL.md` lista o que a skill pode mudar (tirar senha da resposta, proteger rota administrativa, trocar erro 500 por 400) e o que ela só registra como pendência (exigir login em rotas hoje abertas, remover endpoint, apagar dado financeiro). Toda mudança visível aparece numa tabela do relatório, antes da aprovação.
- **A prova vem de antes.** A Fase 3 grava as respostas do código original antes da primeira edição e compara depois.
- **Resultado parcial é dito como parcial.** "Zero anti-patterns" só recebe ✓ sem nenhuma pendência.
- **Só o usuário dispara.** `disable-model-invocation: true` impede que o Claude inicie uma refatoração sozinho.

### Anti-patterns do catálogo

| Severidade | Itens | Por que entraram |
|---|---|---|
| CRITICAL | God Class, injeção, credenciais no código, senha sem proteção, dado sensível em resposta ou log, operação perigosa aberta | São as falhas mais graves encontradas na análise manual |
| HIGH | Autenticação falsa, regra de negócio no lugar errado, estado global, dependência sem injeção, configuração insegura, erro que derruba o processo | Impedem testes e manutenção, ou param a aplicação |
| MEDIUM | N+1, tratamento de erro genérico, validação inconsistente, duplicação, falta de transação, API obsoleta, callbacks aninhados | Problemas de desempenho e de integridade |
| LOW | Números mágicos, nomes ruins, código morto, `print` no lugar de log | Legibilidade |

Cada item tem sinais concretos, como "consulta dentro de `for`", e vários trazem um cuidado contra falso positivo. A detecção de APIs obsoletas cobre Python, Node.js, Java, PHP, Go, .NET e Ruby e também lê os avisos `deprecated` do `package-lock.json`.

### Como ela funciona em qualquer tecnologia

- A detecção parte do manifesto de dependências e cobre 9 linguagens.
- Os sinais descrevem o problema, e não a sintaxe de um framework.
- O playbook mistura exemplos em Python e JavaScript e manda traduzir para os recursos da stack.
- Os exemplos usam outro domínio, uma biblioteca de livros, para a skill não carregar a resposta pronta dos 3 projetos.
- A classificação da arquitetura olha o que o código faz, e não o nome das pastas. Assim o projeto 3, que já tinha pastas, recebeu só o que faltava.

### Desafios e iterações

Foram 3 rodadas. Todas começaram do código original.

| Rodada | Modelo | O que apareceu | Correção na skill |
|---|---|---|---|
| 1, só Fases 1 e 2 | Sonnet 5.5 | Propunha apagar `/admin/query`, exigir login nas rotas abertas e tornar `pwd` obrigatório. Também afirmava que apagar uma categoria deixava tasks órfãs, mas a gravação do original mostrou que o ORM já limpa a referência | Entraram os limites de mudança de comportamento na Fase 2, e a regra de afirmar só o que o código comprova |
| 2, completa | Sonnet 5.5 | As aplicações funcionaram, mas no projeto 1 as rotas ficaram dentro dos controllers, houve ✓ em item com pendência e cada projeto usou um cabeçalho de admin diferente | Camada de rotas obrigatória, regra para o ✓ e padrão único de credencial |
| 3, entregue | Opus 5.5 | No projeto 3, o relatório contou 13 arquivos em vez de 12. O erro foi apontado na pausa, e a skill corrigiu e perguntou de novo | Nenhuma: a pausa cumpriu o papel dela |

O código e os relatórios deste repositório são os da rodada 3, com a versão final da skill.


## Resultados

### Resumo dos relatórios

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total | Relatório |
|---|---|---|---|---|---|---|
| 1. code-smells-project | 5 | 6 | 5 | 4 | **20** | [audit-project-1.md](reports/audit-project-1.md) |
| 2. ecommerce-api-legacy | 5 | 6 | 6 | 4 | **21** | [audit-project-2.md](reports/audit-project-2.md) |
| 3. task-manager-api | 4 | 5 | 6 | 4 | **19** | [audit-project-3.md](reports/audit-project-3.md) |

A skill encontrou todos os problemas da análise manual: 14 no projeto 1, 12 no projeto 2 e 12 no projeto 3. Às vezes ela junta dois deles num só, ou dá outra severidade. Também achou o que não estava na lista, como dependências com vulnerabilidade pública no projeto 3 e pacotes obsoletos trazidos pelo `sqlite3` no projeto 2.

Os relatórios são a saída da Fase 2 sem edição. Só saiu a frase de conversa que vinha antes do título.

### Depois da Fase 3

| Projeto | Resolvidos | Parciais | Pendentes | Respostas iguais ao original |
|---|---|---|---|---|
| 1 | 18 | 1 | 1 | 58 de 72 |
| 2 | 16 | 3 | 2 | 11 de 18 |
| 3 | 15 | 4 | 0 | 80 de 87 |

As respostas da versão original foram gravadas antes da refatoração e comparadas depois, com um script separado da skill. As diferenças foram conferidas uma a uma. Elas vêm das mudanças de comportamento aprovadas na Fase 2:

- **Projeto 1:** senha e configuração interna saíram das respostas, as rotas `/admin` exigem token, dados inválidos recebem 400 em vez de 500, o login com SQL injection recebe 401 e textos com apóstrofo são gravados.
- **Projeto 2:** o relatório financeiro exige token e, com ele, a resposta tem os mesmos dados de antes. JSON inválido recebe 400, excluir um usuário inexistente recebe 404 e o cartão enviado como número não derruba mais a API.
- **Projeto 3:** o hash da senha saiu das respostas, o token de login agora é assinado e dois casos de erro 500 viraram 400.

### Estrutura antes e depois

**Projeto 1**, de 4 arquivos com tudo misturado para camadas:

```
ANTES                         DEPOIS
├── app.py                    ├── app.py               ponto de entrada
├── controllers.py            └── loja/
├── models.py                     ├── __init__.py      create_app()
└── database.py                   ├── config.py        configuração do ambiente
                                  ├── erros.py, validacao.py, seguranca.py
                                  ├── database/        conexão por requisição, transação, esquema
                                  ├── models/          produto, usuario, pedido
                                  ├── services/        pedido, relatório, notificação
                                  ├── controllers/
                                  ├── routes/
                                  └── middlewares/     tratador de erros, proteção do admin
```

**Projeto 2**, de uma God Class para camadas:

```
ANTES                         DEPOIS
└── src/                      └── src/
    ├── app.js                    ├── app.js           ponto de entrada
    ├── AppManager.js             ├── createApp.js     monta as dependências
    └── utils.js                  ├── config/
                                  ├── database/        conexão com fila de transações, esquema
                                  ├── models/          usuário, curso, matrícula, pagamento, auditoria
                                  ├── services/        checkout, pagamento, relatório, usuário
                                  ├── controllers/
                                  ├── routes/
                                  ├── middlewares/     tratador de erros, proteção do admin
                                  └── lib/             log, hash de senha
```

**Projeto 3**, que já tinha pastas e recebeu o que faltava:

```
ANTES                         DEPOIS
├── app.py                    ├── app.py               create_app() e ponto de entrada
├── database.py               ├── config.py            novo
├── seed.py                   ├── database.py, errors.py, seed.py
├── models/                   ├── models/              com as regras da entidade e as consultas
├── routes/       3 arquivos  ├── routes/              6 arquivos, só ligam caminho e controller
├── services/     sem uso     ├── controllers/         novo
└── utils/        sem uso     ├── services/            tasks, usuários, login, categorias, relatórios
                              ├── validators/          novo
                              ├── middlewares/         novo
                              └── utils/               data e cálculo de percentual
```

### Checklist de validação

| Item | Projeto 1 | Projeto 2 | Projeto 3 |
|---|---|---|---|
| **Fase 1: Análise** | | | |
| Linguagem detectada corretamente | [x] Python | [x] JavaScript (Node.js) | [x] Python |
| Framework detectado corretamente | [x] Flask 3.1.1 | [x] Express 4.22.1 | [x] Flask 3.0.0 |
| Domínio descrito corretamente | [x] e-commerce | [x] cursos com checkout | [x] tarefas |
| Número de arquivos condiz com a realidade | [x] 4 | [x] 3 | [x] 12, após corrigir a contagem na pausa |
| **Fase 2: Auditoria** | | | |
| Relatório segue o template das referências | [x] | [x] | [x] |
| Cada finding tem arquivo e linhas exatos | [x] | [x] | [x] |
| Findings ordenados por severidade | [x] | [x] | [x] |
| Mínimo de 5 findings | [x] 20 | [x] 21 | [x] 19 |
| Detecção de APIs obsoletas incluída | [x] verificou, nenhuma em uso | [x] finding 17 | [x] finding 14 |
| Skill pausa e pede confirmação | [x] | [x] | [x] |
| **Fase 3: Refatoração** | | | |
| Estrutura de diretórios segue o MVC | [x] | [x] | [x] |
| Configuração em módulo próprio, sem valor sensível no código | [x] | [x] | [x] |
| Models abstraem os dados | [x] | [x] | [x] |
| Views/Routes separadas | [x] | [x] | [x] |
| Controllers concentram o fluxo | [x] | [x] | [x] |
| Tratamento de erro centralizado | [x] | [x] | [x] |
| Ponto de entrada claro | [x] | [x] | [x] |
| Aplicação inicia sem erros | [x] | [x] | [x] |
| Endpoints originais respondem | [x] 19 | [x] 3 | [x] 22 |

Como foram conferidos os itens que não aparecem só lendo:

- **Arquivo e linhas:** um script abriu cada referência `arquivo:linha` dos 3 relatórios no código original. Nenhuma aponta para uma linha que não existe.
- **Pausa:** depois da Fase 2, o `git status` não mostrava nenhuma alteração no código. A Fase 3 só começou depois da resposta `y`.

### Aplicações rodando após a refatoração

Trechos reais dos logs e das respostas, com os 3 containers no ar:

```
# projeto 1
INFO loja.database.inicializacao: Banco vazio: dados iniciais criados
INFO loja: Servidor iniciado em http://0.0.0.0:5000
 * Debug mode: off
$ curl -s 127.0.0.1:22201/health
{"ambiente":"producao","counts":{"pedidos":8,"produtos":10,"usuarios":3},"database":"connected","status":"ok","versao":"1.0.0"}

# projeto 2
[2026-12-16T14:29:54.926Z] INFO LMS API rodando na porta 3000...
[2026-12-16T14:29:57.460Z] INFO Processando pagamento de 497 no cartão final 1111
$ curl -s 127.0.0.1:22202/api/admin/financial-report
Acesso negado

# projeto 3
 * Serving Flask app 'app'
 * Debug mode: off
$ curl -s 127.0.0.1:22203/health
{"status":"ok","timestamp":"2026-12-16 14:41:07.062475"}
```

Além da comparação, foram testadas situações mais duras, como ataques, acessos simultâneos e bancos antigos:

| Teste | Projeto | Resultado |
|---|---|---|
| 40 pedidos ao mesmo tempo para um produto com 8 em estoque | 1 | 8 vendas, 32 recusas, estoque 0 |
| SQL injection no login, na busca e no status | 1 | Nenhum dado exposto |
| Banco criado pela versão original, com senhas em texto puro | 1 | Senhas convertidas em hash, e os logins antigos continuam valendo |
| 60 compras ao mesmo tempo | 2 | 60 matrículas com ids únicos e receita correta |
| Cartão como número, lista, objeto ou booleano | 2 | 400, e a API continua no ar |
| 40 cadastros ao mesmo tempo com o mesmo e-mail | 3 | 1 criado, 39 recusados com 409 |
| Banco criado pela versão original, com senhas em MD5 | 3 | O login funciona e regrava a senha com scrypt |

### Como a skill se comportou em cada stack

- **Flask sem camadas (projeto 1):** foi a maior mudança. O ponto mais delicado foi a conexão global do SQLite, que virou uma conexão por requisição com transação no pedido.
- **Express (projeto 2):** a mesma skill encontrou problemas próprios do Node.js, como callbacks aninhados e erro assíncrono que derruba o processo. Como o banco é em memória e só aceita uma conexão, ela criou uma fila para as transações em vez de copiar a solução do Flask.
- **Flask com pastas (projeto 3):** ela não se deixou levar pelos nomes das pastas. Classificou a arquitetura como "separada só no nome", aproveitou o que existia e criou só o que faltava.

### O que ficou pendente

A skill não resolveu tudo. Ela marcou "zero anti-patterns" com ✗ nos 3 projetos, porque alguns consertos mudariam a API para quem já usa:

- **Login obrigatório:** as rotas que eram abertas continuam abertas. No projeto 3, o token é assinado, mas nenhuma rota exige, e o cadastro ainda aceita `role: admin`.
- **`/admin/query` (projeto 1):** agora exige token, mas ainda executa qualquer SQL. O ideal é remover.
- **Exclusão de usuário (projeto 2):** matrículas e pagamentos continuam no banco, como a própria mensagem da rota avisa.
- **Dependências:** atualizar o `sqlite3` no projeto 2 e o `flask-cors` no projeto 3 exige mudar de versão principal.
- **Credenciais antigas:** continuam no histórico do git. Num sistema real, precisariam ser trocadas.

## Como Executar

### Pré-requisitos

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code/overview) instalado e autenticado (versão usada: 2.1.318)
- Docker com Docker Compose
- Python 3, para o script de validação

Para rodar os projetos sem Docker, use Python 3.12 e Node.js 20.

### Executar a skill

Os projetos deste repositório já estão refatorados. Para ver a skill do zero, use o código do commit inicial e copie a skill para ele:

```bash
BASE=$(git rev-list --max-parents=0 HEAD)
mkdir -p /tmp/original && git archive $BASE | tar -x -C /tmp/original
for p in code-smells-project ecommerce-api-legacy task-manager-api; do
  cp -r $p/.claude /tmp/original/$p/
done
```

Depois, execute em cada projeto:

```bash
cd /tmp/original/code-smells-project && claude "/refactor-arch"
cd /tmp/original/ecommerce-api-legacy && claude "/refactor-arch"
cd /tmp/original/task-manager-api && claude "/refactor-arch"
```

A skill mostra a análise e o relatório e pergunta `[y/n]`. Com `y` ela refatora, e com `n` ela termina sem mudar nada.

### Rodar as aplicações

```bash
# Projeto 1, em http://localhost:5000
cd code-smells-project
pip install -r requirements.txt
ADMIN_TOKEN=escolha-um-token python app.py
```

```bash
# Projeto 2, em http://localhost:3000
cd ecommerce-api-legacy
npm install
ADMIN_TOKEN=escolha-um-token npm start
```

```bash
# Projeto 3, em http://localhost:5000
cd task-manager-api
pip install -r requirements.txt
python seed.py
python app.py
```

As rotas administrativas dos projetos 1 e 2 pedem o cabeçalho `X-Admin-Token` com o mesmo valor. Sem `ADMIN_TOKEN` definido, elas respondem 403.

### Validar a refatoração

Na raiz do repositório:

```bash
docker compose -f validation/compose.yaml up -d --force-recreate
python3 validation/check_endpoints.py compare 1
python3 validation/check_endpoints.py compare 2
python3 validation/check_endpoints.py compare 3
docker compose -f validation/compose.yaml down -v
```

O script mostra cada diferença em relação ao original e o total de respostas iguais. O esperado é 58 de 72, 11 de 18 e 80 de 87. Os containers usam as portas 22201 a 22203, só em `127.0.0.1`. Recrie os containers antes de repetir a comparação, porque os cenários gravam dados.

Para gravar de novo as respostas do original, suba o código extraído acima:

```bash
SRC_ROOT=/tmp/original docker compose -f validation/compose.yaml up -d --force-recreate
python3 validation/check_endpoints.py record 1
```
