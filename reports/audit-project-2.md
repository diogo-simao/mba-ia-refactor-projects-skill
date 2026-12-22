================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      JavaScript (Node.js; versão do runtime não declarada no `package.json`)
Framework:     Express ^4.18.2 (4.22.1 no lock)
Dependencies:  express ^4.18.2, sqlite3 ^5.1.6 (5.1.7 no lock)
Domain:        LMS com checkout de cursos (usuários, cursos, matrículas, pagamentos, log de auditoria)
Architecture:  Monolítica. `src/AppManager.js` abre a conexão (l.7), cria esquema e seed (l.10-23), declara as rotas e executa SQL e regra de negócio dentro delas (l.25-137). `src/utils.js` mistura configuração com segredos, cache global e "hash" de senha. `src/app.js` é o ponto de entrada. Não há tratador de erros.
Source files:  3 files analyzed (180 linhas, todas lidas por inteiro)
DB tables:     users, courses, enrollments, payments, audit_logs (SQLite `:memory:`, recriado com seed a cada boot)
Endpoints:     3
================================

**Inventário de endpoints (lista de conferência da Fase 3)**

| # | Método e caminho | Arquivo:linha | Contrato atual |
|---|---|---|---|
| E1 | POST /api/checkout | src/AppManager.js:28-78 | corpo `usr, eml, pwd, c_id, card`. 200 `{msg:"Sucesso", enrollment_id}`; 400 "Bad Request"; 404 "Curso não encontrado"; 400 "Pagamento recusado"; 500 "Erro DB", "Erro ao criar usuário", "Erro Matrícula", "Erro Pagamento" (texto puro) |
| E2 | GET /api/admin/financial-report | src/AppManager.js:80-129 | 200 `[{course, revenue, students:[{student, paid}]}]`; 500 "Erro DB" |
| E3 | DELETE /api/users/:id | src/AppManager.js:131-137 | 200 "Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco." (sempre) |

================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express 4.22.1, sqlite3 5.1.7
Files:   3 analyzed | ~180 lines of code
Date:    2026-12-22

## Summary
CRITICAL: 5 | HIGH: 6 | MEDIUM: 6 | LOW: 4

O código cabe quase todo numa única classe que concentra conexão, esquema, rotas, SQL e regra de negócio. Não há nenhum controle de acesso: qualquer pessoa apaga usuários e lê o relatório financeiro com os nomes dos alunos. O "hash" de senha só considera os 2 primeiros caracteres do base64 da senha. Resolva primeiro o controle de acesso, os segredos no código, o hash e o log do número do cartão. Depois separe as camadas e tire o risco de queda do processo.

## Findings

### 1. [CRITICAL] God Class (AP-01)
File: src/AppManager.js:1-141
Description: `AppManager` cria a conexão SQLite no construtor (l.7), cria tabelas e seed em `initDb` (l.10-23), declara as três rotas em `setupRoutes` (l.25-137) e, dentro dos handlers, executa SQL, decide o pagamento (l.46), cria usuário (l.66-72) e calcula receita (l.108-110).
Impact: não dá para testar nem mudar uma parte sem mexer no resto. Qualquer ajuste numa rota passa pelo mesmo arquivo da conexão e do esquema.
Recommendation: separar em config, database, models, services, controllers, routes, middlewares e ponto de entrada (RP-01).

### 2. [CRITICAL] Credenciais no código (AP-03)
File: src/utils.js:1-7
Description: `config` traz literais de `dbUser` (`admi***`), `dbPass` (`senh***`), `paymentGatewayKey` (`pk_l***`, prefixo de chave de produção) e `smtpUser` (`no-r***`).
Impact: quem tem acesso ao repositório tem a chave do gateway de pagamento e a senha do banco. Trocar a chave exige um deploy.
Recommendation: ler tudo de variáveis de ambiente (`PAYMENT_GATEWAY_KEY` etc.), sem valor padrão real, e documentar em `.env.example` sem valores (RP-03). Rotacionar a chave exposta fica com o time.

### 3. [CRITICAL] Senha sem proteção adequada (AP-04)
File: src/utils.js:17-23, src/AppManager.js:18, src/AppManager.js:68
Description: `badCrypto` repete 10.000 vezes os 2 primeiros caracteres do base64 da senha e corta em 10. Testei: `senhaforte` e `se` geram o mesmo valor (`c2c2c2c2c2`), e `123` e `12` também (`MTMTMTMTMT`). O seed grava a senha `'123'` em texto puro (l.18), e o checkout usa `"123456"` quando `pwd` não vem (l.68).
Impact: o "hash" é reversível e colide entre quase todas as senhas que começam igual. Uma conta criada sem `pwd` fica com uma senha conhecida.
Recommendation: `crypto.scrypt` com salt aleatório e comparação com `timingSafeEqual` (RP-04). Sem `pwd`, criar a conta sem senha utilizável em vez de usar `123456`.

### 4. [CRITICAL] Dado sensível em log (AP-05)
File: src/AppManager.js:45
Description: `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)` grava o número completo do cartão e a chave do gateway.
Impact: o PAN e a chave de produção ficam em qualquer agregador de logs, o que viola PCI-DSS.
Recommendation: não registrar o cartão nem a chave. No máximo, registrar os 4 últimos dígitos com um logger (RP-05).

### 5. [CRITICAL] Operações privilegiadas sem proteção (AP-06)
File: src/AppManager.js:80, src/AppManager.js:131-137
Description: `GET /api/admin/financial-report` devolve a receita por curso e o nome de cada aluno com o valor pago, e `DELETE /api/users/:id` apaga qualquer usuário. Nenhum dos dois confere quem chamou.
Impact: qualquer pessoa na rede apaga contas e lê dados financeiros e pessoais.
Recommendation: RP-06. O relatório passa a exigir administrador, com `X-Admin-Token`/`ADMIN_TOKEN`, porque não existe coluna de papel. O DELETE passa a exigir o dono (Bearer) ou o administrador.

### 6. [HIGH] Autenticação ausente (AP-07)
File: src/AppManager.js:40, src/AppManager.js:66-75
Description: não existe login. No checkout, um e-mail já cadastrado basta para matricular e cobrar na conta dessa pessoa (`processPaymentAndEnroll(user.id)`, l.74), e `pwd` é ignorado.
Impact: qualquer pessoa cria matrículas e pagamentos em nome de outro usuário só sabendo o e-mail.
Recommendation: criar `POST /api/login` com token assinado (HMAC do `node:crypto`) com validade. Checkout com e-mail existente exige o Bearer do dono ou o administrador. Checkout com e-mail novo continua público, porque é o cadastro.

### 7. [HIGH] Regra de negócio na rota (AP-08)
File: src/AppManager.js:43-75, src/AppManager.js:46, src/AppManager.js:86-121
Description: o handler do checkout tem 50 linhas. Ele decide o pagamento (`cc.startsWith("4")`), cria o usuário e grava matrícula, pagamento e auditoria. O handler do relatório soma a receita e monta os alunos.
Impact: não dá para reutilizar nem testar a regra sem HTTP, e o simulador de pagamento fica preso à rota.
Recommendation: `checkoutService`, `paymentGateway` e `financialReportService`, com controllers finos (RP-07).

### 8. [HIGH] Estado global mutável e conexão compartilhada (AP-09)
File: src/utils.js:9-15, src/utils.js:25, src/AppManager.js:7, src/AppManager.js:59
Description: `globalCache` é um objeto de módulo sem limite que `logAndCache` grava a cada checkout e que ninguém lê. `totalRevenue` é exportado como número: quem importa recebe uma cópia, e o valor nunca muda. Todas as requisições usam uma só conexão SQLite. Isso é obrigatório com `:memory:`, mas não existe nada que isole as operações de várias etapas.
Impact: o cache cresce sem limite (vazamento de memória), e as etapas de checkouts simultâneos se intercalam na mesma conexão.
Recommendation: remover o cache e a variável sem uso. Manter a conexão única, injetada, com uma fila que serialize as transações (RP-08).

### 9. [HIGH] Dependência criada dentro da classe (AP-10)
File: src/AppManager.js:5-8, src/app.js:8-10
Description: o construtor faz `new sqlite3.Database(':memory:')`, e `app.js` não consegue injetar outro banco.
Impact: não dá para testar com outro banco nem trocar o caminho por configuração.
Recommendation: abrir a conexão em `database/connection.js` e passá-la aos models pela fábrica da aplicação (RP-08).

### 10. [HIGH] Configuração insegura de execução (AP-11)
File: src/app.js:5-6
Description: não há tratador de erros, e `NODE_ENV` não é definido. O handler padrão do Express 4 (finalhandler) devolve o stack trace na resposta fora de produção, por exemplo quando `express.json()` recebe um JSON malformado. Esse comportamento vem do padrão do framework e precisa ser confirmado na linha de base.
Impact: o stack trace expõe caminhos internos e versões.
Recommendation: tratador central que responde no formato do projeto (texto) sem stack, e log interno do erro (RP-09).

### 11. [HIGH] Erros que derrubam o processo (AP-12)
File: src/AppManager.js:46, src/utils.js:20 (chamada em src/AppManager.js:68), src/AppManager.js:92-93, src/AppManager.js:104-106
Description: `cc.startsWith` roda dentro de um callback do sqlite3. Se `card` vier como número, lança `TypeError` fora do Express. `Buffer.from(pwd)` lança erro com `pwd` numérico. Em l.92-93, `enrollments.length` ignora `err` (com erro, `enrollments` é `undefined`). Em l.104-106, `err` é ignorado.
Impact: um único `{"card": 4111222233334444}` derruba o servidor para todos (negação de serviço). Vou comprovar na linha de base.
Recommendation: validar o tipo dos campos antes de usar, usar `async/await` com erros repassados ao `next` e ter um tratador central (RP-09/RP-11).

### 12. [MEDIUM] Consultas N+1 (AP-13)
File: src/AppManager.js:89-106
Description: o relatório faz 1 consulta por curso (l.92) e mais 2 por matrícula (l.104, l.106).
Impact: com C cursos e M matrículas, são 1 + C + 2M consultas por chamada.
Recommendation: uma consulta com `LEFT JOIN` entre courses, enrollments, users e payments, ordenada por curso e matrícula (RP-10).

### 13. [MEDIUM] Tratamento de erro silencioso ou genérico (AP-14)
File: src/AppManager.js:38, src/AppManager.js:57-60, src/AppManager.js:133-135, src/AppManager.js:41, src/AppManager.js:51, src/AppManager.js:55, src/AppManager.js:70, src/AppManager.js:84
Description: em l.38, um erro de banco vira 404 "Curso não encontrado". Em l.57-60, uma falha no audit log é ignorada e a resposta é sucesso. Em l.133-135, o DELETE ignora `err` e responde sucesso. O mesmo `if (err) return res.status(500).send(...)` se repete em 6 pontos.
Impact: falhas reais ficam escondidas, e o cliente recebe sucesso falso.
Recommendation: classes de erro e um tratador central, mantendo as mensagens atuais (RP-09).

### 14. [MEDIUM] Operação em várias etapas sem transação (AP-17)
File: src/AppManager.js:40-75, src/AppManager.js:133, src/AppManager.js:12
Description: o checkout grava usuário, matrícula, pagamento e auditoria em 4 `INSERT` independentes. Se o pagamento falhar, a matrícula fica sem pagamento. A busca por e-mail seguida do `INSERT` (l.40, l.69), sem `UNIQUE` em `users.email` (l.12), deixa dois checkouts simultâneos criarem o mesmo e-mail duas vezes. O DELETE deixa matrículas e pagamentos órfãos, como a própria mensagem admite.
Impact: dados inconsistentes e usuários duplicados.
Recommendation: transação serializada com `BEGIN/COMMIT/ROLLBACK` no checkout e índice `UNIQUE` em `email` (RP-13). Os órfãos do DELETE ficam como pendência, porque apagar em cascata dado financeiro não é permitido.

### 15. [MEDIUM] Validação ausente (AP-15)
File: src/AppManager.js:29-35, src/AppManager.js:132-133
Description: só a presença dos campos é conferida. Não há checagem de tipo (string em `usr`, `eml`, `card` e `pwd`; inteiro em `c_id`), de formato de e-mail ou de `:id`. O DELETE de um id inexistente responde sucesso.
Impact: entrada errada vira queda (finding 11) ou dado sujo, e o cliente não sabe que o alvo não existia.
Recommendation: validação central com 400 "Bad Request" e 404 quando o usuário não existe (RP-11).

### 16. [MEDIUM] Callbacks aninhados e contadores manuais (AP-19)
File: src/AppManager.js:26, src/AppManager.js:37-77, src/AppManager.js:86-121
Description: `const self = this`. O checkout tem 6 níveis de callback (l.37→40→69→50→54→57). O relatório controla o fim com `coursesPending--` e `enrPending--`, com o mesmo bloco de finalização duplicado em l.96-98 e l.119-121. A ordem dos alunos depende de qual consulta termina primeiro.
Impact: o código é difícil de ler e de manter, e a ordem da resposta pode mudar entre chamadas.
Recommendation: helpers que transformam o sqlite3 em Promises e `async/await` (RP-15).

### 17. [MEDIUM] Dependências obsoletas transitivas (AP-18)
File: package.json:11, package-lock.json:2021-2045
Description: nenhuma API obsoleta aparece no código. O `sqlite3` 5.1.7 (dependência direta, última da linha 5) traz pacotes marcados `deprecated` no lock: `prebuild-install` e `tar` 6 diretamente, e, via `node-gyp` 8 (opcional), `glob`, `rimraf` < 4, `inflight`, `npmlog`, `gauge`, `are-we-there-yet` e `@npmcli/move-file`.
Impact: `tar` e `glob` antigos têm vulnerabilidades conhecidas, segundo o próprio aviso de deprecated. Eles rodam na instalação ou na compilação.
Recommendation: não há versão nova do `sqlite3` que resolva, e trocar o driver não é permitido nesta refatoração. Fica pendente (ver Pending Decisions).

### 18. [LOW] Números e textos mágicos (AP-20)
File: src/AppManager.js:46, src/AppManager.js:21, src/AppManager.js:48, src/AppManager.js:108, src/AppManager.js:37, src/AppManager.js:68, src/utils.js:6
Description: o prefixo `"4"` aprova o cartão. Os status `'PAID'` e `'DENIED'` aparecem em 3 lugares. `active = 1` está solto. A senha padrão é `"123456"` e a porta é `3000`.
Impact: mudar uma regra exige caçar literais.
Recommendation: constantes nomeadas em model e config (RP-16).

### 19. [LOW] Nomes que não explicam (AP-21)
File: src/AppManager.js:29-33, src/AppManager.js:52, src/utils.js:17, src/utils.js:1-25, src/AppManager.js:4
Description: as variáveis `u`, `e`, `p`, `cid`, `cc` e `enrId`, a função `badCrypto` e os arquivos `utils.js` (que guarda configuração) e `AppManager` (que faz tudo).
Impact: o código fica mais difícil de ler.
Recommendation: renomear por dentro. Os campos do contrato (`usr`, `eml`, `pwd`, `c_id`, `card`) não mudam (RP-16).

### 20. [LOW] Código morto (AP-22)
File: src/utils.js:2-3, src/utils.js:5, src/utils.js:9-15, src/utils.js:25, src/AppManager.js:2
Description: busca no projeto: `totalRevenue` é importado e nunca usado, `globalCache` é gravado e nunca lido, e `dbUser`, `dbPass` e `smtpUser` não têm referência.
Impact: o código passa a impressão de funções que não existem.
Recommendation: remover (RP-16).

### 21. [LOW] Console no lugar de log (AP-23)
File: src/utils.js:13, src/AppManager.js:45
Description: há `console.log` para eventos de negócio.
Impact: não há nível nem como silenciar.
Recommendation: um logger mínimo em `lib/logger.js`, com nível (RP-16).

## Deprecated APIs
| API em uso | Onde | Situação | Equivalente moderno |
|---|---|---|---|
| `prebuild-install`, `tar@6` (via `sqlite3@5.1.7`) | package-lock.json:1573, :2117 | marcados `deprecated` no registry | sem substituto dentro do `sqlite3` 5.x; exige outro driver (decisão humana) |
| `glob@7`, `rimraf@3`, `inflight`, `npmlog`, `gauge`, `are-we-there-yet`, `@npmcli/move-file` (via `node-gyp@8`, opcional do `sqlite3`) | package-lock.json:831, :1722, :1078, :1482, :767, :164, :37 | marcados `deprecated` | idem |

O que foi verificado no código: `new Buffer`, `url.parse`, `fs.exists`, `createCipher`, `substr`, `res.send(status)`, `req.param`, `app.del` e `body-parser`. Nenhuma ocorrência. `Buffer.from` e `express.json()` já são as formas atuais.

## Proposed Architecture
```
src/
├── app.js                       ponto de entrada: carrega config, monta o app e chama listen (porta 3000 mantida)
├── createApp.js                 fábrica: conecta banco, injeta models/services/controllers, registra rotas e tratador
├── config/index.js              variáveis de ambiente (PORT, AUTH_SECRET, AUTH_TOKEN_TTL_SECONDS, ADMIN_TOKEN, PAYMENT_GATEWAY_KEY, DB_PATH)
├── database/
│   ├── connection.js            abre o SQLite, helpers em Promise e transação serializada
│   └── schema.js                CREATE TABLE + UNIQUE(email) + seed (senha do seed com scrypt)
├── models/                      SQL parametrizado por entidade
│   ├── userModel.js · courseModel.js · enrollmentModel.js · paymentModel.js · auditLogModel.js
├── services/
│   ├── checkoutService.js       regra do checkout (usuário, pagamento, matrícula, auditoria) numa transação
│   ├── paymentGateway.js        simulador (prefixo 4 = PAID), sem logar o cartão
│   ├── financialReportService.js  relatório numa consulta com JOIN
│   ├── userService.js           exclusão com 404
│   └── authService.js           login e emissão/conferência de token HMAC com validade
├── controllers/                 leem req, validam, chamam o service e respondem
│   ├── authController.js · checkoutController.js · financialReportController.js · userController.js
├── routes/                      declaração das rotas e middlewares de acesso
│   ├── index.js · authRoutes.js · checkoutRoutes.js · adminRoutes.js · userRoutes.js
├── middlewares/
│   ├── auth.js                  Bearer (401), dono/admin (403), X-Admin-Token
│   ├── asyncHandler.js          repassa rejeições ao next
│   └── errorHandler.js          tratador central: texto, sem stack
├── lib/password.js · lib/logger.js
└── errors.js                    HttpError, BadRequest, NotFound, Authentication, Forbidden
```

## Proposed Behavior Changes
Classificação de acesso (RP-06): **E1** público para e-mail novo e dono para e-mail existente; **E2** administrador; **E3** dono ou administrador; **login** público. Como não existe papel de usuário no banco, o administrador é a credencial de serviço `X-Admin-Token` = `ADMIN_TOKEN`. Sem `ADMIN_TOKEN` definido, as rotas de administrador ficam bloqueadas.

| Endpoint | Hoje | Depois | Finding |
|---|---|---|---|
| POST /api/login (novo, público) | não existe | `{email, password}` → 200 `{token}` (HMAC, validade configurável); 400 "Bad Request"; 401 "Credenciais inválidas" | 6 |
| POST /api/checkout, e-mail novo | público | público, sem mudança (o cadastro continua aberto) | — |
| POST /api/checkout, e-mail já cadastrado | matricula e cobra na conta de qualquer pessoa só com o e-mail | exige `Authorization: Bearer` do dono do e-mail ou `X-Admin-Token`; sem token ou token inválido → 401 "Token inválido"; token de outro usuário → 403 "Acesso negado" | 6 |
| POST /api/checkout, tipos errados (`card` ou `pwd` numéricos, `c_id` não inteiro) | derruba o processo ou erro inesperado | 400 "Bad Request" | 11, 15 |
| POST /api/checkout, sem `pwd` | conta criada com a senha "123456" | conta criada sem senha utilizável (não faz login); resposta igual | 3 |
| POST /api/checkout, falha ao gravar auditoria | responde 200 mesmo assim | desfaz a transação e responde 500 "Erro Pagamento" | 13, 14 |
| GET /api/admin/financial-report (administrador) | aberto | exige `X-Admin-Token` igual a `ADMIN_TOKEN`; senão 403 "Acesso negado"; corpo igual; ordem determinística (curso, matrícula) | 5, 12 |
| DELETE /api/users/:id (dono ou administrador) | aberto e sempre 200 | sem credencial → 401 "Token inválido"; Bearer de outro usuário → 403 "Acesso negado"; id inexistente ou não numérico → 404 "Usuário não encontrado"; sucesso com a mesma mensagem de hoje | 5, 13, 15 |
| Qualquer rota, JSON malformado | 400 com stack trace (a confirmar na linha de base) | 400 "Bad Request", sem stack | 10 |

## Pending Decisions
- **Órfãos no DELETE de usuário:** matrículas e pagamentos continuam no banco. Apagar em cascata dado financeiro não é permitido. Recomendo soft delete (`deleted_at`) ou chave estrangeira com `RESTRICT`.
- **Usuário criado com pagamento recusado:** hoje o usuário novo é gravado antes da recusa (l.69 vs l.48), e o comportamento será mantido por ser regra de negócio. Recomendo criar o usuário só depois da aprovação.
- **`pwd` opcional no checkout:** continua opcional, porque torná-lo obrigatório quebra o contrato. Recomendo exigir.
- **Sem papel de usuário:** o administrador será uma credencial de serviço (`ADMIN_TOKEN`). Recomendo uma coluna `role` e login de administrador.
- **Número de cartão em texto no corpo:** continua (contrato). Recomendo tokenizar no front, seguindo PCI-DSS.
- **Chave `pk_live` exposta:** sai do código, mas precisa ser rotacionada no gateway.
- **Dependências obsoletas do `sqlite3`:** trocar o driver (por exemplo, `better-sqlite3` ou `node:sqlite`) é decisão do time.

================================
Total: 21 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
