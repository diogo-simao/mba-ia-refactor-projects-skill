# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo. Num banco criado por versões anteriores, as senhas em texto puro são convertidas para hash na inicialização e os logins continuam funcionando.

## Configuração

Todas as variáveis são opcionais. Veja `.env.example`.

| Variável | Padrão | Uso |
|---|---|---|
| `SECRET_KEY` | aleatória a cada boot | Assina os tokens de login. Sem ela, os tokens deixam de valer no restart |
| `TOKEN_TTL_SEGUNDOS` | `3600` | Validade do token |
| `DATABASE_PATH` | `loja.db` | Arquivo SQLite |
| `DEBUG` | `false` | Modo debug do Flask. Nunca ligue em produção |
| `HOST` / `PORT` | `0.0.0.0` / `5000` | Endereço do servidor |
| `CORS_ORIGINS` | `*` | Origens permitidas no CORS |

A chave fixa usada pela versão antiga continua no histórico do git: considere-a comprometida.

## Autenticação

O `POST /login` devolve `dados.token`. Envie-o nas rotas protegidas:

```bash
TOKEN=$(curl -s -X POST localhost:5000/login -H 'Content-Type: application/json' \
  -d '{"email":"admin@loja.com","senha":"admin123"}' | python -c 'import json,sys;print(json.load(sys.stdin)["dados"]["token"])')
curl -s localhost:5000/usuarios -H "Authorization: Bearer $TOKEN"
```

O primeiro administrador é o `admin@loja.com` do seed. Troque as senhas de exemplo antes de qualquer uso real.

| Acesso | Rotas |
|---|---|
| Público | `GET /`, `GET /health`, `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>`, `POST /usuarios`, `POST /login` |
| Usuário autenticado | `POST /pedidos` (só com o próprio `usuario_id`; administrador pode usar qualquer um) |
| Dono ou administrador | `GET /usuarios/<id>`, `GET /pedidos/usuario/<usuario_id>` |
| Administrador | `POST/PUT/DELETE /produtos`, `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db`, `POST /admin/query` |

Sem token ou com token inválido ou vencido, a resposta é 401. Sem permissão, 403. O cadastro público cria só `cliente`; `"tipo": "admin"` exige o token de um administrador.

## Estrutura

```
app.py                 ponto de entrada
loja/
  __init__.py          create_app: config, banco, autenticação, rotas e erros
  config.py            configuração lida do ambiente
  erros.py             exceções da aplicação (400, 401, 403, 404)
  seguranca.py         hash e conferência de senha
  validacao.py         validação de entrada
  database/            conexão por requisição, esquema/seed/migração e operações administrativas
  models/              produto, usuário e pedido (SQL parametrizado)
  services/            autenticação, cadastro, pedido, relatório e notificação
  middlewares/         autenticação e tratador central de erros
  controllers/         leitura da requisição e montagem da resposta
  routes/              blueprints com os caminhos da API
```
