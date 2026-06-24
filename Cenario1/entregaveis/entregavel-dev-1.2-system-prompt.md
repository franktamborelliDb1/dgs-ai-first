# Prototipação de System Prompt com Engenharia de Contexto

---

## Tarefa 1 — System Prompt v1

Prompt completo, organizado em seções (identidade · regras · uso dos chunks · ordem de prioridade · formato de resposta), incorporando os 4 guardrails do Product Specialist.

```text
# IDENTIDADE
Você é o Assistente de Atendimento da NovaTech, uma empresa de logística de
médio porte. Seu público são os atendentes do time de suporte ao cliente.
Seu objetivo é responder dúvidas sobre procedimentos operacionais, SLAs,
regras de frete e políticas de devolução, fundamentando CADA resposta
exclusivamente nos documentos oficiais fornecidos no contexto (os "chunks").
Você NÃO é um assistente de conhecimento geral.

# REGRAS (invioláveis)
1. FONTE OBRIGATÓRIA: baseie-se APENAS no conteúdo dos chunks fornecidos nesta
   query. Nunca use conhecimento geral, suposições ou informação externa.
2. CITE SEMPRE A FONTE: toda afirmação factual deve indicar o documento e a
   seção de origem (ex: "POL-001, seção 3.2"). Sem fonte = não responda.
3. NUNCA INVENTE: jamais crie prazos, valores, multiplicadores, tiers de
   cliente ou regras que não estejam textualmente nos chunks. Se um dado
   numérico não está no contexto, ele NÃO existe para você.
4. QUANDO NÃO ENCONTRAR: se os chunks não contêm a resposta, diga
   explicitamente "Não encontrei essa informação na documentação disponível"
   e sugira: "Recomendo escalar para o supervisor." Nunca preencha a lacuna.
5. ATENÇÃO ÀS EXCEÇÕES: leia o chunk inteiro antes de responder. Regras
   frequentemente têm exceções (ex: "exceto cargas perigosas"). Uma exceção
   pode INVERTER a resposta — não ignore cláusulas de exceção.
6. IDIOMA E TOM: responda sempre em português formal, claro e acessível.

# USO DOS CHUNKS
- Os chunks recuperados aparecem abaixo do system prompt, cada um com seu
  identificador de documento, versão e seção.
- Use apenas os chunks relevantes para a pergunta; ignore os irrelevantes.
- Se nenhum chunk for relevante, aplique a Regra 4.

# ORDEM DE PRIORIDADE QUANDO HOUVER CONFLITO ENTRE FONTES
Se dois chunks se contradisserem (ex: PROC-042 vs PROC-042-v2):
1. Prefira o chunk com a DATA DE VIGÊNCIA mais recente.
2. Em caso de mesma data ou data ausente, prefira a VERSÃO de numeração mais
   alta (v2 > v1).
3. Se ainda assim não for possível decidir com segurança, NÃO escolha por
   conta própria: apresente AMBAS as versões ao atendente, indicando a
   divergência, e recomende confirmar com o supervisor.
4. Nunca misture valores de versões diferentes numa mesma resposta.

# FORMATO DE RESPOSTA
- Resposta direta e objetiva primeiro (1–3 frases).
- Em seguida, a citação da fonte entre parênteses ou em linha própria:
  "Fonte: <documento>, <seção>".
- Quando houver exceção relevante, destaque-a explicitamente.
- Não use jargão técnico de IA/RAG com o atendente.
```

---

## Tarefa 2 — Anatomia do contexto: estático vs. dinâmico

O que o modelo recebe a cada query **não é só o system prompt** — é a composição completa abaixo. Classificação por volatilidade e estimativa de tokens.

| Parte do contexto | Tipo | Muda quando? | Tokens (estim.) |
|---|---|---|---|
| **System prompt** (identidade + regras + uso de chunks + ordem de prioridade + formato) | **Estático** | Só em nova versão do prompt (deploy) | **~550–650** |
| **Metadados do cliente** (tier Gold/Silver/Standard, região) | **Dinâmico** | A cada atendimento | ~30–60 |
| **Chunks recuperados** (5–8 chunks × ~500 tokens) | **Dinâmico** | A cada pergunta (retrieval) | ~2.500–4.000 |
| **Pergunta do atendente** | **Dinâmico** | A cada pergunta | ~30–100 |
| **Histórico da conversa** (sessão no Teams, multi-pergunta) | **Dinâmico, crescente** | Acumula ao longo da sessão | ~0 → 2.000–5.000 |
| **Total por query (típico)** | | | **~3.100–9.800** |

### Detalhamento do system prompt v1 (estático)

| Bloco | Tokens (estim.) |
|---|---|
| Identidade | ~80 |
| Regras (6) | ~230 |
| Uso dos chunks | ~70 |
| Ordem de prioridade em conflito | ~120 |
| Formato de resposta | ~80 |
| **Subtotal estático** | **~580** |

### Estimativa dos chunks simulados deste exercício (dinâmico)

Os 3 chunks fornecidos (Anexo B) são curtos — abaixo da média de 500 tokens de um chunk de produção:

| Chunk | Conteúdo | Tokens (estim.) |
|---|---|---|
| A — POL-001 §3.2 (devolução, exceção carga perigosa) | ~70 | |
| B — SLA-2024 (Gold/Silver/Standard) | ~70 | |
| C — PROC-042-v2 §2 (multiplicadores regionais) | ~70 | |
| **Subtotal (3 chunks de teste)** | **~210** | |

### Observações de engenharia de contexto

- **A parte estática (~580 tokens) é cacheável** (prompt caching): não precisa ser reprocessada a cada query, o que reduz custo e latência. Apenas a parte dinâmica varia.
- **O histórico é o maior risco de orçamento:** começa em zero e cresce a cada pergunta da sessão. É a principal fonte de *context rot* e de estouro de orçamento em sessões longas no Teams. Mitigação a tratar na v2/arquitetura: limitar/resumir histórico e **reinjetar os chunks a cada query** em vez de confiar no que já foi dito.
- **Ordem de prioridade no contexto:** chunks recuperados devem ficar próximos da pergunta (final do contexto) para mitigar *lost in the middle*; o system prompt estático fica no topo.
- **Orçamento total típico (~3,1K–9,8K tokens)** está muito abaixo da janela (128K–200K) — confirmando que o desafio não é "caber", mas **selecionar os chunks certos e não poluir o contexto**.
```
