# Arquitetura alvo: MVC em APIs

Numa API não há tela, então a View é a camada que recebe a rota e apresenta o dado em JSON.

## Camadas e responsabilidades

| Camada | Faz | Não faz |
|---|---|---|
| **Config** | Lê variáveis de ambiente, define padrões seguros e valida o que é obrigatório | Guardar segredo no código |
| **Model** | Representa as entidades, acessa o banco e garante as regras próprias da entidade | Conhecer requisição, resposta ou status HTTP |
| **View/Routes** | Liga método e caminho ao controller e define o formato da resposta | Consultar banco ou decidir regra |
| **Controller** | Lê a requisição, pede a validação, chama model ou service e escolhe o status | Escrever SQL ou fazer cálculo de negócio |
| **Service** (opcional) | Coordena operações com mais de uma entidade, transações e integrações externas | Conhecer HTTP |
| **Middleware** | Trata o que é comum a todas as rotas: erros, autenticação e log | Conter regra de um domínio específico |
| **Entry point** | Monta as peças (composition root) e inicia o servidor | Ter rota, SQL ou regra |

Crie a camada de service só quando houver regra que cruza entidades ou integração externa. Num CRUD simples, controller e model bastam.

## Direção das dependências

```
entry point -> routes -> controllers -> services -> models -> banco
                 ^                          |
            middlewares                  config
```

- A dependência aponta sempre para dentro. Model não importa controller, e service não importa rota.
- Objetos de requisição e resposta param no controller. Dali para dentro circulam valores simples ou entidades.
- Banco, gateways e clientes externos chegam por parâmetro ou construtor, montados no entry point.
- Regra de negócio sinaliza problema com exceção própria (`NotFoundError`, `ValidationError`). Quem traduz para status HTTP é o tratador central.

## Estrutura de referência

```
<raiz ou src>/
├── config/         configuração lida do ambiente
├── database/       conexão, esquema e dados iniciais
├── models/         um arquivo por entidade
├── services/       regras que cruzam entidades e integrações
├── controllers/    um arquivo por domínio
├── views/ ou routes/   rotas e serializadores, um arquivo por domínio
├── middlewares/    tratamento de erro e autenticação
└── app.<ext>       composition root
```

Ajuste ao ecossistema:

| Stack | Ajuste |
|---|---|
| Flask | Fábrica `create_app()`, um `Blueprint` por domínio, `errorhandler` central. Conexão por requisição em `g`, fechada no `teardown_appcontext` |
| Express | Fábrica `createApp(deps)`, um `Router` por domínio, middleware de erro com 4 argumentos registrado por último |
| Django | Mantenha apps, `urls.py` e `views.py`. A regra vai para models ou services |
| Spring | `@RestController`, `@Service`, `@Repository`, `@ControllerAdvice` e injeção por construtor |
| Laravel e Rails | Siga as pastas do framework. A regra complexa vai para services |
| Go | Pacotes por domínio, interfaces no lado que consome e erro tratado num middleware |

## Regras de decisão

1. **Projeto sem camadas:** crie a estrutura completa, dividida por domínio.
2. **Projeto parcial:** mantenha nomes e pastas que já funcionam. Se `routes/` existe, não crie `views/` ao lado: crie `controllers/` e deixe só o roteamento em `routes/`.
3. **Comando de execução:** o documentado continua valendo. Se o entry point mudar de lugar, mantenha um arquivo curto no caminho antigo ou ajuste o script.
4. **Scripts auxiliares** (carga inicial, migração) continuam funcionando com a estrutura nova.
5. **Nomes:** siga o idioma e o estilo do projeto.
6. **Tamanho certo:** não crie interface com uma implementação só, classe base sem necessidade nem pasta para um arquivo vazio.

## Conferência final

- [ ] Nenhum SQL ou chamada de ORM em rotas ou controllers
- [ ] Nenhum objeto HTTP em models ou services
- [ ] Nenhum segredo no código, nem como valor padrão
- [ ] Um único tratador de erros, que registra o detalhe no log e devolve uma mensagem segura
- [ ] Entry point só monta e inicia
- [ ] Cada entidade em seu arquivo
- [ ] Nenhum import circular
