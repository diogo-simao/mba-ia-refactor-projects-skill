# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo. As senhas são gravadas com hash; bancos antigos com senha em texto puro são migrados no boot, sem perder os logins.

## Configuração

Variáveis de ambiente (veja `.env.example`):

| Variável | Padrão | Uso |
|---|---|---|
| `DB_PATH` | `loja.db` | Caminho do banco SQLite |
| `ADMIN_TOKEN` | vazio | Token das rotas `/admin/*`, enviado no cabeçalho `X-Admin-Token`. Sem ele, essas rotas respondem 403 |
| `APP_DEBUG` | `false` | Liga o modo debug do Flask |
| `HOST` / `PORT` | `0.0.0.0` / `5000` | Endereço do servidor |

Exemplo de rota administrativa:

```bash
ADMIN_TOKEN=troque-isto python app.py
curl -X POST localhost:5000/admin/reset-db -H "X-Admin-Token: troque-isto"
```

## Estrutura

```
app.py                 ponto de entrada
loja/
├── __init__.py        create_app(): monta config, banco, rotas e tratador de erros
├── config.py          configuração lida do ambiente
├── erros.py           exceções de domínio
├── validacao.py       conferências de tipo
├── seguranca.py       hash de senha e comparação de token
├── database/          conexão por requisição, transações, esquema/seed e operações admin
├── models/            produto, usuario, pedido (SQL parametrizado e serialização)
├── services/          pedido, relatório e notificações
├── controllers/       leitura da requisição e montagem da resposta
├── routes/            um Blueprint por domínio
└── middlewares/       tratador central de erros e proteção admin
```
