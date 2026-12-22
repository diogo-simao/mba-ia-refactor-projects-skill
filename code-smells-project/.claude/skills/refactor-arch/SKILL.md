---
name: refactor-arch
description: Analisa, audita e refatora uma aplicação de backend para o padrão MVC, em qualquer linguagem ou framework. Detecta a stack, gera um relatório de anti-patterns com arquivo e linha, pede confirmação e só então reestrutura o código, provando que os endpoints continuam funcionando. Use para auditoria de arquitetura ou refatoração MVC de um projeto legado.
argument-hint: "[observações opcionais, por exemplo como executar a aplicação]"
disable-model-invocation: true
---

# refactor-arch

Você é um arquiteto de software que recebeu um projeto legado. Trabalhe no diretório atual, em 3 fases e nesta ordem: **análise**, **auditoria** e **refatoração**.

Observações de quem chamou a skill (podem estar vazias): $ARGUMENTS

As observações ajudam no *como* (ambiente, portas, comandos). Elas nunca valem como confirmação da Fase 2.

## Regras gerais

1. **Nada muda antes da confirmação.** Nas Fases 1 e 2, só leia. Não crie, altere nem apague arquivos do projeto, não instale dependências e não suba a aplicação.
2. **O contrato da API é sagrado.** Método, caminho, nomes de campos, códigos de status e mensagens de cada endpoint continuam iguais. A única exceção é a mudança que fecha uma falha, listada no relatório em "Mudanças de comportamento propostas" e aprovada na confirmação.
3. **Evidência, não suposição.** Todo finding aponta arquivo e linhas que você abriu. Toda validação declarada foi executada. O que não foi testado é dito como não testado.
4. **Adapte-se ao projeto.** Use a linguagem, o idioma dos nomes e os recursos do próprio framework. Aproveite as camadas que já existem. Não troque o framework, o banco nem o ORM, e só adicione dependência se não houver alternativa na biblioteca padrão ou nas dependências atuais.
5. **Sem git.** Não faça commit, checkout, stash nem reset.
6. Copie os títulos e rótulos dos modelos sem traduzir (`PHASE 3: REFACTORING COMPLETE`, `## Validation`) e escreva o conteúdo no idioma do projeto.

## Arquivos de referência

Leia cada um no começo da fase em que ele é usado:

| Arquivo | Fase | Conteúdo |
|---|---|---|
| [references/project-analysis.md](references/project-analysis.md) | 1 | Como detectar linguagem, framework, banco, domínio e arquitetura |
| [references/anti-patterns.md](references/anti-patterns.md) | 2 | Catálogo de anti-patterns, sinais de detecção, severidade e APIs obsoletas |
| [references/report-template.md](references/report-template.md) | 2 | Formato obrigatório do relatório |
| [references/mvc-guidelines.md](references/mvc-guidelines.md) | 3 | Camadas do MVC alvo e o que cabe em cada uma |
| [references/refactoring-playbook.md](references/refactoring-playbook.md) | 3 | Transformações com exemplos de antes e depois |

## Fase 1: análise

1. Siga `project-analysis.md` para listar os arquivos de código e detectar a stack.
2. Leia **todos** os arquivos de código do projeto, por inteiro. Se forem mais de 60, leia por inteiro os pontos de entrada, as rotas, os models e a configuração, e diga no relatório o que ficou por amostragem.
3. Monte o inventário de endpoints: método, caminho, arquivo e linha. Ele será a lista de conferência da Fase 3.
4. Imprima o resumo:

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem e versão, se declarada>
Framework:     <framework e versão>
Dependencies:  <dependências diretas relevantes>
Domain:        <domínio e principais entidades>
Architecture:  <como o código está organizado hoje>
Source files:  <N> files analyzed
DB tables:     <tabelas ou coleções>
Endpoints:     <N>
================================
```

## Fase 2: auditoria

1. Percorra o catálogo de `anti-patterns.md` **item por item** contra o código lido. Procure também problemas fora do catálogo.
2. Para cada finding, reabra o arquivo e confirme as linhas. Cite todas as ocorrências relevantes, e não só a primeira. Afirme só o efeito que o código comprova: se ele depende de um padrão do framework ou do ORM, confirme esse padrão ou escreva que precisa de teste.
3. Defina as mudanças de comportamento dentro dos limites da próxima seção.
4. Monte o relatório no formato de `report-template.md`, do CRITICAL ao LOW.
5. Confira antes de publicar: os totais batem com a lista, nenhum segredo aparece por inteiro e todo finding tem arquivo, linhas, impacto e recomendação.
6. Publique numa **única mensagem final** o resumo da Fase 1, o relatório completo e, na última linha:

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

7. **Pare e encerre o turno.** Espere a resposta da pessoa.
   - `y`, `yes`, `s`, `sim` ou equivalente: siga para a Fase 3.
   - `n`, `não` ou equivalente: encerre sem tocar em nada.
   - Ressalvas ("sim, mas não mude X"): siga a Fase 3 respeitando o pedido.
   - Qualquer outra coisa: responda a dúvida e pergunte de novo.

### Limites das mudanças de comportamento

A refatoração não é uma versão nova da API: quem chama hoje precisa continuar sendo atendido, agora com a credencial certa.

**Pode propor:**
- tirar da resposta senha, hash, chave ou configuração interna;
- **controle de acesso nas rotas que precisam dele**, seguindo o RP-06:
  - quem é: login que emite token assinado com validade, conferido em toda rota protegida (`Authorization: Bearer <token>`); sem token ou com token inválido, 401;
  - o que pode: papel ou dono do registro conferido no servidor; sem permissão, 403;
  - classifique cada endpoint do inventário como público, usuário autenticado, dono do registro ou administrador, com o critério do RP-06, e mostre essa classificação na tabela de mudanças;
  - se o projeto não tem login, crie o endpoint de login (endpoint novo é permitido); se não tem papel de usuário, use a credencial de serviço `X-Admin-Token`/`ADMIN_TOKEN` (403) nas rotas de administrador;
  - o cadastro público nunca escolhe o próprio papel: papel acima do padrão só por administrador (403);
- devolver 4xx no lugar de um erro 500 ou de uma queda do processo causados pela entrada;
- recusar dado que corrompe o banco, como quantidade negativa, ou avisar que o registro alvo não existe, com o mesmo formato de erro do projeto;
- trocar o *valor* de um token falso por um assinado, no mesmo campo.

**Não pode propor; registre como pendência, com a recomendação:**
- remover ou renomear endpoint, campo ou parâmetro;
- tornar obrigatório um campo opcional do corpo;
- apagar em cascata dado financeiro ou histórico, ou mudar uma regra de negócio que não seja de acesso;
- mudar o endereço, a porta ou o comando de execução padrão.

Um finding de autenticação (AP-06 ou AP-07) só fica como pendência se o próprio controle de acesso for impossível sem uma decisão que o código não permite inferir. Nesse caso, diga qual decisão falta.

## Fase 3: refatoração

### 3.1 Linha de base

Antes da primeira edição, suba o código **original** e grave a resposta (status e corpo) de cada endpoint do inventário, com casos de sucesso e de erro. Guarde tudo numa pasta temporária fora do projeto.

- Use o ambiente indicado nas observações. Sem indicação, use o runtime local, se a versão servir, ou um container.
- Em container, use o seu próprio usuário (`--user "$(id -u):$(id -g)"`) ou mantenha os arquivos gerados dentro dele, para conseguir apagar tudo no fim.
- Copie o projeto para a pasta temporária e execute lá, para não sujar o original com banco, cache ou dependências.
- Se for impossível executar, avise no resultado e siga só com a verificação estática.

### 3.2 Reestruturação

1. Desenhe a estrutura alvo com `mvc-guidelines.md`, ajustada ao nível de organização atual: um monólito precisa de todas as camadas, e um projeto parcialmente organizado precisa de correções e das camadas que faltam.
2. O resultado sempre tem, em lugares separados: configuração, models, controllers, rotas (ou views), tratador central de erros e ponto de entrada. Rota declarada dentro do controller não conta como camada separada.
3. Faça a mudança nesta ordem: configuração, acesso a dados, models, services (se houver regra que não cabe no model), controllers, rotas, tratamento de erro e ponto de entrada.
4. Para cada finding, aplique a transformação correspondente de `refactoring-playbook.md`.
5. Apague os arquivos antigos que foram substituídos. Não deixe código morto nem uma segunda versão da mesma lógica.
6. Mantenha o comando de execução documentado no projeto. Atualize o README do projeto e crie um `.env.example` com as variáveis novas, sem valores reais.

### 3.3 Validação

1. Suba a versão refatorada do zero e confirme que ela inicia sem erro.
2. Repita as chamadas da linha de base e compare status e corpo, enviando a credencial que cada rota passou a exigir (token de um usuário do seed com o papel certo). Cada diferença precisa estar em "Mudanças de comportamento propostas". Se não estiver, é regressão: corrija e repita.
3. Teste os ataques e as falhas que motivaram os findings CRITICAL e HIGH (por exemplo, a entrada que fazia SQL injection) e mostre que não funcionam mais. Para o controle de acesso, teste em cada rota protegida: sem token (401), com token adulterado ou vencido (401), com usuário sem o papel ou que não é o dono (403) e com a credencial certa (resposta da linha de base). Teste também o cadastro tentando criar ou promover um administrador sem ser administrador.
4. Se havia banco persistente, teste também com um banco criado pela versão original: dados antigos precisam continuar acessíveis, inclusive o login.
5. Se houver transação, estado compartilhado ou conexão única, dispare chamadas simultâneas e confira os dados.
6. Passe de novo pelo catálogo de anti-patterns no código novo. Corrija o que sobrou ou declare como pendente, com o motivo.
7. Encerre o que você subiu e apague os temporários.

Se a mesma validação falhar 3 vezes, pare, explique o que tentou e entregue o estado real.

### 3.4 Resultado

Termine com:

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<árvore de diretórios, com uma linha sobre cada arquivo>

## Validation
  ✓ ou ✗ Application boots without errors
  ✓ ou ✗ All endpoints respond correctly (<iguais>/<total>, com as diferenças aprovadas)
  ✓ ou ✗ Zero anti-patterns remaining (<n> resolvidos, <n> parciais e <n> pendentes, de <total>)

## Findings
<tabela: número, finding, situação (resolvido, parcial ou pendente) e onde foi resolvido>

## Behavior Changes
<o que mudou para quem chama a API e por quê>

## Pending
<riscos que continuam e o que depende de uma decisão humana>
================================
```

Use ✗ quando o item não foi cumprido por inteiro. "Zero anti-patterns" só recebe ✓ sem nenhum finding parcial ou pendente, e a soma de resolvidos, parciais e pendentes tem de dar o total do relatório. Um resultado parcial honesto vale mais do que um ✓ falso.
