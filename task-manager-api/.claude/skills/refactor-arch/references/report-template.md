# Modelo do relatório de auditoria

Use este formato na Fase 2, sem trocar os títulos.

```markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome do diretório>
Stack:   <linguagem> + <framework e versão>
Files:   <N> analyzed | ~<N> lines of code
Date:    <AAAA-MM-DD>

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

<duas ou três frases: o estado geral e o que resolver primeiro>

## Findings

### 1. [CRITICAL] <nome do anti-pattern> (<código do catálogo, como AP-01, ou "fora do catálogo">)
File: <caminho:linha-linha>, <outro caminho:linha>
Description: <o que está errado, citando nomes reais do código>
Impact: <a consequência concreta para o usuário, o dado ou a manutenção>
Recommendation: <a correção específica para este código>

### 2. [HIGH] ...

## Deprecated APIs
| API em uso | Onde | Situação | Equivalente moderno |
|---|---|---|---|
| <api> | <caminho:linha> | <obsoleta desde qual versão> | <substituto> |

## Proposed Architecture
<árvore da estrutura alvo, com uma linha sobre cada diretório>

## Proposed Behavior Changes
| Endpoint | Hoje | Depois | Finding |
|---|---|---|---|
| <método e caminho> | <comportamento atual> | <comportamento novo> | <número> |

## Pending Decisions
<o que não será mudado na Fase 3 porque quebraria o contrato ou é decisão de negócio, com a recomendação>

================================
Total: <n> findings
================================
```

## Regras de preenchimento

- **Formato:** publique o relatório como Markdown comum, sem envolver tudo num bloco de código.
- **Ordem:** CRITICAL, HIGH, MEDIUM e LOW. Dentro da mesma severidade, o maior impacto vem primeiro. Numere em sequência.
- **Linhas exatas:** `arquivo:10` ou `arquivo:10-25`, com o caminho a partir da raiz do projeto. Várias ocorrências vão todas na linha `File`. Nunca use "vários arquivos" nem "ao longo do código".
- **Um problema por finding.** Junte ocorrências do mesmo problema e separe problemas diferentes que estão na mesma linha.
- **Segredos:** mostre só o começo do valor, como `minh***`. O relatório costuma ir para o repositório.
- **Deprecated APIs:** a seção é obrigatória. Cada item da tabela também aparece como finding. Sem ocorrências, escreva "Nenhuma API obsoleta encontrada" e diga o que foi verificado.
- **Proposed Behavior Changes:** liste tudo o que quem chama a API vai perceber. Sem mudanças, escreva "Nenhuma". Respeite os limites definidos no `SKILL.md`. É por essa tabela que a pessoa decide se aprova.
- **Sem finding artificial.** Não infle a lista. Um item do catálogo que não ocorre fica fora.
