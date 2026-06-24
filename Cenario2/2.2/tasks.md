# Tasks — Query Endpoint

> Autoria: Dev (com apoio do Claude). Derivado de [`plan.md`](plan.md). Insumo de cenário 1: ADR-0002 (context budget), ADR-0003 (vigência).
> Aprovação: Tech Lead (Gate 2 — Tasks → Implement) antes de iniciar a implementação.
>
> **Convenções**
> - **Estimativa:** P (≤ meio dia) · M (≈ 1 dia) · G (> 1 dia, considerar quebrar).
> - **Atômica:** cada task pode ser implementada e testada de forma independente, fechando com seus próprios testes.
> - **Caminhos:** seguem o Anexo C (estrutura do repositório).
> - **Ordem de implementação:** começar por **QE-01** (sem dependências). As demais respeitam o grafo de dependências abaixo.

## Grafo de dependências (resumo)

```
QE-01 (setup + validação de input)  ──► QE-06 (orquestração no handler)
QE-02 (config de ambiente) ─┐
QE-03 (logger pino) ────────┼──► QE-04 (search) ─┐
QE-03 ──────────────────────┴──► QE-07 (completion) ─┤
QE-01 ──► QE-05 (prompt-builder + budget) ──────────┼──► QE-06 ──► QE-08 (response-validator)
QE-05, QE-04 ───────────────────────────────────────┘                 │
QE-06, QE-08 ──────────────────────────────────────────────────────► QE-09 (testes de integração)
```

---

## QE-01 — Setup do endpoint e validação de input *(primeira task)*
**Descrição:** Registrar a Azure Function HTTP v4 `POST /api/query` em `src/functions/query/handler.ts` e implementar a validação de input com Zod em `src/functions/query/validator.ts`. Definir o contrato do request em `src/shared/types.ts` (campo obrigatório `question: string` não-vazia; opcionais `clientTier` ∈ {Gold, Silver, Standard}, `conversationId`). Em input inválido, retornar **400** com corpo de erro estruturado (`{ error, details }`); em input válido, retornar **200** com stub (`{ status: "ok" }`) — a lógica de RAG entra na QE-06.
**Critérios de aceite:**
- `POST /api/query` com `{ "question": "Qual o SLA do cliente Gold?" }` retorna **200**.
- Body sem `question`, com `question: ""` ou `question` não-string retorna **400** com `details` apontando o campo.
- `clientTier` fora do enum retorna **400**; ausência de `clientTier` é aceita.
- O schema Zod é a única fonte de validação (sem `if` manual espalhado); tipos derivam do schema via `z.infer`.
- Teste unitário do validator cobre: válido, faltando `question`, `question` vazia, `clientTier` inválido.
**Dependências:** nenhuma.
**Estimativa:** M.

## QE-02 — Configuração de ambiente (fail-fast)
**Descrição:** Implementar `src/shared/config.ts` carregando e validando variáveis de ambiente com Zod (endpoints/keys de Azure OpenAI e Azure AI Search, nome do índice, deployment do GPT-4o e do modelo de embedding). Falhar no boot com mensagem clara se faltar variável. Nunca logar valores de segredos.
**Critérios de aceite:**
- Importar `config` com env completo expõe um objeto tipado e congelado.
- Faltando qualquer variável obrigatória, o processo falha com erro que **nomeia** a(s) variável(eis) ausente(s), sem imprimir o valor.
- `.env` permanece no `.gitignore`; nenhum segredo é hardcoded.
- Teste cobre env válido e env incompleto.
**Dependências:** nenhuma.
**Estimativa:** P.

## QE-03 — Logger estruturado (pino)
**Descrição:** Implementar `src/shared/logger.ts` com pino (adicionar dependência). Logger estruturado em JSON, com nível por env e `requestId` por invocação. Proibido `console.log` (padrão do plano).
**Critérios de aceite:**
- `logger.info/warn/error` produzem JSON estruturado com timestamp e nível.
- Há helper para criar logger filho com `requestId`.
- Nenhum `console.log` no código de produção (verificável por lint/grep).
- A pergunta do usuário **não** é logada em nível info por padrão (PII/conteúdo); apenas metadados (tamanho, requestId).
**Dependências:** nenhuma.
**Estimativa:** P.

## QE-04 — Serviço de busca: embedding + retrieval top-5
**Descrição:** Implementar `src/services/search.ts`: gerar embedding da pergunta (Azure OpenAI) e buscar os **top-5** chunks no Azure AI Search, retornando `Chunk[]` com metadados, incluindo **vigência** (ADR-0003). Aplicar retry com exponential backoff nas chamadas Azure.
**Critérios de aceite:**
- Dado uma pergunta, retorna no máximo 5 chunks ordenados por score, cada um com `{ id, content, sourceDocument, vigencia, score }`.
- Falha transitória (HTTP 429/5xx) dispara retry com backoff exponencial e limite de tentativas; falha definitiva lança erro tipado (QE-05/errors).
- Cliente Azure é injetável/mockável (sem chamada real em teste).
- Teste de integração usa mock (msw/factory) e cobre: 5 resultados, 0 resultados, erro transitório com retry.
**Dependências:** QE-02, QE-03.
**Estimativa:** G.

## QE-05 — Prompt builder com context budget (ADR-0002)
**Descrição:** Implementar `src/services/prompt-builder.ts`: montar o prompt com system prompt (de `/prompts/system-prompt.md`) + chunks + pergunta, respeitando o budget **~4K tokens system + ~8K chunks**. Selecionar/truncar chunks para caber no budget e, em contradição entre versões, **priorizar a vigente** (ADR-0003), sinalizando a existência de versão anterior.
**Critérios de aceite:**
- O prompt montado nunca excede o budget configurado (system ≤ ~4K, chunks ≤ ~8K), com função de contagem de tokens testável.
- Quando os chunks excedem 8K, mantém os de maior score até o limite e descarta o restante de forma determinística.
- Havendo duas versões do mesmo documento, a vigente entra no prompt e a obsoleta é sinalizada/omitida conforme ADR-0003.
- Teste cobre: dentro do budget, acima do budget (truncamento), e par de chunks contraditórios (v1 vs v2).
**Dependências:** QE-01 (tipos de chunk/contrato).
**Estimativa:** M.

## QE-06 — Completion (GPT-4o) e orquestração no handler
**Descrição:** Implementar `src/services/completion.ts` (chamada ao GPT-4o com retry/backoff) e ligar o fluxo no `handler.ts`: validar (QE-01) → buscar (QE-04) → montar prompt (QE-05) → completar (QE-06) → montar resposta em `src/functions/query/response-builder.ts` com **`source_document` obrigatório** e aviso de baixa confiança quando aplicável.
**Critérios de aceite:**
- `POST /api/query` válido retorna **200** com `{ answer, source_document, confidence }`; `source_document` está **sempre** presente.
- Confiança baixa (poucos/zero chunks relevantes) retorna resposta com flag/aviso, não erro.
- Erros de dependência (search/completion) viram resposta HTTP apropriada (502/503), logada com `requestId`, sem vazar stack ao cliente.
- Teste de integração do happy path e de degradação (completion indisponível).
**Dependências:** QE-04, QE-05.
**Estimativa:** M.

## QE-07 — Harness determinístico de validação de resposta
**Descrição:** Implementar `src/services/response-validator.ts`: validação **determinística** (não-LLM) da resposta antes de devolver — garante `source_document` presente, bloqueia tiers inexistentes (só Gold/Silver/Standard) e marca respostas sem nenhum chunk-base como "não encontrado". Reforça guardrails do Product Specialist no nível de código.
**Critérios de aceite:**
- Resposta sem `source_document` é rejeitada (nunca chega ao cliente).
- Resposta mencionando tier fora do enum é bloqueada/sinalizada.
- Pergunta sem chunks relevantes produz a mensagem padrão de "não encontrado", não um texto inventado.
- Teste cobre os 3 casos acima com fixtures do domínio (Anexo B).
**Dependências:** QE-06.
**Estimativa:** M.

## QE-08 — Testes de integração do endpoint
**Descrição:** Suite de integração em `tests/integration/` usando Vitest + msw para mockar Azure, e fixtures de `tests/fixtures/` (queries, chunks e expected-responses do domínio NovaTech). Cobrir os fluxos ponta a ponta do endpoint.
**Critérios de aceite:**
- Cenários: pergunta com cobertura (ex.: "SLA do cliente Gold" → chunk SLA-2024-B), pergunta sem cobertura (frete < 500kg → "não encontrado"), e contradição de versão (PROC-042 v1 vs v2 → prioriza vigente).
- Nenhum teste faz chamada real a serviço externo (tudo mockado).
- Asserts específicos (conteúdo e `source_document`), nunca apenas `toBeDefined()`.
- Roda em `npm test` (vitest) e passa no CI.
**Dependências:** QE-06, QE-07.
**Estimativa:** M.

---

## Rastreabilidade (task → passo do plano)
| Task | Passo do plan.md / decisão |
|------|----------------------------|
| QE-01 | Passo 1 (recebe POST /api/query) + Zod |
| QE-02 | Technical Decisions (config Azure) |
| QE-03 | Technical Decisions (pino, sem console.log) |
| QE-04 | Passos 2–3 (embedding + top-5) + retry/backoff |
| QE-05 | Passo 4 (prompt + context budget) + ADR-0002/0003 |
| QE-06 | Passo 5 (GPT-4o + source_document) |
| QE-07 | Guardrails de produto (enforcement determinístico) |
| QE-08 | Verification criteria (testes) |

## Fora de escopo desta spec
- Pipeline de ingestão / população do índice (spec `pipeline-ingestao`).
- API de feedback, bot do Teams e painel web (specs próprias).
- Provisionamento de infraestrutura Azure (Bicep — estado narrativo nesta fase).
