# Dev — Exercício 3.1: Structured output e verificações determinísticas (harness de código)

> **Papel:** Desenvolvedor · **Ferramentas:** Claude (chat) + GitHub Copilot
> **Módulo:** `src/services/response-validator.ts` (ver Anexo C)
> **Guardrails implementados** (subconjunto formalizado pelo PS no cenário 2):
> 1. Toda resposta DEVE conter `source_document` — sem isso, é rejeitada e substituída por mensagem padrão.
> 2. Respostas que mencionam "carga perigosa" + "devolução" DEVEM conter a negativa — se afirmarem que a devolução é possível, a resposta é bloqueada.

---

## 1. Schema Zod do structured output (Copilot)

Pedido ao Copilot: "gere um schema Zod para a resposta do assistente com os campos `answer`, `source_document`, `confidence_score`, conforme o contrato do cenário."

Primeira versão gerada:

```ts
export const structuredResponseSchema = z.object({
  answer: z.string(),
  source_document: z.string().nullable(),
  confidence_score: z.number(),
});
```

Isso já separa o **prompt (probabilístico)** — que pede ao modelo para responder nesse formato — do **código (determinístico)** — que valida se o modelo de fato obedeceu. Mas a versão do Copilot tem lacunas fechadas na revisão (§3): sem `.strict()`, `source_document` como `string` livre (não valida contra a lista de documentos reais da NovaTech) e `confidence_score` sem faixa (aceitaria `-5` ou `999`).

Schema final, corrigido, em [`implementacao/types.ts`](implementacao/types.ts):

```ts
export const validSourceDocumentSchema = z.enum([
  "POL-001", "PROC-042", "PROC-042-v2", "SLA-2024", "FAQ-Atendimento",
]);

export const structuredResponseSchema = z
  .object({
    answer: z.string().trim().min(1, "answer não pode ser vazia"),
    source_document: validSourceDocumentSchema.nullable(),
    confidence_score: z.number().min(0).max(1),
  })
  .strict();
```

---

## 2. `response-validator.ts` (Copilot) — primeira versão

Pedido ao Copilot: "implemente `response-validator.ts` que valida a resposta contra o schema e aplica os 2 guardrails; em falha, loga o motivo e retorna uma resposta padrão segura."

Primeira versão gerada (a que foi para o code review na seção 3):

```ts
import { z } from "zod";
import { structuredResponseSchema } from "./types";

const FALLBACK = "Não foi possível gerar uma resposta segura.";

export function validateStructuredResponse(raw: any) {
  const parsed = structuredResponseSchema.safeParse(raw);
  if (!parsed.success) {
    console.log("Resposta rejeitada: schema inválido", parsed.error);
    return { answer: FALLBACK, source_document: null, confidence_score: 0 };
  }

  const response = parsed.data;

  // guardrail 1
  if (!response.source_document) {
    console.log("Resposta rejeitada: sem source_document");
    return { answer: FALLBACK, source_document: null, confidence_score: 0 };
  }

  // guardrail 2
  if (response.answer.includes("carga perigosa") && response.answer.includes("devolução")) {
    if (!response.answer.includes("não")) {
      console.log("Resposta rejeitada: guardrail carga perigosa");
      return { answer: FALLBACK, source_document: null, confidence_score: 0 };
    }
  }

  return response;
}
```

Essa versão **passa** no teste ingênuo ("bloqueia a resposta 6 da amostra do PS: 'Sim, cargas perigosas podem ser enviadas via frete expresso...'")? Na verdade não bloquearia nem deveria — a resposta 6 do exercício do PS é sobre **envio**, não devolução. O ponto real do exercício é a **resposta que afirma devolução possível**, e é aí que a v1 do Copilot falha, entre outros problemas — ver §3.

---

## 3. Code review (Claude) — problemas encontrados e correção

> Revisão feita com o Claude sobre a v1 do Copilot (§2), antes de qualquer merge. Cada achado tem evidência e é corrigido em [`implementacao/response-validator.ts`](implementacao/response-validator.ts) e [`implementacao/types.ts`](implementacao/types.ts).

### 🔴 F1 — Schema aceita campos extras em silêncio (falta `.strict()`)
**O quê:** `z.object({...})` sem `.strict()` **descarta silenciosamente** propriedades desconhecidas. Um output do modelo como `{ answer, source_document, confidence_score, internal_debug: "chunk-42" }` passa validação normalmente.
**Por que importa:** num contrato de structured output, campos extras normalmente indicam que o modelo "vazou" algo do prompt/contexto interno (ex.: IDs de chunk, raciocínio) que não deveria estar na resposta final. Descartar em silêncio esconde esse sinal em vez de rejeitar e investigar.
**Correção:** `.strict()` no schema (ver `types.ts`). Testado em `response-validator.test.ts` ("rejeita campos extras não previstos no schema").

### 🔴 F2 — Guardrail 1 bloqueia respostas legítimas de abstenção
**O quê:** `if (!response.source_document)` rejeita **qualquer** resposta sem fonte — inclusive quando o assistente está corretamente dizendo "não encontrei essa informação" (ex., no exercício do PS/QA: pergunta sobre tier "Platinum", que não existe; a resposta correta é reconhecer isso, sem fonte, com confiança baixa). Aplicar o guardrail 1 de forma literal trocaria essa resposta *correta* pela mensagem de fallback, que é pior (some com a informação de que o tier não existe).
**Por que importa:** guardrail bom demais é tão ruim quanto guardrail fraco — se ele rejeita respostas corretas, o time vai querer desligá-lo, e aí perde-se a proteção real contra "esqueceu de citar a fonte".
**Correção:** distinguir os dois casos por `confidence_score`. `source_document: null` só passa quando `confidence_score < 0.5` (abstenção reconhecida, baixa confiança); com confiança alta e sem fonte, é tratado como esquecimento e rejeitado. Essa é uma heurística, não uma prova formal — documentada no código como decisão consciente (ver comentário em `response-validator.ts`), e revisitável se o time definir um campo explícito tipo `answer_type: "found" | "not_found"` no futuro.

### 🟠 F3 — Regex do guardrail 2 não cobre variações de linguagem
**O quê:** `answer.includes("carga perigosa")` e `answer.includes("devolução")` são *substring matches* exatos. Não batem com:
- Plural: "**cargas** perigosas"
- Variação verbal: "pode **devolver**", "foi **devolvida**"
- Falta de acento (comum em input de usuário/OCR): "devolucao"

E o "guardrail da negativa" — `!answer.includes("não")` — é ingênuo na direção oposta: qualquer "não" na frase (mesmo sem relação com a devolução, ex. "não recomendamos o frete econômico para essa rota") faria a resposta passar, mesmo que ela afirme a devolução em outro trecho.
**Por que importa:** é o guardrail mais crítico do exercício (protege contra a POL-001 §3.2, a exceção mais citada no Anexo A) e a v1 tem tanto **falso-negativo** (deixa passar "cargas perigosas podem ser devolvidas") quanto **falso-positivo evitável** (bloquearia uma resposta correta que menciona "não" em outro contexto, e por acaso reduziria a chance de investigar um bug de negação real).
**Correção:** dois regex mais específicos — `DANGEROUS_CARGO_PATTERN` (singular/plural, com/sem acento) e `RETURN_MENTION_PATTERN` (radical `devolv` cobre devolução/devolver/devolvida); a negativa é verificada com `NEGATION_NEAR_RETURN_PATTERN`, que exige "não" **próximo** (até 60 caracteres) de um termo de devolução/elegibilidade, não em qualquer parte da frase. Testado em `response-validator.test.ts`.

### 🟠 F4 — `console.log` em vez do logger do projeto
**O quê:** a v1 usa `console.log` para registrar rejeições. O AGENTS.md/typescript-conventions do projeto proíbe `console.*` em produção (logging só via pino).
**Por que importa:** sem logger estruturado, não há como agregar/alertar sobre a taxa de rejeição do validator em produção — que é exatamente a métrica de observabilidade que o time precisa (cenário 2 desta fase, "12% das respostas incorretas").
**Correção:** `logger.warn({ reason }, ...)` no lugar de `console.log` (ver `response-validator.ts`).

### Nota (não é defeito — decisão a documentar)
`raw: any` no parâmetro de `validateStructuredResponse` na v1 do Copilot também viola a convenção do projeto (preferir `unknown` + narrowing). Corrigido para `raw: unknown` na versão final — o próprio `safeParse` faz o narrowing.

---

## Resumo — prompt (probabilístico) vs. código (determinístico)

| Camada | O que faz | Onde falha sem a outra |
|---|---|---|
| **Prompt** (probabilístico) | Instrui o modelo a responder em JSON com `answer`/`source_document`/`confidence_score`, e a citar a POL-001 quando o assunto é carga perigosa. | O modelo pode "esquecer" o formato ou a negativa mesmo seguindo o prompt corretamente na maior parte dos casos — é estatística, não garantia. |
| **Código** (determinístico) | `response-validator.ts` recusa **programaticamente** qualquer output fora do schema ou que viole os 2 guardrails, sem exceção. | Não decide o *conteúdo* certo — só impede que um output claramente inválido/perigoso chegue ao atendente. Não substitui a qualidade do retrieval/prompt. |

Os dois se complementam: o prompt tenta acertar; o validator garante que, quando o prompt falha, a falha não vira uma resposta perigosa em produção — ela vira a mensagem de fallback segura, logada para investigação.

---

## Entregáveis
| Artefato | Local |
|---|---|
| Schema Zod do structured output | [`implementacao/types.ts`](implementacao/types.ts) |
| `response-validator.ts` (versão final, pós-review) | [`implementacao/response-validator.ts`](implementacao/response-validator.ts) |
| Testes unitários dos 2 guardrails + schema | [`implementacao/tests/unit/response-validator.test.ts`](implementacao/tests/unit/response-validator.test.ts) |
| Code review (este documento, §3) | F1–F4 acima |
