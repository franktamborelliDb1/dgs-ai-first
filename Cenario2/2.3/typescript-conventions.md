---
name: typescript-conventions
level: foundation
description: ao escrever ou revisar qualquer arquivo .ts/.tsx do projeto NovaTech Assistant
creates: Tech Lead
consumes: Devs, Tech Lead, QA · Copilot, Claude Code
depends_on: []
maturity: stable
---

# Foundation: TypeScript Conventions

## Contexto

Skill-base do projeto: **toda** outra skill (Domain e Artifact) herda estas regras nos seus exemplos de código. Aplique sempre que gerar ou revisar `.ts`/`.tsx`. As regras derivam de decisões duráveis já tomadas (ADRs do cenário 1, `tsconfig.json`, `plan.md`): TypeScript **strict**, módulos **ESM** (`"type": "module"`), validação com **Zod**, logging com **pino**, build via `tsc`.

## Regras prescritivas

1. **Strict mode é inegociável.** `tsconfig` tem `"strict": true`. Não use `any`; prefira `unknown` + narrowing. Não use `// @ts-ignore` — se o tipo está errado, corrija o tipo.
2. **Imports relativos ESM levam extensão `.js`.** O projeto é `"type": "module"` e o build é `tsc` puro (sem bundler). O Node resolve ESM **exigindo a extensão**. Escreva `from "./validator.js"`, nunca `from "./validator"`. *(Imports de pacotes — `zod`, `@azure/functions` — não levam extensão.)*
3. **Tipos derivam do schema, não duplicam.** Onde há validação Zod, o tipo TS sai de `z.infer<typeof schema>`. Nunca declare uma `interface` paralela ao schema — elas divergem.
4. **Sem `console.*` em código de produção.** Logging só via o logger (pino) da skill `error-handling`. `console.log` é anti-padrão e é barrado no lint.
5. **`import type` para imports apenas-de-tipo.** Mantém o output limpo e evita ciclos em runtime: `import { app, type HttpRequest } from "@azure/functions"`.
6. **Nomenclatura.** Arquivos e pastas em `kebab-case` (`response-builder.ts`). Tipos/`interface`/classes em `PascalCase`. Variáveis/funções em `camelCase`. Constantes de ambiente em `UPPER_SNAKE_CASE`.
   - **Exceção de domínio:** campos de contrato exigidos por guardrail de produto mantêm o nome literal mesmo que não seja camelCase — ex.: `source_document` no JSON de resposta. Essa exceção é intencional e deve ter comentário apontando o guardrail.
7. **`export` nomeado, não `default`.** Facilita refactor e auto-import consistente do Copilot.
8. **Funções assíncronas retornam tipo explícito.** `Promise<HttpResponseInit>`, não inferido implicitamente em handlers públicos.

## Exemplos DO / DON'T (código real do projeto)

### Import ESM relativo
```ts
// ❌ DON'T — passa no vitest e no `tsc --noEmit`, mas o build quebra em runtime:
//    ERR_MODULE_NOT_FOUND: Cannot find module '.../dist/src/shared/types'
import { queryRequestSchema } from "../../shared/types";

// ✅ DO — extensão .js explícita (resolve no ESM do Node):
import { queryRequestSchema } from "../../shared/types.js";
```

### Tipos a partir de Zod
```ts
// ❌ DON'T — interface paralela ao schema; vão divergir com o tempo:
const queryRequestSchema = z.object({ question: z.string() });
interface QueryRequest { question: string; clientTier?: string }

// ✅ DO — fonte única de verdade:
export const queryRequestSchema = z.object({
  question: z.string().trim().min(1).max(1000),
  clientTier: z.enum(["Gold", "Silver", "Standard"]).optional(),
});
export type QueryRequest = z.infer<typeof queryRequestSchema>;
```

### `unknown` em vez de `any` na fronteira
```ts
// ❌ DON'T:
function validate(input: any) { return schema.parse(input); }

// ✅ DO — input não confiável é `unknown`, validado com safeParse:
export function validateQueryRequest(input: unknown): ValidationResult {
  const parsed = queryRequestSchema.safeParse(input);
  // ...narrowing explícito a partir de parsed.success
}
```

### Logging
```ts
// ❌ DON'T:
console.log("query recebida", question);

// ✅ DO — logger estruturado, sem vazar conteúdo do usuário:
logger.info({ requestId, questionLength: question.length }, "query recebida");
```

## Anti-padrões (o que o Copilot gera de errado sem esta skill)

- **Import sem extensão.** É o default que o Copilot gera (`from "./x"`). Verde nos testes, quebra no `npm run build` + Node. Sempre `.js`.
- **`interface` duplicando um schema Zod.** O Copilot tende a criar os dois; mantenha só o `z.infer`.
- **`any` para "destravar" o tipo** (em `request.json()`, em `catch (e: any)`). Use `unknown` e faça narrowing.
- **`console.log` para debug** deixado no código gerado.
- **`export default`** num módulo com um símbolo só — preferimos nomeado.
- **"Corrigir" snake_case de `source_document`** para camelCase: o Copilot vai querer renomear; é proibido — é contrato de produto.
- **`catch {}` silencioso** que engole o erro — sempre capture (`catch (err)`) e torne observável.

## Dependências
Nenhuma (skill-base). É pré-requisito de: `error-handling`, `project-structure`, e — transitivamente — de todas as skills de Domain e Artifact.
