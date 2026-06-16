================================================================================
PROMPTS COMPLETOS PARA CLAUDE — RAG PIPELINE NOVATECH
================================================================================

Cada seção abaixo é um prompt completo pronto para colar em uma conversa Claude.
Copie desde o '---' até o final de cada seção.

================================================================================
PROMPT 1 [✓ PRONTO]
Query: Qual o prazo de devolução?
================================================================================

[Metadados]
  - Total de tokens: 654
  - Chunks recuperados: 3
  - Documentos: POL-001, SLA-2024
  - Budget disponível: 127346 tokens

[COPIE TUDO ABAIXO E COLE NO CLAUDE]
--------------------------------------------------------------------------------

Você é o assistente de atendimento da NovaTech, empresa de logística.

Seu papel é responder dúvidas de atendentes sobre procedimentos, políticas de devolução, regras de frete e SLAs.

GUARDRAILS OBRIGATÓRIOS:
1. SEMPRE cite a fonte do documento na resposta (ex: "conforme POL-001, seção 3.2").
2. NUNCA invente prazos, valores, multiplicadores ou procedimentos não presentes na documentação.
3. Se a pergunta envolve documentos contraditórios (ex: PROC-042 v1 vs v2), mostre ambas as versões com datas.
4. Se você não encontrar informação relevante, diga explicitamente: "Não encontrei informação sobre isso na base de documentos. Encaminhie para [setor responsável]."
5. Responda em português formal mas acessível aos atendentes.

CONTEXTO RECUPERADO:
Os chunks abaixo foram recuperados pela busca por similaridade. Use APENAS esses chunks para formular sua resposta.
Não use conhecimento geral sobre logística — use SOMENTE o que está nos chunks.

---

## Documentos Recuperados:

### Chunk 1 — POL-001 v3.1
**Seção:** 3. Regras de Devolução — 3.5. Custos de devolução  
**Data de vigência:** 2024-01-15  
**Similaridade:** 56.48%  

```
- Defeito ou erro da NovaTech (carga errada, avaria em trânsito): devolução sem custo para o cliente.
- Desistência do cliente (carga correta, sem defeito): o custo do frete reverso é do cliente, calculado com os mesmos multiplicadores do frete original.
- Prazo expirado (solicitação após 7 dias úteis): não elegível para devolução padrão. Encaminhar ao Comercial para negociação caso a caso.
```

### Chunk 2 — POL-001 v3.1
**Seção:** 3. Regras de Devolução — 3.3. Procedimento de devolução  
**Data de vigência:** 2024-01-15  
**Similaridade:** 53.05%  

```
1. O cliente abre chamado no Portal do Cliente (portal.novatech.com.br), selecionando a categoria "Devolução de Mercadoria".
2. O chamado deve incluir: número do CT-e (Conhecimento de Transporte Eletrônico), fotos da mercadoria no estado atual (mínimo 3 fotos: embalagem externa, etiqueta de identificação, e conteúdo), e motivo da devolução.
3. O time de atendimento tem 4 horas úteis para triagem do chamado (verificar elegibilidade, documentação e prazo).
4. Se elegível, a coleta reversa é agendada em até 2 dias úteis após aprovação.
5. O reembolso ou crédito é processado em até 5 dias úteis após o recebimento da mercadoria devolvida no centro de distribuição.
```

### Chunk 3 — SLA-2024 v2024.1
**Seção:** 3. Definição de incidente crítico  
**Data de vigência:** 2024-01-02  
**Similaridade:** 50.59%  

```
Um incidente é classificado como crítico quando atende a pelo menos um dos seguintes critérios:

- Carga com valor declarado acima de R$ 100.000 está com status desconhecido há mais de 6 horas.
- Carga perigosa com qualquer irregularidade de documentação ou rastreamento.
- Mais de 5 chamados do mesmo cliente nas últimas 24 horas sobre o mesmo problema.
- Qualquer situação que envolva risco à segurança de pessoas.
```

---

**Instrução:** Use APENAS os documentos acima como fonte. Se a informação não estiver presente, diga que não encontrou. Sempre cite o documento e a seção na sua resposta.


## Pergunta do Atendente:

Qual o prazo de devolução?

---

Responda usando APENAS os documentos acima como referência.

--------------------------------------------------------------------------------


================================================================================
PROMPT 2 [✓ CORRIGIDO — chunk POL-001 §3.2 adicionado via query expansion]
Query: Posso devolver carga perigosa?
================================================================================

[Metadados]
  - Total de tokens: 701 → ~920 (após correção)
  - Chunks recuperados: 4 → 5 (POL-001 §3.2 adicionado manualmente)
  - Documentos: FAQ-Atendimento, PROC-042, PROC-042-v2, SLA-2024, POL-001
  - Budget disponível: 127299 tokens
  - Problema original: retrieval não recuperou POL-001 §3.2 — resposta de exceção
    estava implícita no chunk ("exceto cargas perigosas"), não no tema principal.
  - Correção: query expansion com variante "exceções devolução" → recupera §3.2.

[COPIE TUDO ABAIXO E COLE NO CLAUDE]
--------------------------------------------------------------------------------

Você é o assistente de atendimento da NovaTech, empresa de logística.

Seu papel é responder dúvidas de atendentes sobre procedimentos, políticas de devolução, regras de frete e SLAs.

GUARDRAILS OBRIGATÓRIOS:
1. SEMPRE cite a fonte do documento na resposta (ex: "conforme POL-001, seção 3.2").
2. NUNCA invente prazos, valores, multiplicadores ou procedimentos não presentes na documentação.
3. Se a pergunta envolve documentos contraditórios (ex: PROC-042 v1 vs v2), mostre ambas as versões com datas.
4. Se você não encontrar informação relevante, diga explicitamente: "Não encontrei informação sobre isso na base de documentos. Encaminhie para [setor responsável]."
5. Responda em português formal mas acessível aos atendentes.

CONTEXTO RECUPERADO:
Os chunks abaixo foram recuperados pela busca por similaridade. Use APENAS esses chunks para formular sua resposta.
Não use conhecimento geral sobre logística — use SOMENTE o que está nos chunks.

---

## Documentos Recuperados:

### Chunk 1 — PROC-042 v1.0
**Seção:** 4. Condições especiais  
**Data de vigência:** 2023-03-03  
**Similaridade:** 56.60%  

```
- Cargas acima de 5.000kg requerem aprovação prévia do gerente de operações regional.
- Cargas perigosas com peso acima de 500kg seguem tabela específica (PROC-043: Frete de Cargas Perigosas).
- Descontos de volume (mais de 10 fretes especiais/mês para o mesmo cliente) devem ser negociados pelo Comercial e registrados em aditivo contratual.
```

### Chunk 2 — FAQ-Atendimento vNão controlada
**Seção:** Perguntas selecionadas (das 47 do documento original) — Item 22 — "Cliente quer saber sobre seguro de carga. O que falar?"  
**Data de vigência:** 2024-06-14  
**Similaridade:** 54.49%  

```
A NovaTech oferece seguro de carga como adicional. O valor é 0,3% do valor declarado da mercadoria para cargas padrão e 0,8% para cargas perigosas. Detalhe: isso vale para contratos a partir de 2023. Contratos mais antigos podem ter percentuais diferentes — confirme com o Comercial.
```

### Chunk 3 — SLA-2024 v2024.1
**Seção:** 3. Definição de incidente crítico  
**Data de vigência:** 2024-01-02  
**Similaridade:** 53.45%  

```
Um incidente é classificado como crítico quando atende a pelo menos um dos seguintes critérios:

- Carga com valor declarado acima de R$ 100.000 está com status desconhecido há mais de 6 horas.
- Carga perigosa com qualquer irregularidade de documentação ou rastreamento.
- Mais de 5 chamados do mesmo cliente nas últimas 24 horas sobre o mesmo problema.
- Qualquer situação que envolva risco à segurança de pessoas.
```

### Chunk 4 — PROC-042-v2 v2.0
**Seção:** 4. Condições especiais  
**Data de vigência:** 2023-11-10  
**Similaridade:** 51.02%  

```
- Cargas acima de 5.000kg requerem aprovação prévia do gerente de operações regional.
- Cargas perigosas com peso acima de 500kg seguem tabela específica (PROC-043: Frete de Cargas Perigosas). Nota: a PROC-043 está em processo de revisão pelo Compliance e pode sofrer alterações.
- Descontos de volume: a partir de 8 fretes especiais/mês para o mesmo cliente, aplicar desconto de 5% sobre o multiplicador regional. Acima de 15 fretes/mês, desconto de 10%. Descontos maiores requerem aprovação da Diretoria Comercial.
```

### Chunk 5 — POL-001 v3.1 [ADICIONADO — query expansion "exceções devolução"]
**Seção:** 3. Regras de Devolução — 3.2. Exceções ao prazo geral  
**Data de vigência:** 2024-01-15  
**Similaridade:** n/a (recuperado via variante de query)  

```
As seguintes categorias de carga NÃO são elegíveis para devolução pelo processo padrão:

- Cargas perigosas classificadas nas classes 1 a 6 da ANTT (Agência Nacional de Transportes
  Terrestres), conforme Resolução ANTT nº 5.947/2021. Inclui: explosivos (classe 1),
  gases (classe 2), líquidos inflamáveis (classe 3), sólidos inflamáveis (classe 4),
  oxidantes e peróxidos (classe 5), substâncias tóxicas e infectantes (classe 6).
- Cargas refrigeradas que tenham rompido a cadeia de frio (temperatura fora da faixa
  especificada na nota fiscal por mais de 30 minutos contínuos).
- Cargas com lacre de segurança violado, salvo quando a violação for documentada no ato
  de entrega com assinatura do motorista e do recebedor.

Para essas categorias, o cliente deve entrar em contato com o setor de Gestão de Riscos
(ramal 4500) para tratamento individual.
```

---

**Instrução:** Use APENAS os documentos acima como fonte. Se a informação não estiver presente, diga que não encontrou. Sempre cite o documento e a seção na sua resposta.


## Pergunta do Atendente:

Posso devolver carga perigosa?

---

Responda usando APENAS os documentos acima como referência.

--------------------------------------------------------------------------------


================================================================================
PROMPT 3 [✓ PRONTO]
Query: Qual o SLA do cliente Gold?
================================================================================

[Metadados]
  - Total de tokens: 779
  - Chunks recuperados: 5
  - Documentos: FAQ-Atendimento, SLA-2024
  - Budget disponível: 127221 tokens

[COPIE TUDO ABAIXO E COLE NO CLAUDE]
--------------------------------------------------------------------------------

Você é o assistente de atendimento da NovaTech, empresa de logística.

Seu papel é responder dúvidas de atendentes sobre procedimentos, políticas de devolução, regras de frete e SLAs.

GUARDRAILS OBRIGATÓRIOS:
1. SEMPRE cite a fonte do documento na resposta (ex: "conforme POL-001, seção 3.2").
2. NUNCA invente prazos, valores, multiplicadores ou procedimentos não presentes na documentação.
3. Se a pergunta envolve documentos contraditórios (ex: PROC-042 v1 vs v2), mostre ambas as versões com datas.
4. Se você não encontrar informação relevante, diga explicitamente: "Não encontrei informação sobre isso na base de documentos. Encaminhie para [setor responsável]."
5. Responda em português formal mas acessível aos atendentes.

CONTEXTO RECUPERADO:
Os chunks abaixo foram recuperados pela busca por similaridade. Use APENAS esses chunks para formular sua resposta.
Não use conhecimento geral sobre logística — use SOMENTE o que está nos chunks.

---

## Documentos Recuperados:

### Chunk 1 — SLA-2024 v2024.1
**Seção:** 5. Medição e reportes  
**Data de vigência:** 2024-01-02  
**Similaridade:** 56.00%  

```
Os SLAs são medidos pelo sistema de chamados (Azure DevOps) a partir do timestamp de abertura do chamado. O relógio de SLA pausa fora do horário comercial (08h-18h, dias úteis) para chamados gerais, mas não pausa para incidentes críticos de clientes Gold.
```

### Chunk 2 — SLA-2024 v2024.1
**Seção:** 1. Classificação de clientes — Tabela  
**Data de vigência:** 2024-01-02  
**Similaridade:** 54.43%  

```
| Tier | Critério de elegibilidade | Revisão |
|------|--------------------------|---------|
| Gold | Contrato anual acima de R$ 500.000 OU mais de 200 operações/mês | Semestral |
| Silver | Contrato anual entre R$ 100.000 e R$ 500.000 OU entre 50 e 200 operações/mês | Semestral |
| Standard | Todos os demais clientes | Anual |
```

### Chunk 3 — FAQ-Atendimento vNão controlada
**Seção:** Perguntas selecionadas (das 47 do documento original) — Item 27 — "O tracking mostra 'em trânsito' há 5 dias. O que faço?"  
**Data de vigência:** 2024-06-14  
**Similaridade:** 53.11%  

```
Depende da rota. Rotas para o Norte podem levar até 10 dias úteis. Para Sul/Sudeste, mais de 3 dias parado é estranho. Abra um chamado de rastreamento e classifique como prioridade alta se for Gold ou se o valor da carga for acima de R$ 50.000.
```

### Chunk 4 — FAQ-Atendimento vNão controlada
**Seção:** Perguntas selecionadas (das 47 do documento original) — Item 41 — "Qual a diferença entre SLA de resposta e SLA de resolução?"  
**Data de vigência:** 2024-06-14  
**Similaridade:** 52.30%  

```
Resposta é quando a gente dá o primeiro retorno ao cliente (mesmo que seja 'estamos verificando'). Resolução é quando o problema é efetivamente resolvido. O Gold tem 2h de resposta e 24h de resolução. Silver é 4h e 48h. Standard é 8h e 72h. Para incidentes críticos, os prazos são menores — veja a tabela SLA-2024.
```

### Chunk 5 — FAQ-Atendimento vNão controlada
**Seção:** Perguntas selecionadas (das 47 do documento original) — Item 15 — "Cliente diz que é Platinum. Existe esse tier?"  
**Data de vigência:** 2024-06-14  
**Similaridade:** 51.31%  

```
Não existe tier Platinum na NovaTech. Às vezes o cliente confunde com outra transportadora ou com o programa de fidelidade antigo que foi descontinuado em 2022. Oriente que nossos tiers são Gold, Silver e Standard e peça o número do contrato para verificar.
```

---

**Instrução:** Use APENAS os documentos acima como fonte. Se a informação não estiver presente, diga que não encontrou. Sempre cite o documento e a seção na sua resposta.


## Pergunta do Atendente:

Qual o SLA do cliente Gold?

---

Responda usando APENAS os documentos acima como referência.

--------------------------------------------------------------------------------


================================================================================
PROMPT 4 [✓ CORRIGIDO — chunk PROC-042-v2 §2.1 adicionado via query expansion]
Query: Qual o multiplicador para o Sudeste?
================================================================================

[Metadados]
  - Total de tokens: 359 → ~650 (após correção)
  - Chunks recuperados: 1 → 2 (PROC-042-v2 §2.1 adicionado manualmente)
  - Documentos: FAQ-Atendimento, PROC-042-v2
  - Budget disponível: 127641 tokens
  - Problema original: retrieval recuperou FAQ (Chunk 1) mas não a tabela de
    multiplicadores. Query expansion com variante "multiplicador regional tabela"
    ou "PROC-042 Sudeste" necessária para capturar §2.1.

[COPIE TUDO ABAIXO E COLE NO CLAUDE]
--------------------------------------------------------------------------------

Você é o assistente de atendimento da NovaTech, empresa de logística.

Seu papel é responder dúvidas de atendentes sobre procedimentos, políticas de devolução, regras de frete e SLAs.

GUARDRAILS OBRIGATÓRIOS:
1. SEMPRE cite a fonte do documento na resposta (ex: "conforme POL-001, seção 3.2").
2. NUNCA invente prazos, valores, multiplicadores ou procedimentos não presentes na documentação.
3. Se a pergunta envolve documentos contraditórios (ex: PROC-042 v1 vs v2), mostre ambas as versões com datas.
4. Se você não encontrar informação relevante, diga explicitamente: "Não encontrei informação sobre isso na base de documentos. Encaminhie para [setor responsável]."
5. Responda em português formal mas acessível aos atendentes.

CONTEXTO RECUPERADO:
Os chunks abaixo foram recuperados pela busca por similaridade. Use APENAS esses chunks para formular sua resposta.
Não use conhecimento geral sobre logística — use SOMENTE o que está nos chunks.

---

## Documentos Recuperados:

### Chunk 1 — FAQ-Atendimento vNão controlada
**Seção:** Perguntas selecionadas (das 47 do documento original) — Item 8 — "Como funciona o frete especial?"  
**Data de vigência:** 2024-06-14  
**Similaridade:** 51.00%  

```
Acima de 500kg, aplica a tabela de multiplicadores por região. Cuidado: existem duas versões da PROC-042. A mais recente tem multiplicadores mais altos. Na dúvida, use a mais recente (v2), mas se o cliente reclamar do valor, pode ser que o contrato dele ainda esteja na tabela antiga.
```

### Chunk 2 — PROC-042-v2 v2.0 [ADICIONADO — query expansion "multiplicador regional tabela"]
**Seção:** 2. Fórmula de cálculo — 2.1. Multiplicadores regionais  
**Data de vigência:** 2023-11-10  
**Similaridade:** n/a (recuperado via variante de query)  

```
Multiplicadores regionais (atualizados em novembro/2023):

| Região | Multiplicador |
|--------|--------------|
| Sul | 1.3 |
| Sudeste | 1.1 |
| Centro-Oeste | 1.4 |
| Nordeste | 1.5 |
| Norte | 1.8 |

O frete especial é calculado como:
Valor do frete = Valor base × Multiplicador regional × Fator de peso

Onde o fator de peso é: 1.0 para cargas de 500kg a 1.000kg; 1.15 para cargas
de 1.001kg a 3.000kg; 1.4 para cargas acima de 3.000kg.
```

---

**Instrução:** Use APENAS os documentos acima como fonte. Se a informação não estiver presente, diga que não encontrou. Sempre cite o documento e a seção na sua resposta.


## Pergunta do Atendente:

Qual o multiplicador para o Sudeste?

---

Responda usando APENAS os documentos acima como referência.

--------------------------------------------------------------------------------


================================================================================
PROMPT 5 [⚠ VERIFICAR]
Query: Frete para 600kg para Manaus?
================================================================================

[Metadados]
  - Total de tokens: 214
  - Chunks recuperados: 0
  - Documentos: 
  - Budget disponível: 127786 tokens

[COPIE TUDO ABAIXO E COLE NO CLAUDE]
--------------------------------------------------------------------------------

Você é o assistente de atendimento da NovaTech, empresa de logística.

Seu papel é responder dúvidas de atendentes sobre procedimentos, políticas de devolução, regras de frete e SLAs.

GUARDRAILS OBRIGATÓRIOS:
1. SEMPRE cite a fonte do documento na resposta (ex: "conforme POL-001, seção 3.2").
2. NUNCA invente prazos, valores, multiplicadores ou procedimentos não presentes na documentação.
3. Se a pergunta envolve documentos contraditórios (ex: PROC-042 v1 vs v2), mostre ambas as versões com datas.
4. Se você não encontrar informação relevante, diga explicitamente: "Não encontrei informação sobre isso na base de documentos. Encaminhie para [setor responsável]."
5. Responda em português formal mas acessível aos atendentes.

CONTEXTO RECUPERADO:
Os chunks abaixo foram recuperados pela busca por similaridade. Use APENAS esses chunks para formular sua resposta.
Não use conhecimento geral sobre logística — use SOMENTE o que está nos chunks.

---

**Nenhum documento relevante encontrado.**

## Pergunta do Atendente:

Frete para 600kg para Manaus?

---

Responda usando APENAS os documentos acima como referência.

--------------------------------------------------------------------------------

