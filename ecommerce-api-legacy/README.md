# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
ADMIN_TOKEN=<um-valor-secreto> AUTH_SECRET=<outro-valor-secreto> npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot.
As variáveis aceitas estão em `.env.example`. Nenhuma é obrigatória para subir, mas:

- sem `ADMIN_TOKEN`, as rotas de administrador respondem 403 para todos;
- sem `AUTH_SECRET`, uma chave aleatória é gerada a cada boot e os tokens deixam de valer no restart.

Exemplos de requisições estão em `api.http`.

## Estrutura

```
src/
├── app.js            ponto de entrada (lê a config e sobe o servidor)
├── createApp.js      monta banco, models, services, controllers, rotas e tratador de erros
├── config/           variáveis de ambiente
├── database/         conexão (fila de transações) e esquema com seed
├── models/           SQL por entidade
├── services/         checkout, relatório financeiro, usuários, autenticação e gateway simulado
├── controllers/      leitura e validação da requisição, resposta
├── routes/           um router por domínio, com o controle de acesso
├── middlewares/      autenticação, asyncHandler e tratador central de erros
└── lib/              hash de senha (scrypt) e logger
```

## Endpoints e acesso

| Endpoint | Acesso |
|---|---|
| `POST /api/login` | público: `{ "email", "password" }` → `{ "token" }` |
| `POST /api/checkout` | público para e-mail novo (cria a conta). Para e-mail já cadastrado: `Authorization: Bearer <token>` do dono ou `X-Admin-Token` |
| `GET /api/admin/financial-report` | administrador: `X-Admin-Token: <ADMIN_TOKEN>` |
| `DELETE /api/users/:id` | dono (`Authorization: Bearer <token>`) ou administrador (`X-Admin-Token`) |

Sem credencial ou com token inválido ou vencido, a resposta é 401 (`Token inválido`). Com credencial sem permissão, 403 (`Acesso negado`).

Para obter o primeiro token, faça login com o usuário do seed (`leonan@fullcycle.com.br`, senha `123`) ou com a conta criada num checkout com `pwd`. Conta criada sem `pwd` não tem senha utilizável e não faz login.

## Pendências conhecidas

- `DELETE /api/users/:id` mantém matrículas e pagamentos do usuário (sem cascata em dado financeiro). Falta decidir entre soft delete e chave estrangeira com `RESTRICT`.
- O checkout cria o usuário novo mesmo quando o pagamento é recusado, como antes.
- `pwd` continua opcional no checkout.
- Não há papel de usuário: o administrador é a credencial de serviço `ADMIN_TOKEN`.
- O `sqlite3` 5.1.7 traz dependências transitivas marcadas como obsoletas (`tar`, `glob`, `prebuild-install`...).
- A chave de gateway e a senha de banco que estavam no código continuam no histórico do git e precisam ser trocadas.
