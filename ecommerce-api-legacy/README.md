# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
ADMIN_TOKEN=um-token-forte npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot.

Exemplos de requisições estão em `api.http`.

## Configuração

As variáveis estão em `.env.example`:

| Variável | Padrão | Uso |
|---|---|---|
| `PORT` | `3000` | Porta HTTP |
| `ADMIN_TOKEN` | vazio | Valor exigido no cabeçalho `X-Admin-Token` de `/api/admin/*`. Sem ele, essas rotas respondem `403 Acesso negado` |
| `LOG_LEVEL` | `info` | `error`, `warn`, `info` ou `debug` |

## Endpoints

| Método | Caminho | Observação |
|---|---|---|
| POST | `/api/checkout` | Corpo `usr`, `eml`, `pwd` (opcional), `c_id`, `card` |
| GET | `/api/admin/financial-report` | Exige `X-Admin-Token` |
| DELETE | `/api/users/:id` | `404 Usuário não encontrado` para id inexistente |

## Estrutura

```
src/
├── app.js              ponto de entrada: config, banco, seeds e servidor
├── createApp.js        monta models, services, controllers, rotas e tratador de erros
├── config/             variáveis de ambiente
├── database/           conexão (fila de transações) e esquema/seeds
├── models/             um arquivo por tabela
├── services/           checkout, relatório financeiro, usuários e gateway simulado
├── controllers/        leitura da requisição e resposta
├── routes/             um Router por domínio
├── middlewares/        autenticação admin, async e tratador de erros
├── lib/                logger e hash de senha (scrypt)
└── errors.js           erros da aplicação
```
