================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      JavaScript (Node.js, versão não declarada: sem `engines`)
Framework:     Express 4.22.1 (`^4.18.2` no manifesto)
Dependencies:  express 4.22.1, sqlite3 5.1.7 (driver direto, sem ORM)
Domain:        LMS com checkout de cursos (usuários, cursos, matrículas, pagamentos, logs de auditoria)
Architecture:  Monolítica. `src/AppManager.js` abre a conexão, cria o esquema e os seeds, declara as rotas, executa o SQL e decide a regra. `src/utils.js` mistura configuração, cache global e "hash" de senha. `src/app.js` é o ponto de entrada.
Source files:  3 files analyzed (180 linhas, todos lidos por inteiro)
DB tables:     users, courses, enrollments, payments, audit_logs (SQLite `:memory:`, conexão única criada no construtor e seeds no boot)
Endpoints:     3
================================

**Inventário de endpoints** (é a lista de conferência da Fase 3):

| # | Método | Caminho | Arquivo:linha | Contrato atual |
|---|---|---|---|---|
| 1 | POST | `/api/checkout` | src/AppManager.js:28 | corpo `usr, eml, pwd?, c_id, card` → 200 `{msg:"Sucesso", enrollment_id}`; 400 `Bad Request`; 404 `Curso não encontrado`; 400 `Pagamento recusado`; 500 `Erro DB` / `Erro ao criar usuário` / `Erro Matrícula` / `Erro Pagamento` (texto puro) |
| 2 | GET | `/api/admin/financial-report` | src/AppManager.js:80 | 200 `[{course, revenue, students:[{student, paid}]}]`; 500 `Erro DB` |
| 3 | DELETE | `/api/users/:id` | src/AppManager.js:131 | 200 `Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.` (sempre) |

================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express 4.22.1
Files:   3 analyzed | ~180 lines of code
Date:    2026-12-16

## Summary
CRITICAL: 5 | HIGH: 6 | MEDIUM: 6 | LOW: 4

Toda a aplicação vive numa classe só (`AppManager`). Ela loga o número do cartão junto com a chave do gateway, guarda credenciais e senhas sem proteção real e deixa o relatório financeiro aberto. As consultas já são parametrizadas, então não há SQL injection. Resolva primeiro os segredos, o log do cartão, o hash de senha e a rota admin. Depois vêm as quedas do processo causadas pela entrada e a separação em camadas.

## Findings

### 1. [CRITICAL] God Class (AP-01)
File: src/AppManager.js:4-141, src/AppManager.js:7, src/AppManager.js:10-23, src/AppManager.js:25-137, src/utils.js:1-25
Description: `AppManager` abre a conexão (linha 7), cria o esquema e os seeds (10-23) e declara as 3 rotas com SQL, validação, regra de pagamento e montagem do relatório no mesmo método `setupRoutes` (25-137). Ela cobre 5 tabelas. `utils.js` junta configuração, cache global e função de senha.
Impact: não dá para testar regra nenhuma sem subir Express e banco. Qualquer mudança mexe no arquivo inteiro.
Recommendation: dividir por camada e domínio (config, database, models, services, controllers, routes, middlewares) com `createApp(deps)` e apagar `AppManager.js` e `utils.js` (RP-01).

### 2. [CRITICAL] Dado sensível em log (AP-05)
File: src/AppManager.js:45
Description: `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)` grava o número completo do cartão e a chave do gateway a cada checkout.
Impact: o log passa a conter PAN e chave de produção. Isso viola PCI-DSS e entrega os dois a quem tiver acesso aos logs.
Recommendation: logar só os 4 últimos dígitos e nunca a chave, com um logger único (RP-05).

### 3. [CRITICAL] Credenciais no código (AP-03)
File: src/utils.js:2-5
Description: `dbUser: "admi***"`, `dbPass: "senh***"`, `paymentGatewayKey: "pk_l***"` e `smtpUser: "no-r***"` estão em literais. `dbUser`, `dbPass` e `smtpUser` nunca são lidos. `paymentGatewayKey` só aparece no log da linha 45.
Impact: os segredos vazam com o repositório e já estão no histórico do git.
Recommendation: remover as credenciais que o código não usa e levar porta e token admin para variáveis de ambiente, com `.env.example` (RP-03). Os valores antigos precisam ser trocados porque continuam no histórico.

### 4. [CRITICAL] Senha sem proteção adequada (AP-04)
File: src/utils.js:17-23, src/AppManager.js:68, src/AppManager.js:18
Description: `badCrypto` repete 10.000 vezes os 2 primeiros caracteres do base64 da senha e corta em 10. O resultado depende só do 1º byte e de parte do 2º, então senhas com o mesmo começo dão o mesmo "hash". Sem `pwd`, o cadastro grava a senha padrão `"123456"` (linha 68). O seed grava `'123'` em texto puro (linha 18).
Impact: o "hash" se inverte trivialmente e colide em massa. Contas criadas sem senha ficam com uma senha conhecida.
Recommendation: `crypto.scrypt` com salt aleatório (formato `scrypt$salt$hash`). Sem `pwd`, gravar o hash de um valor aleatório. O seed também passa a ser gravado com hash (RP-04). O banco é em memória, então não há registro antigo para migrar.

### 5. [CRITICAL] Operação privilegiada sem proteção (AP-06)
File: src/AppManager.js:80-129
Description: `GET /api/admin/financial-report` devolve a receita por curso e o nome de cada aluno com o valor pago, e nada confere quem chamou.
Impact: qualquer pessoa na rede lê dados financeiros e pessoais.
Recommendation: exigir `X-Admin-Token` igual a `ADMIN_TOKEN` (comparação em tempo constante), com 403 em texto puro. Sem `ADMIN_TOKEN` configurado, a rota fica bloqueada (RP-06).

### 6. [HIGH] Erro assíncrono que derruba o processo (AP-12)
File: src/AppManager.js:46, src/AppManager.js:68, src/utils.js:20, src/AppManager.js:92-93
Description: `cc.startsWith("4")` roda dentro do callback do sqlite3. Se `card` vier como número, array ou objeto, sai um `TypeError` sem tratamento. Se `pwd` vier como número ou booleano, `Buffer.from(pwd)` lança dentro do callback (linha 68 → utils:20). No relatório, `enrollments.length` ignora o `err` e quebra se a consulta falhar.
Impact: um único `{"card": 4111}` derruba a API para todos os clientes. A queda precisa ser confirmada na linha de base.
Recommendation: validar o tipo antes de usar e passar para async/await com `asyncHandler` e um tratador central (RP-09). A entrada inválida passa a receber 400 `Bad Request`.

### 7. [HIGH] Autenticação ausente (AP-07)
File: src/AppManager.js:40, src/AppManager.js:66-75, src/AppManager.js:131-137
Description: no checkout, se o `eml` já existe, a compra vai para essa conta sem conferir `pwd`. A senha é pedida, mas só é usada no cadastro. `DELETE /api/users/:id` apaga qualquer usuário sem identificar quem chamou. Classifiquei como HIGH, e não CRITICAL, porque não há fluxo de login que finja autenticar.
Impact: qualquer um registra compras em nome de outro e apaga contas.
Recommendation: definir autenticação para rotas comuns. Isso fica como pendência, porque fechar rotas abertas quebra o contrato.

### 8. [HIGH] Regra de negócio na rota (AP-08)
File: src/AppManager.js:46-48, src/AppManager.js:66-75, src/AppManager.js:108-110, src/AppManager.js:59
Description: a aprovação do pagamento (cartão começa com "4"), o cadastro implícito do usuário, o cálculo da receita (soma só `PAID`) e o cache ficam dentro dos handlers. O handler do checkout tem 50 linhas.
Impact: não dá para testar nem reaproveitar a regra de pagamento ou de receita sem HTTP.
Recommendation: `checkoutService`, `financialReportService` e um `paymentGateway` simulado e injetável (RP-07).

### 9. [HIGH] Dependência criada dentro da classe (AP-10)
File: src/AppManager.js:7, src/app.js:8-10
Description: o construtor faz `new sqlite3.Database(':memory:')`, e as rotas usam `this.db` direto.
Impact: não dá para trocar o banco nem usar um isolado nos testes.
Recommendation: abrir a conexão no entry point e injetá-la nos models via `createApp(deps)` (RP-08).

### 10. [HIGH] Estado global mutável e conexão compartilhada (AP-09)
File: src/utils.js:9-15, src/utils.js:25, src/AppManager.js:59, src/AppManager.js:7
Description: `globalCache` é um objeto de módulo exportado que recebe `last_checkout_${userId}` a cada compra, sem limite, e que ninguém lê. Todas as requisições também dividem uma única conexão SQLite.
Impact: memória cresce sem limite. Com a conexão única, transações simultâneas colidem ("cannot start a transaction within a transaction").
Recommendation: remover o cache sem leitor e manter a conexão única (exigência do `:memory:`), injetada e com uma fila de transações (RP-08, RP-13).

### 11. [HIGH] Configuração insegura de execução (AP-11)
File: src/app.js:5-6, src/app.js:12
Description: não há tratador de erro e `NODE_ENV` nunca é definido. Para um JSON malformado, o handler padrão do Express (finalhandler, fora de `production`) devolve 400 em HTML com o stack trace, que mostra caminhos internos. O corpo exato ainda vai ser conferido na linha de base.
Impact: vazamento de estrutura interna a cada requisição malformada.
Recommendation: tratador central que devolve 400 `Bad Request` em texto puro e loga o detalhe (RP-09).

### 12. [MEDIUM] Operação em várias etapas sem transação (AP-17)
File: src/AppManager.js:50-61, src/AppManager.js:40-72, src/AppManager.js:133
Description: matrícula, pagamento e auditoria são 3 `INSERT` independentes. Uma falha no meio deixa matrícula sem pagamento. A busca do usuário por e-mail seguida do `INSERT` não tem proteção, então checkouts simultâneos com o mesmo e-mail novo criam usuários duplicados. O `DELETE` de usuário deixa matrículas e pagamentos órfãos (a própria mensagem diz isso).
Impact: dados financeiros inconsistentes e usuários duplicados.
Recommendation: rodar o checkout numa transação serializada (`BEGIN IMMEDIATE`/`COMMIT`/`ROLLBACK`, RP-13), com o hash calculado antes. Os órfãos do `DELETE` ficam como pendência, porque apagar em cascata dado financeiro é decisão de negócio.

### 13. [MEDIUM] Consultas N+1 (AP-13)
File: src/AppManager.js:83, src/AppManager.js:92, src/AppManager.js:104, src/AppManager.js:106
Description: o relatório faz 1 consulta de cursos, mais 1 por curso, mais 2 por matrícula (usuário e pagamento).
Impact: com C cursos e E matrículas são 1 + C + 2E consultas, e o custo cresce linearmente com as vendas.
Recommendation: 2 consultas, cursos e um `LEFT JOIN` de matrículas com usuários e pagamentos, com `ORDER BY` explícito, mantendo `'Unknown'` e `paid: 0` nos casos sem referência (RP-10).

### 14. [MEDIUM] Tratamento de erro silencioso ou errado (AP-14)
File: src/AppManager.js:38, src/AppManager.js:57-60, src/AppManager.js:92, src/AppManager.js:104, src/AppManager.js:106, src/AppManager.js:133-135
Description: um erro de banco na busca do curso vira 404 `Curso não encontrado`. O erro da auditoria é ignorado. No relatório, os 3 callbacks ignoram `err`. O `DELETE` responde sucesso sem olhar o erro, e as mensagens de erro se repetem em cada callback.
Impact: falhas reais ficam escondidas ou viram resposta enganosa.
Recommendation: erros próprios (`ValidationError`, `NotFoundError`) traduzidos num middleware central, com o detalhe no log (RP-09).

### 15. [MEDIUM] Validação ausente (AP-15)
File: src/AppManager.js:35, src/AppManager.js:131-133
Description: o checkout só confere se os campos são "truthy", sem tipo nem formato. Por exemplo, `eml` não é validado como e-mail. O `DELETE` não confere se o usuário existe e responde "Usuário deletado" mesmo para um id inexistente.
Impact: quem chama acredita ter apagado um registro que não existia, e a entrada de tipo errado leva à queda do finding 6.
Recommendation: validação na borda que recusa só o que hoje quebra (400 `Bad Request`) e 404 para usuário inexistente (RP-11). Validar formato de e-mail fica como pendência, porque passaria a recusar o que hoje é aceito.

### 16. [MEDIUM] Callbacks aninhados e concorrência manual (AP-19)
File: src/AppManager.js:26, src/AppManager.js:37-77, src/AppManager.js:86-127
Description: `const self = this`. O checkout tem 5 níveis de callback, e o relatório controla o fim com os contadores `coursesPending`/`enrPending`, com o mesmo bloco de finalização repetido (95-99 e 117-122). A ordem dos cursos no relatório depende de qual consulta termina primeiro.
Impact: código frágil, erros perdidos e uma ordem de resposta que não está definida no código.
Recommendation: async/await sobre um wrapper com Promise que preserve `lastID`/`changes` (RP-15), reproduzindo de forma determinística a ordem que a linha de base mostrar.

### 17. [MEDIUM] API obsoleta (AP-18)
File: package.json:11, package-lock.json (`node_modules/sqlite3` → `prebuild-install`, `tar`, `node-gyp`)
Description: no código não há chamada obsoleta: conferi `Buffer.from`, `res.send`/`res.status`, `express.json()` e `app.delete`. No lock, a dependência direta `sqlite3` 5.1.7 traz pacotes marcados `deprecated`: `prebuild-install`, `tar`, `glob`, `inflight`, `rimraf`, `npmlog`, `are-we-there-yet`, `gauge` e `@npmcli/move-file`.
Impact: pacotes de instalação sem manutenção. `tar` e `glob` antigos têm vulnerabilidades conhecidas, e `inflight` vaza memória. Isso afeta a instalação, não o tempo de execução.
Recommendation: avaliar a atualização do `sqlite3`. Fica como pendência, porque não vou trocar a versão principal de uma dependência nesta refatoração (RP-14).

### 18. [LOW] Números e textos mágicos (AP-20)
File: src/AppManager.js:46, src/AppManager.js:21, src/AppManager.js:48, src/AppManager.js:108, src/AppManager.js:68, src/utils.js:19-22, src/utils.js:6
Description: o prefixo `"4"` aprova o cartão. `'PAID'` e `'DENIED'` estão espalhados em 4 lugares. Também há `"123456"`, `10000`/`2`/`10` e a porta `3000` fixa.
Impact: a regra fica escondida, e uma mudança de status exige caçar strings.
Recommendation: constantes nomeadas (`PAYMENT_STATUS`, `APPROVED_CARD_PREFIX`) e porta lida de `PORT`, com padrão 3000 (RP-16).

### 19. [LOW] Nomes que não explicam (AP-21)
File: src/AppManager.js:29-33, src/AppManager.js:52, src/utils.js:17, src/utils.js, src/AppManager.js
Description: as variáveis `u`, `e`, `p`, `cid`, `cc` e `enrId`, a função `badCrypto` e os arquivos `utils.js` e `AppManager.js` não dizem o que fazem.
Impact: leitura lenta e propensa a erro.
Recommendation: nomes descritivos por dentro. Os campos do contrato (`usr`, `eml`, `pwd`, `c_id`, `card`) continuam como estão (RP-16).

### 20. [LOW] Código morto (AP-22)
File: src/AppManager.js:2, src/utils.js:10, src/utils.js:25, src/utils.js:2-3, src/utils.js:5, src/utils.js:9-15
Description: `totalRevenue` é importado e nunca usado (e é uma cópia primitiva, que nunca muda). `dbUser`, `dbPass` e `smtpUser` não têm leitor, e `globalCache` só é escrito. Conferi com busca no projeto inteiro.
Impact: ruído e falsa impressão de que existe funcionalidade.
Recommendation: remover (RP-16).

### 21. [LOW] Console no lugar de log (AP-23)
File: src/utils.js:13, src/AppManager.js:45
Description: os eventos de cache e de pagamento são registrados com `console.log`.
Impact: não há nível nem como silenciar ou redirecionar a saída.
Recommendation: um módulo `logger` mínimo, sem dependência nova, com nível por `LOG_LEVEL` (RP-16).

## Deprecated APIs
| API em uso | Onde | Situação | Equivalente moderno |
|---|---|---|---|
| `prebuild-install` (via `sqlite3` 5.1.7) | package-lock.json `node_modules/prebuild-install` | marcado "No longer maintained" | versão do `sqlite3` sem essa cadeia (avaliar) |
| `tar`, `glob`, `rimraf`, `inflight`, `npmlog`, `are-we-there-yet`, `gauge`, `@npmcli/move-file` (via `sqlite3` → `node-gyp`/`cacache`) | package-lock.json | marcados `deprecated`; `tar`/`glob` antigos com vulnerabilidades | idem |
| Código da aplicação | src/*.js | nenhuma chamada obsoleta encontrada | — |

## Proposed Architecture
```
src/
├── app.js                       entry point: lê config, abre o banco, cria esquema/seeds e sobe o servidor (npm start igual)
├── createApp.js                 fábrica do Express: monta models, services, controllers, rotas e o tratador de erro
├── config/index.js              PORT (padrão 3000), ADMIN_TOKEN, LOG_LEVEL
├── database/
│   ├── connection.js            abre o SQLite, wrappers run/get/all com Promise e fila de transações
│   └── schema.js                CREATE TABLE e seeds (senha do seed com hash)
├── models/                      um arquivo por entidade: user, course, enrollment, payment, auditLog
├── services/
│   ├── checkoutService.js       cadastro implícito, pagamento, matrícula e auditoria numa transação
│   ├── financialReportService.js  agrupa o relatório e calcula a receita
│   ├── userService.js           exclusão com conferência de existência
│   └── paymentGateway.js        gateway simulado (regra do prefixo), injetável
├── controllers/                 checkout, financialReport e user: leem a requisição, validam e respondem
├── routes/                      um Router por domínio + index
├── middlewares/
│   ├── requireAdmin.js          X-Admin-Token × ADMIN_TOKEN
│   ├── asyncHandler.js          repassa a rejeição ao Express
│   └── errorHandler.js          tratador central, texto puro como hoje
├── errors.js                    AppError, ValidationError, NotFoundError, ForbiddenError
└── lib/
    ├── password.js              scrypt com salt
    └── logger.js                log com nível
```
`AppManager.js` e `utils.js` serão apagados. README e `.env.example` serão atualizados.

## Proposed Behavior Changes
| Endpoint | Hoje | Depois | Finding |
|---|---|---|---|
| GET /api/admin/financial-report | aberto | exige `X-Admin-Token` = `ADMIN_TOKEN`. Sem ele ou com ele errado, 403 `Acesso negado` (texto). Sem `ADMIN_TOKEN` configurado, sempre 403 | 5 |
| POST /api/checkout | `card` não string (ex.: número) ou `pwd` que `Buffer.from` não aceita (ex.: número) derruba o processo | 400 `Bad Request` | 6, 15 |
| POST /api/checkout | outra entrada de tipo inválido que hoje gere 500 (a confirmar na linha de base) | 400 `Bad Request` | 6, 15 |
| Qualquer rota com JSON malformado | 400 em HTML com stack trace | 400 `Bad Request` (texto) | 11 |
| DELETE /api/users/:id | 200 "Usuário deletado…" mesmo para id inexistente | 404 `Usuário não encontrado` (texto). O id existente continua com 200 e a mesma mensagem | 15 |
| GET /api/admin/financial-report | um erro de banco derruba o processo | 500 `Erro DB` | 6 |

Internos, sem efeito no contrato: o log não mostra mais o cartão nem a chave, a senha ganha hash scrypt, o cadastro sem `pwd` grava o hash de um valor aleatório, o checkout roda em transação e checkouts simultâneos com o mesmo e-mail novo deixam de duplicar o usuário.

## Pending Decisions
- **Autenticação nas rotas comuns** (finding 7): o checkout que reaproveita a conta pelo e-mail sem conferir a senha e o `DELETE /api/users/:id` aberto. Recomendação: login com token assinado e exigir dono ou admin no `DELETE`.
- **Órfãos ao apagar usuário** (finding 12): matrículas e pagamentos continuam no banco. Recomendação: exclusão lógica ou bloquear a exclusão de quem tem pagamento. Não vou apagar dado financeiro.
- **Usuário criado mesmo com pagamento recusado** (AppManager.js:66-72 antes de 48): mantido, porque é regra de negócio.
- **Validação de formato de e-mail e `UNIQUE` em `users.email`**: passariam a recusar o que hoje é aceito.
- **Ordem do relatório**: vou reproduzir a ordem observada. Recomendo combinar com os consumidores um `ORDER BY id`.
- **Gateway de pagamento real**: hoje é simulado pelo prefixo do cartão. A chave antiga foi removida, e uma integração real precisa de `PAYMENT_GATEWAY_KEY` via ambiente.
- **Atualização do `sqlite3`** (finding 17).
- **Formato de resposta misto** (texto puro nos erros, JSON no sucesso) e o texto do `DELETE`: fazem parte do contrato e ficam como estão.
- **Rotação dos segredos** do finding 3: eles continuam no histórico do git.

================================
Total: 21 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
