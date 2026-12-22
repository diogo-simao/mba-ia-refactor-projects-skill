# Catálogo de anti-patterns

Percorra todos os itens. Os sinais são o ponto de partida da busca: confirme lendo o trecho antes de registrar o finding.

## Escala de severidade

| Severidade | Quando usar |
|---|---|
| CRITICAL | Falha grave de segurança ou arquitetura: expõe dado sensível, permite tomar o sistema ou mistura todas as responsabilidades num lugar só |
| HIGH | Violação forte de MVC ou SOLID que dificulta manutenção e teste, ou falha que derruba ou expõe a aplicação em certas condições |
| MEDIUM | Duplicação, falta de padrão, validação ausente, perda moderada de desempenho ou de integridade |
| LOW | Legibilidade, nomes, números mágicos e código morto |

A severidade indicada em cada item é o padrão. Suba ou desça um nível quando o contexto justificar, e explique o motivo no impacto.

## Resumo

| Código | Anti-pattern | Severidade | Transformação |
|---|---|---|---|
| AP-01 | God Class ou God File | CRITICAL | RP-01 |
| AP-02 | Injeção de SQL, comando ou template | CRITICAL | RP-02 |
| AP-03 | Credenciais no código | CRITICAL | RP-03 |
| AP-04 | Senha sem proteção adequada | CRITICAL | RP-04 |
| AP-05 | Dado sensível em resposta ou log | CRITICAL | RP-05 |
| AP-06 | Operação perigosa ou privilegiada sem proteção | CRITICAL | RP-06 |
| AP-07 | Autenticação falsa ou ausente | HIGH | RP-06 |
| AP-08 | Regra de negócio na rota, no controller ou no acesso a dados | HIGH | RP-07 |
| AP-09 | Estado global mutável e conexão compartilhada | HIGH | RP-08 |
| AP-10 | Dependência criada dentro da classe, sem injeção | HIGH | RP-08 |
| AP-11 | Configuração insegura de execução | HIGH | RP-03 |
| AP-12 | Erro assíncrono ou inesperado que derruba o processo | HIGH | RP-09 |
| AP-13 | Consultas N+1 | MEDIUM | RP-10 |
| AP-14 | Tratamento de erro repetido, genérico ou silencioso | MEDIUM | RP-09 |
| AP-15 | Validação ausente ou inconsistente | MEDIUM | RP-11 |
| AP-16 | Lógica duplicada | MEDIUM | RP-12 |
| AP-17 | Operação em várias etapas sem transação | MEDIUM | RP-13 |
| AP-18 | API obsoleta (deprecated) | MEDIUM | RP-14 |
| AP-19 | Callbacks aninhados e controle manual de concorrência | MEDIUM | RP-15 |
| AP-20 | Números e textos mágicos | LOW | RP-16 |
| AP-21 | Nomes que não explicam | LOW | RP-16 |
| AP-22 | Código morto e imports sem uso | LOW | RP-16 |
| AP-23 | Saída de console no lugar de log | LOW | RP-16 |

## CRITICAL

### AP-01: God Class ou God File
- **Sinais:** o mesmo arquivo ou classe abre conexão, executa SQL, declara rotas e decide regra de negócio; um arquivo de dados que cobre três ou mais entidades; mais de 300 linhas com responsabilidades distintas.
- **Cuidado:** tamanho sozinho não basta. Um arquivo longo com uma responsabilidade só não é God Class.

### AP-02: Injeção
- **Sinais:** SQL montado com `+`, `%`, `.format(`, f-string, template literal ou `StringBuilder` com valor externo; `execute(` ou `query(` que recebe variável sem parâmetros; `eval`, `exec`, `os.system`, `child_process.exec` ou `shell=True` com entrada do usuário.
- **Cuidado:** inclua os trechos em que o valor já passou por conversão para número, com risco menor, porque o padrão é o mesmo. Consulta com `?`, `$1`, `%s` em parâmetros separados ou ORM está correta.

### AP-03: Credenciais no código
- **Sinais:** literais atribuídos a `SECRET`, `KEY`, `PASS`, `PASSWORD`, `TOKEN`, `DSN` ou `credentials`; prefixos como `sk_`, `pk_live`, `AKIA`; URL de conexão com senha; valor padrão real em `getenv("X", "valor-real")`.
- **Cuidado:** usuário e servidor de um serviço interno entram junto da senha. Senha de dados de exemplo é caso de AP-04.

### AP-04: Senha sem proteção adequada
- **Sinais:** senha comparada ou gravada em texto puro; MD5, SHA-1 ou SHA-256 direto, sem salt e sem custo; base64 ou laço caseiro como "hash"; senha padrão quando o campo não vem.
- **Correto:** bcrypt, scrypt, argon2 ou PBKDF2 com salt, e comparação em tempo constante.

### AP-05: Dado sensível em resposta ou log
- **Sinais:** campo de senha, hash, token ou chave em serializador (`to_dict`, `toJSON`, `SELECT *` devolvido direto); rota de saúde que mostra configuração; log com cartão, documento, senha, token ou chave.

### AP-06: Operação perigosa ou privilegiada sem proteção
- **Sinais:** rota que executa SQL ou comando recebido na requisição, apaga tabelas, reinicia ou semeia o banco; caminhos `/admin`, `/debug`, `/internal`; nada confere quem chamou.

## HIGH

### AP-07: Autenticação falsa ou ausente
- **Sinais:** token previsível ou fixo (`"token-" + id`); token emitido e nunca conferido; rota que altera ou apaga dados de outros sem identificar o autor; cadastro público que aceita o próprio papel ou perfil (`role`, `is_admin`); relatório financeiro ou dados pessoais abertos.
- **Severidade:** CRITICAL quando o sistema finge autenticar, porque quem usa acredita estar protegido.
- **Correção:** aplique o RP-06 na Fase 3. Trocar o token falso por um assinado não basta: o finding só está resolvido quando as rotas protegidas conferem o token e o papel.

### AP-08: Regra de negócio no lugar errado
- **Sinais:** rota ou controller com cálculo, desconto, estoque, estatística ou chamada a serviço externo; função de acesso a dados que decide desconto, status ou notificação; handler com mais de 40 linhas.

### AP-09: Estado global mutável e conexão compartilhada
- **Sinais:** `global`, variável de módulo alterada em função, objeto exportado e modificado por outros; cache em memória sem limite; uma só conexão de banco para todas as threads (`check_same_thread=False`).

### AP-10: Dependência criada dentro da classe
- **Sinais:** construtor que faz `new Database()`, `SMTP(...)` ou `HttpClient()`; módulo que abre conexão ao ser importado; teste que exigiria banco ou rede reais.

### AP-11: Configuração insegura de execução
- **Sinais:** `debug=True`, `DEBUG = True`, stack trace na resposta; CORS liberado para qualquer origem junto com credenciais; servidor de desenvolvimento em `0.0.0.0` com debug ligado.
- **Correção:** desligue o debug e mantenha o endereço, porque quem roda em container depende dele.

### AP-12: Erro que derruba o processo
- **Sinais:** callback que ignora `err` e usa o resultado; exceção possível dentro de callback ou Promise sem `catch`; método chamado em campo do corpo sem conferir o tipo; `panic` sem recuperação; handler assíncrono que não repassa o erro ao framework.

## MEDIUM

### AP-13: Consultas N+1
- **Sinais:** consulta dentro de `for`, `forEach` ou `map`; relação carregada sob demanda dentro de laço ou de serializador (`len(author.books)`); vários `COUNT` em sequência que um `GROUP BY` resolveria.

### AP-14: Tratamento de erro repetido, genérico ou silencioso
- **Sinais:** o mesmo `try/catch` em todos os handlers; `except:` vazio; `catch (Exception)` que devolve `str(e)` ao cliente; erro do cliente que vira 500; sucesso respondido sem olhar o erro.

### AP-15: Validação ausente ou inconsistente
- **Sinais:** campo usado sem conferir presença ou tipo; criação e atualização com regras diferentes; quantidade, preço ou limite que aceita negativo ou texto; referência a registro que não existe; conversão direta de parâmetro (`int(x)`, `parseInt`) sem tratar falha; lista sem paginação.

### AP-16: Lógica duplicada
- **Sinais:** o mesmo bloco de validação, serialização ou cálculo em dois ou mais lugares; função pronta no projeto que ninguém chama enquanto outros arquivos repetem o que ela faz.

### AP-17: Operação em várias etapas sem transação
- **Sinais:** dois ou mais `INSERT`, `UPDATE` ou `DELETE` que formam uma operação só, sem transação ou sem `rollback`; leitura de saldo ou estoque seguida de escrita sem proteção contra concorrência; exclusão que deixa registros órfãos.
- **Cuidado:** alguns ORMs já limpam ou apagam as referências na exclusão (no SQLAlchemy, o `relationship` padrão grava `NULL` na chave estrangeira dos filhos carregados). Confirme antes de afirmar que sobram órfãos.

### AP-18: API obsoleta (deprecated)
Verifique em três passos e relate o resultado mesmo quando não houver ocorrência:
1. Compare as chamadas do código com a tabela abaixo.
2. Use o que você sabe sobre a versão declarada no manifesto para achar casos fora da tabela.
3. Procure o campo `"deprecated"` no `package-lock.json` e avisos equivalentes de outras ferramentas. Informe só as dependências diretas, ou a direta que traz as indiretas.

| Ecossistema | Obsoleto | Equivalente moderno |
|---|---|---|
| Python | `datetime.utcnow()`, `utcfromtimestamp()` (3.12) | `datetime.now(timezone.utc)` |
| Python | `asyncio.get_event_loop()` sem loop ativo; módulos `imp`, `cgi`, `distutils` | `asyncio.run()`; `importlib`, bibliotecas atuais, `setuptools` |
| SQLAlchemy 2.x | `Model.query.get(id)`, `session.query(X).get(id)` | `session.get(X, id)` |
| SQLAlchemy 2.x | `Model.query` e `session.query` (legado, sem remoção prevista) | `select()` com `session.execute()` |
| Flask | `before_first_request`, `FLASK_ENV`, `flask.__version__` | Código na fábrica da aplicação, `--debug`, `importlib.metadata` |
| Django | `ugettext`, `url()` de `django.conf.urls`, `USE_L10N` | `gettext`, `path()` ou `re_path()`, padrão atual |
| Node.js | `new Buffer()`, `url.parse()`, `fs.exists()`, `crypto.createCipher()` | `Buffer.from()`, `new URL()`, `fs.access()`, `crypto.createCipheriv()` |
| JavaScript | `String.prototype.substr()`, `escape()` | `slice()`, `encodeURIComponent()` |
| Express | `res.send(status)`, `req.param()`, `app.del()`, `res.sendfile()`; pacote `body-parser` para JSON | `res.sendStatus()`, `req.params` e afins, `app.delete()`, `res.sendFile()`; `express.json()` |
| npm | pacotes `request`, `moment` (manutenção), `node-uuid` | `fetch`, `Intl` ou `date-fns`, `crypto.randomUUID()` |
| Java e Spring | `WebSecurityConfigurerAdapter`, `javax.*`, `new Date(ano, ...)`, `new Integer()` | `SecurityFilterChain`, `jakarta.*`, `java.time`, `Integer.valueOf()` |
| PHP | `mysql_*`, `utf8_encode()`, `strftime()` | PDO ou `mysqli`, `mb_convert_encoding()`, `IntlDateFormatter` |
| Go | `ioutil.*`, `rand.Seed()` | `io` e `os`, gerador automático |
| .NET | `WebClient`, `BinaryFormatter` | `HttpClient`, `System.Text.Json` |
| Ruby on Rails | `before_filter`, `update_attributes` | `before_action`, `update` |

### AP-19: Callbacks aninhados e controle manual de concorrência
- **Sinais:** três ou mais níveis de callback; contadores para saber quando tudo terminou (`pending--`); `self = this`; ordem da resposta que depende de qual consulta termina primeiro.

## LOW

### AP-20: Números e textos mágicos
- **Sinais:** limite, taxa, faixa ou tamanho solto em condição; a mesma lista de status escrita em mais de um lugar; constante que existe e não é usada.

### AP-21: Nomes que não explicam
- **Sinais:** variáveis de uma ou duas letras fora de laço curto; abreviação própria; nome que esconde uma função nativa; arquivo cujo nome não diz o que contém.
- **Cuidado:** campo do contrato da API não muda de nome. Renomeie só por dentro.

### AP-22: Código morto e imports sem uso
- **Sinais:** import, função, variável, dependência ou arquivo sem referência. Confirme com uma busca no projeto inteiro.

### AP-23: Saída de console no lugar de log
- **Sinais:** `print`, `console.log` ou `System.out` para registrar eventos. A mensagem de inicialização não conta.
