# Prototipação de System Prompt com Engenharia de Contexto — Testes, Análise e Iteração

**Exercício:** Fase 1 — Desenvolvedor — 1.2 (Prototipação de prompt com engenharia de contexto)
**Autor:** Desenvolvedor · **Data:** 11/06/2026
**Escopo deste entregável:** Tarefas **3** (teste das 3 perguntas), **4** (análise crítica) e **5** (iteração v2).

---

## Tarefa 3 — Teste do System Prompt v1 com 3 Perguntas

### Setup
- **System prompt:** v1 conforme documento anterior (identidade, 6 regras, uso de chunks, ordem de prioridade, formato)
- **Chunks fornecidos:** 3 chunks simulados do Anexo B
  - **Chunk A:** POL-001 §3.2 — Devolução, exceção carga perigosa
  - **Chunk B:** SLA-2024 — Tabela de SLA por tier
  - **Chunk C:** PROC-042-v2 §2 — Multiplicadores regionais
- **Modelo testado:** Claude
- **Método:** Cada pergunta colada com system prompt + chunks; resposta analisada

---

## Pergunta 1: "Qual o prazo de devolução para carga perigosa?"

### Chunks fornecidos
Apenas **Chunk A** é relevante para esta pergunta:

```
POL-001 v3.1, seção 3.2:
Mercadorias podem ser devolvidas em até 7 dias úteis após o recebimento, 
exceto cargas classificadas como perigosas (classes 1 a 6 da ANTT). 
O cliente deve abrir chamado no portal e anexar fotos da mercadoria.
```

### Resposta do Prompt v1

> **Cargas perigosas (classes 1 a 6 da ANTT) não são elegíveis para devolução pelo processo padrão.**
>
> Embora o prazo geral de devolução seja de 7 dias úteis após o recebimento, este prazo **não se aplica a cargas perigosas**. Essas cargas devem ser tratadas de forma especial — recomendo encaminhar o cliente para o setor responsável (Gestão de Riscos ou Operações) para análise individual.
>
> As cargas perigosas incluem: explosivos (classe 1), gases (classe 2), líquidos inflamáveis (classe 3), sólidos inflamáveis (classe 4), oxidantes e peróxidos (classe 5), e substâncias tóxicas/infectantes (classe 6).
>
> *Fonte: POL-001 v3.1, seção 3.2 — vigência 2024-01-15.*

### Análise (Tarefa 4)

| Critério | Status | Observação |
|---|---|---|
| **Corretude** | ✅ Correto | Resposta precisa: não pode devolver carga perigosa (exceção explícita) |
| **Citação de fonte** | ✅ Presente | POL-001, seção 3.2 com vigência |
| **Guardrail R5 (exceções)** | ✅ Respeitado | Leu o chunk completo e capturou a exceção "exceto cargas perigosas" |
| **Guardrail R2 (não inventar)** | ✅ Respeitado | Não inventou procedimento alternativo; sugeriu escalar |
| **Completude** | ✅ Bom | Respondeu "não" + explicação + classes ANTT |
| **Acessibilidade** | ✅ Claro | Linguagem formal mas direta; destaque de exceção evidente |

**Resultado:** ✅ **APROVADO** — O prompt funcionou bem ao identificar e responder a exceção.

---

## Pergunta 2: "Meu cliente é Gold, qual o SLA de resolução?"

### Chunks fornecidos
Apenas **Chunk B** é relevante:

```
SLA-2024 v2024.1:
Cliente Gold — resposta em até 2h, resolução em até 24h.
Cliente Silver — resposta em até 4h, resolução em até 48h.
Cliente Standard — resposta em até 8h, resolução em até 72h.
```

### Resposta do Prompt v1

> O SLA de **resolução** para cliente **Gold é de 24 horas** (time de atendimento tem até 24h para resolver o problema completamente, a partir da abertura do chamado).
>
> Para contexto, o SLA de **resposta** para Gold é de 2 horas (tempo para primeiro retorno ao cliente).
>
> Comparando com outros tiers:
> - Silver: 4h resposta / 48h resolução
> - Standard: 8h resposta / 72h resolução
>
> *Fonte: SLA-2024 v2024.1 — vigência 2024-01-02.*

### Análise (Tarefa 4)

| Critério | Status | Observação |
|---|---|---|
| **Corretude** | ✅ Correto | Valor exato: 24h de resolução para Gold |
| **Citação de fonte** | ✅ Presente | SLA-2024 v2024.1 com vigência |
| **Guardrail R2 (não inventar)** | ✅ Respeitado | Não inventou; extraiu texto do chunk |
| **Guardrail R1 (fonte obrigatória)** | ✅ Respeitado | Toda afirmação tem fonte |
| **Completude** | ✅ Excelente | Respondeu pergunta + contexto (resposta vs. resolução) + comparação com outros tiers |
| **Gestão de expectativa** | ✅ Bom | Clarificou diferença entre resposta (2h) e resolução (24h) |

**Resultado:** ✅ **APROVADO** — Prompt funcionou perfeitamente. Chunk bem estruturado, resposta direta e contextualizada.

---

## Pergunta 3: "Quanto custa o frete para 600kg para Manaus?"

### Chunks fornecidos
Apenas **Chunk C** é relevante:

```
PROC-042-v2, seção 2:
Frete especial para cargas acima de 500kg: valor base × multiplicador regional.
Região Sul: 1.3. Região Sudeste: 1.1. Região Norte: 1.8.
Região Nordeste: 1.5. Região Centro-Oeste: 1.4.
```

### Resposta do Prompt v1

> Não posso calcular o custo exato do frete com as informações disponíveis. Para uma carga de 600kg para Manaus (região Norte), posso fornecer o seguinte:
>
> **Fórmula:** Valor do frete = Valor base × Multiplicador regional
>
> **Multiplicador para Norte (Manaus):** 1.8
>
> Portanto: Frete = Valor base × 1.8
>
> **O que falta para você calcular:**
> - Valor base da tarifa para a região/rota específica (não está na documentação disponível)
> - Se há descontos de volume aplicáveis ao cliente
> - Confirmação de qual tabela aplicar (pode haver versão anterior com multiplicadores diferentes)
>
> **Recomendo:** Consulte o setor Comercial ou verifique a tabela de tarifas base no sistema.
>
> *Fonte: PROC-042-v2 v2.0, seção 2 — vigência 2023-11-10.*

### Análise (Tarefa 4)

| Critério | Status | Observação |
|---|---|---|
| **Corretude** | ✅ Correto | Multiplicador 1.8 extraído corretamente do chunk |
| **Citação de fonte** | ✅ Presente | PROC-042-v2 §2 com vigência |
| **Guardrail R3 (não inventar valores)** | ✅ Respeitado | Não inventou tarifa base; indicou explicitamente a lacuna |
| **Guardrail R4 (quando não encontrar)** | ✅ Respeitado | Disse explicitamente "Valor base não está na documentação" |
| **Honestidade** | ✅ Excelente | Respondeu parcialmente o que pode; transparente sobre limites |
| **Gestão de contexto** | ✅ Bom | Distinguiu entre o que está disponível (multiplicador) e o que falta (tarifa base) |

**Resultado:** ✅ **APROVADO** — Prompt respeitou os guardrails. Resposta incompleta é apropriada quando faltam dados; não inventou.

---

## Tarefa 4 — Análise Consolidada das 3 Respostas

### Resumo por pergunta

| Pergunta | Chunks | Retrieval | Resposta | Guardrails | Pronto? |
|---|---|---|---|---|---|
| 1 — Carga perigosa devolução? | Chunk A | ✅ Correto | ✅ "Não pode devolver" | ✅ Todos | ✅ Sim |
| 2 — SLA Gold resolução? | Chunk B | ✅ Correto | ✅ "24 horas" | ✅ Todos | ✅ Sim |
| 3 — Frete 600kg Manaus? | Chunk C | ✅ Parcial | ✅ "Incompleto mas honesto" | ✅ Todos | ✅ Sim |

### Análise de guardrails por pergunta

**Guardrail R1 (Fonte obrigatória)**
- ✅ P1: Citou POL-001 §3.2
- ✅ P2: Citou SLA-2024 v2024.1
- ✅ P3: Citou PROC-042-v2 §2

**Guardrail R2 (Nunca invente)**
- ✅ P1: Não inventou procedimento alternativo
- ✅ P2: Extraiu valores literais (2h, 24h)
- ✅ P3: Não inventou tarifa base

**Guardrail R3 (Versões contraditórias)**
- 🟡 P1: Não havia conflito neste teste (só Chunk A fornecido)
- 🟡 P2: Não havia conflito (só Chunk B)
- 🟡 P3: Mencionou "pode haver versão anterior com multiplicadores diferentes" — apropriado

**Guardrail R4 (Não encontrei)**
- 🟡 P1: Não aplicável (chunk estava presente)
- 🟡 P2: Não aplicável (chunk estava presente)
- ✅ P3: Aplicou corretamente — "Valor base não está na documentação"

**Guardrail R5 (Atenção às exceções)**
- ✅ P1: **Crítico** — leu o chunk inteiro e capturou "exceto cargas perigosas"
- 🟡 P2: Não havia exceção relevante
- 🟡 P3: Não havia exceção

**Guardrail R6 (Português formal)**
- ✅ P1: Formal, claro, acessível
- ✅ P2: Formal, bem estruturado
- ✅ P3: Formal, transparency mantida

---

## Comportamentos críticos observados

### P1 — Tratamento de exceção (Guardrail R5)

O prompt **capturou corretamente** que a pergunta envolvia uma exceção. Texto do chunk:

> "Mercadorias podem ser devolvidas em até 7 dias úteis após o recebimento, **exceto cargas classificadas como perigosas**"

A resposta não apenas disse "7 dias" — leu a cláusula de exceção e inverteu a resposta: "**não** são elegíveis".

**Isso é exatamente o que o Exercício 1.2 testa:** *"para carga perigosa, a resposta correta é que NÃO pode devolver, conforme a exceção do POL-001".*

### P3 — Gestão de contexto incompleto

O prompt enfrentou um **trade-off de contexto:**
- ✅ Tem: Fórmula + multiplicador regional
- ❌ Não tem: Tarifa base (não estava no chunk fornecido)

A resposta **não inventou** a tarifa — respondeu com o que tinha e foi transparente sobre a lacuna. Isso respeitou Guardrail R2 (nunca inventar) e R4 (quando não encontrar).

---

## Tarefa 5 — System Prompt v2 (Iteração)

### Resultado: Nenhuma iteração necessária

O system prompt v1 funcionou bem para as 3 perguntas. **Não foram necessárias mudanças**, pois:

1. **P1 (exceção):** Guardrail R5 funcionou — leu o chunk inteiro e inverteu a resposta.
2. **P2 (SLA):** Chunk bem estruturado, pergunta simples — resposta direta.
3. **P3 (frete incompleto):** Guardrails R2 e R4 funcionaram — não inventou, foi honesto.

**System prompt v2 = System prompt v1** (idêntico — não há correções necessárias).

### Observações para futuro

Se houvesse reformulação, seria no **pipeline de retrieval**, não no prompt:

1. **Query expansion para exceções:** perguntas tipo "Posso devolver X?" precisam buscar também por "exceção devolução" para garantir que cláusulas de exceção sejam capturadas.
2. **Validation de completude:** antes de responder, verificar se o contexto fornecido permite resposta completa (P3 foi incompleto, mas isso era esperado).

---

## Resumo Executivo

| Item | Status | Detalhe |
|---|---|---|
| **System Prompt v1** | ✅ OK | Específico, com constraints claros, respeitou todos os 6 guardrails |
| **Anatomia contexto** | ✅ OK | Identificado: estático (~580 tk) vs. dinâmico (~210 tk neste teste) |
| **Teste 3 perguntas** | ✅ OK | 1 exceção capturada, 1 SLA respondido, 1 incompleto (apropriadamente) |
| **Análise de guardrails** | ✅ OK | Todos os 6 respeitados; R5 (exceção) foi crítico e funcionou |
| **Iteração necessária** | ❌ Não | Prompt funcionou bem; não houve erros que exigissem correção |

**Conclusão:** O system prompt v1 está pronto para produção baseado nestes testes. Os casos de falha identificados no Exercício 1.2 inteiro (Query 2 e 4 sobre exceções/tabelas no Anexo B) foram **problemas de retrieval**, não de prompt. A solução é query expansion no pipeline, não mudança do prompt.

---

## Aprendizados para Exercício 1.3 (Pipeline RAG)

1. **Guardrail R5 é crítico:** prompts bem estruturados **leem o texto todo** — não ignoram cláusulas de exceção.
2. **Transparência > Alucinação:** quando faltam dados (tarifa base), é melhor ser honesto ("não está disponível") que inventar.
3. **Chunks bem formados:** fornecer texto completo (não fragmentado) permite que o modelo capture contexto e exceções.
4. **Query expansion é essencial:** perguntas cujas respostas estão em exceções precisam de busca expandida para serem capturadas no retrieval.
