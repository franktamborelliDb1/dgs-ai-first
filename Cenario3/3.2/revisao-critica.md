# Dev — Exercício 3.2: Revisão crítica de código gerado por IA (módulo de feedback)

> **Papel:** Desenvolvedor · **Ferramentas:** Claude (chat) + GitHub Copilot
> **Contexto:** módulo `feedback-handler.ts` gerado pelo Copilot (cenário, achado "um desenvolvedor gerou com o Copilot um módulo de feedback que ignorou regras do AGENTS.md"). Local correto no repositório (Anexo C): `src/functions/feedback/handler.ts`.
> **AGENTS.md (resumo dado no exercício):** TypeScript strict mode; Zod para validação de input; pino para logging (nunca `console.log`); nunca logar dados pessoais (e-mail, nome); imports estáticos no topo (nunca `require` dinâmico).

---

## 1. Minha revisão (antes de usar o Claude)

Lendo o código linha a linha, antes de qualquer ferramenta de IA:

| # | Linha | Problema | Classificação |
|---|-------|----------|----------------|
| P1 | `const body = await request.json() as any;` | `as any` sem nenhuma validação — qualquer JSON, mesmo vazio ou com tipos errados, passa direto para `feedback`. O AGENTS.md exige Zod para validação de input; aqui não há validação alguma. | Violação do AGENTS.md |
| P2 | `console.log('Feedback recebido:', JSON.stringify(feedback));` | `console.log` em vez de pino. Além disso, o objeto logado **inclui `attendantEmail`** — um dado pessoal indo para o log. | Violação do AGENTS.md **+** problema de segurança/privacidade |
| P3 | `const { CosmosClient } = require('@azure/cosmos');` | `require` dinâmico dentro da função, em módulo ESM. Além de violar a regra de imports estáticos, mistura CJS com um projeto `"type": "module"` — risco de falha em runtime (o mesmo tipo de problema já visto na QE-01 do cenário 2, F1, com imports ESM sem extensão). | Violação do AGENTS.md **+** bug potencial |
| P4 | ausência de `try/catch` em `container.items.create(feedback)` | Se o Cosmos falhar (rede, throttling, credencial expirada), a exceção sobe sem tratamento e o Function host provavelmente devolve 500 genérico sem log estruturado do motivo. | Bug potencial |
| P5 | `body.rating` sem faixa validada | Nada impede `rating: 999` ou `rating: -3` ou `rating: "ótimo"` de ir para o banco, já que não há schema. (Consequência direta de P1, mas vale registrar como problema de dados separado.) | Bug potencial |

## 2. Segunda revisão (Claude)

Pedido ao Claude: "revise este módulo contra o AGENTS.md do projeto, sem ver minha lista prévia."

O Claude identificou os mesmos P1–P3 (`as any`/falta de Zod, `console.log` + e-mail no log, `require` dinâmico) e adicionou:

- **P4 confirmado**, com uma observação que eu não tinha detalhado: como não há `try/catch`, o erro do Cosmos não é apenas "sem log" — ele também não distingue, para quem chama a API, uma falha de validação (400, culpa do cliente) de uma falha de infraestrutura (502/500, culpa do serviço). Hoje tudo que passa da validação (inexistente) sempre retorna 200, mesmo que a escrita no Cosmos falhe silenciosamente antes da linha `return`.
- **P6 (novo):** o `queryId` também não é validado — um `queryId` vazio ou ausente é aceito e persistido, o que quebra a rastreabilidade do feedback até a pergunta original (não dá para cruzar depois com a resposta que gerou o feedback).
- **P7 (novo, observação):** `comment` sem limite de tamanho — texto livre do atendente sem cap pode ser vetor de custo/abuso (payload grande no Cosmos) e, mais relevante para o AGENTS.md, texto livre pode conter dados pessoais **de terceiros** digitados pelo atendente (ex.: nome de cliente) — não é o mesmo risco do e-mail do atendente, mas é uma superfície aberta pela ausência de qualquer schema.

## 3. Comparação

| Achado | Eu | Claude |
|---|---|---|
| `as any` sem Zod (P1) | ✅ | ✅ |
| `console.log` + e-mail logado (P2) | ✅ | ✅ |
| `require` dinâmico (P3) | ✅ | ✅ |
| Falta `try/catch` no Cosmos (P4) | ✅ (superficial) | ✅ (mais preciso: liga ao problema de status HTTP incorreto) |
| `rating` sem faixa (P5) | ✅ | Não citado separadamente (ficou implícito em "falta de Zod") |
| `queryId` vazio aceito (P6) | ❌ — não notei | ✅ |
| `comment` sem limite (P7) | ❌ — não notei | ✅ |

**Honestidade sobre a comparação:** os 3 problemas "âncora" do exercício (violação de AGENTS.md mais óbvias — `as any`, `console.log`, `require`) eu peguei sozinho, sem dificuldade — são os mais visíveis por serem citados quase literalmente no AGENTS.md. O Claude foi melhor em dois pontos onde eu fui superficial: (a) ligar a falta de `try/catch` a uma consequência concreta (status HTTP errado), em vez de só "falta tratamento de erro"; e (b) achar P6/P7, que exigem pensar no *dado* que passa pelo campo, não só na sintaxe do código — eu tinha lido o código função por função, não pensei em "o que entra em cada campo se ninguém validar". Não vou inflar minha lista original para parecer que peguei tudo: P6 e P7 são méritos genuínos da segunda revisão.

---

## 4. Código reescrito

Reescrito com apoio do Copilot, corrigindo P1–P7, em [`implementacao/handler.ts`](implementacao/handler.ts). Resumo das correções:

| Problema | Correção aplicada |
|---|---|
| P1 — `as any` sem Zod | `feedbackRequestSchema` (Zod, `.strict()`) valida `queryId`, `rating` (1–5, inteiro), `comment` (opcional, até 2000 chars), `attendantEmail` (formato de e-mail). `body: unknown` + `safeParse`, sem `any`. |
| P2 — `console.log` + e-mail no log | `logger` (pino) no lugar de `console.log`. O log de sucesso inclui só `requestId`, `queryId`, `rating` — **nunca** `attendantEmail` nem `comment` (comentário explícito no código apontando a regra do AGENTS.md, seguindo a convenção do `typescript-conventions.md` para exceções/decisões sensíveis). |
| P3 — `require` dinâmico | `import { CosmosClient } from "@azure/cosmos"` no topo do arquivo, junto dos demais imports estáticos. |
| P4 — sem tratamento de erro no Cosmos | `try/catch` dedicado em torno de `container.items.create`, retornando 502 com log de erro (sem vazar `attendantEmail`/`comment` no log de erro). |
| P5/P6 — `rating`/`queryId` sem validação | Cobertos pelo mesmo schema Zod (`rating` com faixa 1–5, `queryId` com `min(1)`). |
| P7 — `comment` sem limite | `max(2000)` no schema. Não resolve o risco de dado pessoal de terceiros dentro do texto livre — isso é um risco de **produto/processo** (o que o atendente digita), não algo que validação de schema resolve; fica registrado como risco residual, não como bug deste módulo. |

**Nota sobre `attendantEmail` no banco:** o AGENTS.md diz "nunca logar dados pessoais" — não "nunca armazenar". `attendantEmail` continua sendo persistido no Cosmos (é o dado que atribui o feedback ao atendente, necessário para o produto), só não aparece em nenhum log. Essa distinção entre *log* e *storage* está documentada no comentário do código para não ser "corrigida" por engano numa futura revisão.

---

## Entregáveis
| Artefato | Local |
|---|---|
| Minha revisão | §1 |
| Revisão do Claude | §2 |
| Comparação | §3 |
| Código reescrito | [`implementacao/handler.ts`](implementacao/handler.ts) |
