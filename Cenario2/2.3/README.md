# Estratégia de Skills — NovaTech Assistant (Dev Ex. 2.3)

> Skills são artefatos `.md` que encapsulam **como gerar** tipos específicos de output. Os agentes (Copilot, Claude Code) leem a skill relevante antes de gerar código/artefato, garantindo consistência com os padrões do projeto.
>
> **Hierarquia:** `Foundation` (convenções globais) → `Domain` (padrões por camada) → `Artifact` (receitas de geração completas). Uma skill de nível superior **declara as dependências** (skills que devem ser lidas antes), de modo que Artifact ⊃ Domain ⊃ Foundation.

## Princípio de uso

Cada skill começa com um cabeçalho padronizado e **machine-readable**:

```md
---
name: <slug>
level: foundation | domain | artifact
description: <frase-ativação — quando um agente deve aplicar esta skill>
creates: <papel responsável por escrever/manter>
consumes: <papéis + agentes que leem a skill>
depends_on: [<slugs de skills pré-requisito>]
maturity: draft | review | stable
---
```
Seções obrigatórias do corpo: **Contexto** (quando usar) · **Regras prescritivas** · **Exemplos DO/DON'T (com código real)** · **Anti-padrões**.

---

## Árvore de skills

A árvore abaixo é a canônica do projeto (ver Anexo C). Foi derivada da lista de artefatos produzidos repetidamente: endpoints RAG (Azure Functions), testes de integração, componentes React do painel, documentação técnica e specs SDD.

```
skills/
├── foundation/          (convenções globais — base de TODO o resto)
│   ├── typescript-conventions   ← skill-base (a mais importante)
│   ├── error-handling
│   └── project-structure
├── domain/              (padrões por camada)
│   ├── azure-functions-endpoint
│   ├── azure-ai-search-integration
│   ├── react-components
│   └── testing-patterns
└── artifact/            (receitas de geração completas)
    ├── create-rag-endpoint
    ├── create-integration-test
    └── create-react-card
```

---

## Mapeamento: criação, consumo e frequência

| Skill | Nível | Frase-ativação (description) | Cria (papel) | Consome (papel + agente) | Freq. |
|-------|-------|------------------------------|--------------|--------------------------|-------|
| **typescript-conventions** | Foundation | "ao escrever ou revisar qualquer `.ts`/`.tsx` do projeto" | Tech Lead | Todos os devs, Tech Lead, QA · Copilot, Claude Code | ⬤⬤⬤ Altíssima |
| **error-handling** | Foundation | "ao tratar erros, fazer retry de chamadas externas, ou logar" | Tech Lead (c/ Dev Sênior) | Devs · Copilot, Claude Code | ⬤⬤⬤ Alta |
| **project-structure** | Foundation | "ao criar arquivos/pastas, módulos, exports ou ler env/config" | Tech Lead | Devs · Copilot, Claude Code | ⬤⬤ Média-alta |
| **azure-functions-endpoint** | Domain | "ao criar/alterar um HTTP trigger de Azure Functions v4" | Tech Lead | Devs · Copilot | ⬤⬤⬤ Alta |
| **azure-ai-search-integration** | Domain | "ao consultar o índice ou gerar embeddings (retrieval)" | Dev Sênior | Devs · Copilot | ⬤⬤ Média |
| **react-components** | Domain | "ao criar componentes do painel web (cards, formulários)" | Dev (front) **+ Product Specialist** (Claude Design → padrões visuais) | Devs front · Copilot | ⬤⬤ Média |
| **testing-patterns** | Domain | "ao escrever qualquer teste (Vitest, mocks, fixtures)" | **QA** | Devs, QA · Copilot, Claude Cowork | ⬤⬤⬤ Alta |
| **create-rag-endpoint** | Artifact | "ao criar um endpoint novo que faz RAG (search → prompt → completion)" | Tech Lead + Dev Sênior | Devs · Copilot | ⬤⬤ Média (vários no projeto) |
| **create-integration-test** | Artifact | "ao gerar a suíte de integração de um endpoint" | **QA** | Devs, QA · Copilot, Claude Cowork | ⬤⬤⬤ Alta |
| **create-react-card** | Artifact | "ao gerar um card de resposta/feedback do painel" | Dev (front) + Product Specialist | Devs front · Copilot | ⬤⬤ Média |

**Visão de time (não é só dev):**
- **QA** é dono das skills de teste (`testing-patterns`, `create-integration-test`) — quem define o padrão de qualidade escreve a skill que os agentes seguem.
- **Product Specialist** co-cria `react-components`/`create-react-card` (via Claude Design, garantindo coerência visual com os mockups) e é dono das specs de produto.
- **Tech Lead** é dono das Foundation e da arquitetura de endpoints — as decisões duráveis das ADRs viram regras prescritivas aqui.
- **Devs** consomem quase tudo e criam as skills de integração técnica (search) e front.

---

## Skills recomendadas (gap da lista de artefatos → fora da árvore semeada)

A lista de artefatos repetidos inclui dois itens **ainda sem skill** na árvore canônica. Proposta (a aprovar pelo Tech Lead/DM):

| Skill proposta | Nível | Cobre o artefato | Cria | Consome |
|----------------|-------|------------------|------|---------|
| `create-module-doc` | Artifact | "documentação técnica de endpoints (README de módulo + ADR)" | Tech Lead | Devs · Copilot, Claude Code |
| `create-spec` (template SDD) | Artifact | "specs de produto no formato requirements/plan/tasks" | Product Specialist + Delivery Manager | PS, TL, Dev · Claude, Claude Cowork |

Marcadas como **proposta** para não divergir da estrutura fixada no Anexo C sem aprovação.

---

## Skill-base

`foundation/typescript-conventions` é a skill que **todas as outras herdam** (`depends_on`): qualquer exemplo de código em Domain/Artifact deve respeitá-la. Por isso foi a primeira a ser escrita por completo — ver [`foundation/typescript-conventions.md`](foundation/typescript-conventions.md).
