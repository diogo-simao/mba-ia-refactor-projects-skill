# Análise de projeto

Heurísticas da Fase 1. Elas valem para qualquer linguagem: procure primeiro o manifesto de dependências e depois confirme no código.

## 1. Arquivos que contam

Liste os arquivos versionados (`git ls-files`) ou, sem git, percorra o diretório. Ignore dependências e artefatos: `node_modules`, `vendor`, `venv`, `.venv`, `__pycache__`, `dist`, `build`, `target`, `bin`, `obj`, `coverage`, `.git`, `.claude`, arquivos de lock e código gerado.

"Source files" conta só os arquivos de código do projeto, inclusive scripts e testes. Não entram documentação, manifestos nem arquivos vazios. Para o total de linhas, use `wc -l`.

## 2. Linguagem e framework

| Manifesto | Linguagem | Frameworks comuns e como reconhecer |
|---|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py` | Python | Flask: `Flask(__name__)`, `@app.route`, `Blueprint`. FastAPI: `FastAPI()`, `APIRouter`. Django: `manage.py`, `urls.py` |
| `package.json` | JavaScript ou TypeScript (`tsconfig.json`) | Express: `express()`, `app.get(`. NestJS: `@Controller`. Fastify: `fastify()`. Koa: `new Koa()` |
| `pom.xml`, `build.gradle*` | Java ou Kotlin | Spring: `@RestController`, `@SpringBootApplication`. Quarkus e JAX-RS: `@Path` |
| `composer.json` | PHP | Laravel: `artisan`, `routes/api.php`. Symfony: `bin/console`. Slim: `AppFactory` |
| `go.mod` | Go | `net/http`, Gin: `gin.Default()`, Echo: `echo.New()`, Fiber: `fiber.New()` |
| `Gemfile` | Ruby | Rails: `config/routes.rb`. Sinatra: `require 'sinatra'` |
| `*.csproj`, `*.sln` | C# | ASP.NET: `WebApplication.CreateBuilder`, `[ApiController]` |
| `Cargo.toml` | Rust | Axum: `Router::new()`. Actix: `HttpServer::new` |
| `mix.exs` | Elixir | Phoenix: `router.ex` |

Sem manifesto, use a extensão mais comum e os imports. Pegue a versão do manifesto ou do lock. Se não estiver declarada, escreva "não declarada". Com mais de uma linguagem, indique a do backend e cite as outras.

## 3. Banco de dados

| Sinal | O que indica |
|---|---|
| Driver: `sqlite3`, `psycopg`, `pg`, `mysql2`, `pymongo`, `jdbc:`, `database/sql` | Banco e acesso direto, sem ORM |
| ORM: SQLAlchemy, Django ORM, Sequelize, Prisma, TypeORM, Hibernate, Eloquent, ActiveRecord, GORM, EF Core | Models já mapeados |
| `CREATE TABLE`, `__tablename__`, `@Entity`, `sequelize.define`, `schema.prisma`, pasta de migrations | Lista de tabelas |
| `:memory:`, caminho de arquivo, URL de conexão | Persistente ou em memória, o que muda a validação da Fase 3 |

Anote como a conexão é criada (global, por requisição ou pool) e quem cria o esquema e os dados iniciais.

## 4. Domínio

Deduza pelos nomes de rotas, tabelas e entidades. Escreva em uma linha o tipo do sistema e as entidades principais, por exemplo "API de biblioteca (livros, leitores, empréstimos)". Se o README e o código discordarem, vale o código.

## 5. Arquitetura atual

Responda com arquivos e linhas:

1. Onde as rotas são declaradas?
2. Quem lê a requisição e monta a resposta?
3. Onde ficam a validação e a regra de negócio?
4. Quem conversa com o banco?
5. De onde vem a configuração?
6. Como os erros são tratados?

Classifique pelo que o código faz, e não pelo nome das pastas:

| Nível | Característica | O que a Fase 3 tende a fazer |
|---|---|---|
| Monolítica | Duas ou mais responsabilidades no mesmo arquivo ou classe, sem camadas | Criar todas as camadas |
| Separada só no nome | Arquivos chamados models ou controllers, mas com SQL, regra e HTTP misturados | Redistribuir as responsabilidades e dividir por domínio |
| Parcial | Camadas reais, com falta de alguma ou vazamento entre elas | Manter o que funciona, criar a camada que falta e corrigir os vazamentos |
| Em camadas | Responsabilidades bem separadas | Corrigir só os findings |

## 6. Inventário de endpoints

Liste todas as rotas, inclusive as declaradas fora do arquivo principal, de saúde e administrativas. Some prefixos de blueprints, routers e controllers. Para cada uma, anote os parâmetros, os campos do corpo, os status possíveis e as mensagens: é esse o contrato que a Fase 3 preserva. Procure exemplos prontos em arquivos `.http`, coleções do Postman, OpenAPI e testes.

## 7. Como executar

Anote o comando documentado, a porta, as variáveis de ambiente, os scripts de carga inicial e a versão do runtime exigida. Compare com a versão instalada na máquina antes de escolher onde executar na Fase 3.
