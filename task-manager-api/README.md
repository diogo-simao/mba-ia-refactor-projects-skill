# task-manager-api

API de Task Manager em Python/Flask (Flask-SQLAlchemy + SQLite), organizada em MVC: configuração, models, validadores, services, controllers, rotas e middlewares de autenticação e de erros.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # opcional: defina SECRET_KEY e as demais variáveis
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000` (`HOST`/`PORT` mudam o endereço). O `seed.py` recria o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo: **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias. Bancos criados pela versão anterior continuam funcionando, inclusive o login.

### Variáveis de ambiente

| Variável | Padrão | Uso |
|---|---|---|
| `SECRET_KEY` | aleatória a cada início | Assina os tokens de login. Sem ela, os tokens deixam de valer no restart |
| `TOKEN_TTL_SECONDS` | `3600` | Validade do token |
| `DATABASE_URL` | `sqlite:///tasks.db` | Banco de dados |
| `CORS_ORIGINS` | `*` | Origens liberadas, separadas por vírgula |
| `HOST` / `PORT` | `0.0.0.0` / `5000` | Endereço do servidor |
| `FLASK_DEBUG` | `false` | Liga o modo debug (só em desenvolvimento local) |
| `LOG_LEVEL` | `INFO` | Nível do log |

## Autenticação

1. Faça login e pegue o `token`:

   ```bash
   curl -s -X POST localhost:5000/login -H 'Content-Type: application/json' \
        -d '{"email": "joao@email.com", "password": "1234"}'
   ```

   O seed cria `joao@email.com` (admin), `maria@email.com` (user) e `pedro@email.com` (manager). As senhas estão em `seed.py` e servem só para desenvolvimento.

2. Envie o token nas rotas protegidas: `Authorization: Bearer <token>`.

Sem token, ou com token inválido ou vencido, a resposta é `401 {"error": "Token inválido"}`. Sem permissão, é `403 {"error": "Acesso negado"}`. O papel é lido do banco a cada requisição, então um usuário desativado perde o acesso na hora.

| Acesso | Endpoints |
|---|---|
| Público | `GET /health`, `GET /`, `POST /login`, `POST /users` (só papel `user`; outro papel exige token de admin), `GET /categories` |
| Usuário autenticado | `GET /tasks`, `GET /tasks/<id>`, `GET /tasks/search`, `GET /tasks/stats`, `POST /tasks`, `GET /users/<id>/tasks` |
| Dono ou admin | `PUT`/`DELETE /tasks/<id>` (dono = `user_id` da task), `GET`/`PUT`/`DELETE /users/<id>`, `GET /reports/user/<id>` |
| Administrador | `GET /users`, `GET /reports/summary`, `POST`/`PUT`/`DELETE /categories`, troca de `role` em `PUT /users/<id>` |

## Estrutura

```
app.py           ponto de entrada: create_app() e servidor
config.py        configuração lida do ambiente
database.py      instância do SQLAlchemy e gravação com rollback
errors.py        exceções da aplicação (400, 401, 403, 404, 409, 500)
models/          entidades, regras próprias e consultas
validators/      validação de entrada (mesma regra para criar e atualizar)
services/        regras de negócio, login e relatórios
controllers/     leem a requisição e montam a resposta
routes/          blueprints: método, caminho e nível de acesso
middlewares/     autenticação e tratador central de erros
utils/dates.py   data UTC e conversão de datas
seed.py          carga inicial
```
