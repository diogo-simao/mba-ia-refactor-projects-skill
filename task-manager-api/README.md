# task-manager-api

API de Task Manager em Python/Flask (tasks, usuários, categorias e relatórios), organizada em camadas MVC.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # opcional: defina SECRET_KEY e o que mais precisar
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` apaga e popula o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo. **Rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

Também funciona com `flask --app app run`, que usa a fábrica `create_app()`.

## Configuração

As variáveis estão em `.env.example`. Nenhuma é obrigatória:

| Variável | Padrão | Uso |
|---|---|---|
| `SECRET_KEY` | aleatória a cada início | Assina o token de login |
| `DATABASE_URL` | `sqlite:///tasks.db` | Banco de dados |
| `HOST` / `PORT` | `0.0.0.0` / `5000` | Endereço do servidor |
| `FLASK_DEBUG` | `false` | Modo debug (só em desenvolvimento) |
| `CORS_ORIGINS` | `*` | Origens liberadas, separadas por vírgula |
| `TOKEN_TTL_SECONDS` | `3600` | Validade gravada no token |
| `LOG_LEVEL` | `INFO` | Nível de log |

## Estrutura

```
app.py            ponto de entrada: create_app() monta as peças e inicia o servidor
config.py         configuração lida do ambiente
database.py       instância do SQLAlchemy e gravação com rollback
errors.py         exceções de domínio (400, 401, 403, 404, 409, 500)
middlewares/      tratador central de erros
models/           entidades, regras próprias e consultas (Task, User, Category)
validators/       validação dos corpos e parâmetros, com as mensagens da API
services/         regras que cruzam entidades: tasks, usuários, login, categorias, relatórios
controllers/      leem a requisição, chamam o service e montam a resposta
routes/           blueprints: só ligam método e caminho ao controller
utils/            data UTC e cálculo de percentual
seed.py           carga inicial
```

## Segurança

- As senhas são gravadas com `werkzeug.security` (scrypt). Usuários de bancos antigos, com hash MD5, entram normalmente e têm o hash regravado no primeiro login.
- O `token` devolvido por `POST /login` é assinado com `SECRET_KEY`. **Nenhuma rota exige o token ainda.**
- A chave e a senha SMTP que ficavam no código continuam no histórico do git e devem ser trocadas.
