# QE-01 — Revisão crítica do código (Dev Ex. 2.2, Tarefa 3)

> Revisão do código gerado na Tarefa 2 (handler + validator + types), **antes** de um code review real (Gate 3).
> Critério: apontar problemas **reais**, com evidência e correção acionável. Severidade honesta; nada inventado.

Arquivos revisados: `src/functions/query/handler.ts`, `src/functions/query/validator.ts`, `src/shared/types.ts`, testes em `tests/unit/`.

---

## 🔴 F1 (ALTA, comprovada) — O build não roda no Node: imports ESM sem extensão
**O quê:** os testes (`npm test`) e o type-check (`tsc --noEmit`) passam, mas o **artefato de build** (`npm run build` → `tsc -p .`) gera código ESM que o Node **não consegue carregar**.

**Evidência (real):**
- JS emitido em `dist/src/functions/query/validator.js`:
  ```js
  import { queryRequestSchema } from "../../shared/types";   // <-- sem ".js"
  ```
- Carregando esse módulo no Node (`type: module`):
  ```
  RUNTIME FAIL: ERR_MODULE_NOT_FOUND
     Cannot find module '...\dist\src\shared\types' imported from '...\dist\src\functions\query\validator.js'
  ```

**Causa-raiz:** `tsconfig.json` usa `"moduleResolution": "Bundler"` + `"module": "ESNext"` e o `package.json` tem `"type": "module"`, **mas o build é `tsc` puro (sem bundler)**. `Bundler`/`vitest` toleram import sem extensão; o ESM nativo do Node **exige** a extensão. Resultado: verde no CI de teste, quebra ao executar.

**Por que importa:** é um falso-verde. Passaria no Gate 2/code review olhando só os testes e seria pego só no deploy/execução.

**Correção (decisão de Tech Lead — afeta o AGENTS.md):** escolher uma:
1. `"module": "NodeNext"`, `"moduleResolution": "NodeNext"` **e** usar `.js` nos imports relativos (`from "../../shared/types.js"`) — caminho ESM-no-Node correto; ou
2. adicionar um bundler ao `build` (esbuild/tsup) que resolve os imports; ou
3. emitir CommonJS.

**Ressalva honesta:** a config do `tsconfig` é herdada do starter repo (Anexo C). A QE-01 apenas introduziu os primeiros imports relativos de produção que **expõem** o problema — mas ele precisa ser resolvido antes de qualquer endpoint real.

---

## 🟠 F2 (MÉDIA) — `catch {}` engole o erro de parse (sem observabilidade)
**O quê:** no `handler.ts`, o erro de `request.json()` é descartado por completo:
```ts
try { body = await request.json(); }
catch { return { status: 400, jsonBody: { error: "Invalid request body", ... } }; }
```
Qualquer falha vira o mesmo 400 genérico, **sem registrar nada**. O plan exige *structured logging* (pino) e proíbe `console.log` — aqui não há log algum do motivo real da falha.

**Por que é real (não é só "falta a QE-03"):** engolir exceção silenciosamente é anti-padrão independente de logger. Sem ao menos capturar o erro, perde-se diagnóstico de requests malformados em produção.

**Correção:** capturar o erro (`catch (err)`) e emitir log estruturado com correlação (`requestId` de `InvocationContext.invocationId`) quando a QE-03 entrar; até lá, no mínimo preservar o erro para observabilidade. Não vazar a mensagem interna ao cliente (manter o 400 genérico no corpo).

---

## 🟠 F3 (MÉDIA) — Contrato de erro com idioma inconsistente (PT + EN misturados)
**O quê:** o corpo de erro 400 mistura idiomas no mesmo array `details[].message`:
- Top-level: `"Invalid request body"` (EN).
- Mensagens custom (types.ts): `"question não pode ser vazia"` (PT).
- Mensagens default do Zod: `"Expected string, received number"`, `"Invalid enum value. Expected 'Gold' | 'Silver' | 'Standard'..."`, `"Required"` (EN).

Ou seja, o cliente da API recebe um JSON com mensagens ora em PT, ora em EN — dependendo de qual regra falhou.

**Por que importa:** contrato de API instável/inconsistente; quem consome (bot do Teams, painel) não pode confiar no idioma. Também colide com a regra de comunicação do projeto (código/contratos em EN; texto de status em PT) que precisa ser decidida explicitamente para mensagens client-facing.

**Correção:** padronizar o idioma das mensagens client-facing (recomendo EN no contrato técnico, com tradução na camada de UI), sobrescrevendo as mensagens custom para o mesmo idioma — ou usar `errorMap` do Zod para normalizar todas.

---

## 🟡 F4 (MÉDIA-BAIXA) — `app.http()` como side-effect no módulo do handler
**O quê:** `handler.ts` chama `app.http("query", ...)` no topo do módulo. Importar o handler para teste **dispara o registro** da função (daí o warning observado: *"Skipping call to register function 'query' because the @azure/functions package is in test mode"*).

**Por que importa:** acopla a lógica pura (testável) ao registro de runtime; em cenários de import múltiplo pode registrar mais de uma vez. Dificulta testar o handler isolado sem efeitos colaterais.

**Correção:** separar responsabilidades — `queryHandler` puro em um módulo, e o `app.http(...)` num ponto de entrada (`src/functions/query/index.ts` ou um registrador central). É padrão aceito co-locar no v4, mas a separação melhora testabilidade e é barata.

---

## 🟡 F5 (BAIXA) — `z.object` sem `.strict()`: campos desconhecidos são descartados em silêncio
**O quê:** o schema aceita e **descarta silenciosamente** propriedades extras. `{ "question": "x", "role": "admin", "topK": 99 }` valida como sucesso e os extras somem.

**Por que importa:** num contrato de API, ignorar campos inesperados esconde erros do cliente (typo em nome de campo) e mascara tentativas de passar parâmetros não suportados.

**Correção:** avaliar `queryRequestSchema.strict()` para **rejeitar** campos desconhecidos com 400 — decisão de contrato a registrar no requirements.

---

## Notas (NÃO são defeitos — decisões conscientes a documentar)
- **200 retorna `{ status: "ok" }`**, que não é o `QueryResponse`. É **intencional** na QE-01 (o fluxo de RAG é da QE-06). Apenas marcar como contrato provisório para não induzir o consumidor a achar que "funciona".
- **`source_document` em snake_case** diverge do camelCase do resto, mas é **exigência de guardrail de produto** (PS Ex. 2.3). É justificado — precisa apenas de exceção explícita na regra de lint/naming.
- **`authLevel: "function"`** é um default seguro-ish (exige chave), mas a estratégia de auth (chave de função vs. Azure AD/managed identity vs. APIM) não foi decidida em ADR. Não é bug; é uma decisão de segurança a **registrar antes do deploy**, não a deixar implícita no código.

---

## Resumo dos ajustes propostos (prioridade)
| # | Severidade | Ajuste | Bloqueia merge? |
|---|-----------|--------|-----------------|
| F1 | 🔴 Alta | Corrigir resolução de módulos ESM (NodeNext + `.js`, ou bundler no build) | **Sim** |
| F2 | 🟠 Média | Não engolir o erro de parse; logar com `requestId` | Sim |
| F3 | 🟠 Média | Padronizar idioma do contrato de erro | Sim |
| F4 | 🟡 Méd-baixa | Separar `app.http()` do handler puro | Não (recomendado) |
| F5 | 🟡 Baixa | Decidir `.strict()` no schema | Não (decisão de contrato) |

**Conclusão:** o código cumpre os critérios de aceite da QE-01 (200/400, Zod como fonte única, tipos via `z.infer`, testes verdes), **mas F1 é um bloqueador real**: o build atual não executa no Node apesar do CI de teste verde. F1–F3 devem ser resolvidos antes do code review/merge.
