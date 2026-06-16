# Análise de Viabilidade Técnica — Assistente de IA NovaTech

---

## Sumário executivo

O projeto é **tecnicamente viável**, mas o gargalo de qualidade **não está no modelo de LLM — está no pipeline de ingestão de dados**. A heterogeneidade da documentação da NovaTech (PDFs com tabelas de 15+ colunas, escaneados que exigem OCR, wiki com macros e links internos, planilhas com fórmulas interdependentes) é o principal fator de risco para prazo, custo e qualidade.

Três conclusões que orientam a arquitetura:

1. A base estimada está na ordem de **8–12 milhões de tokens** → é impossível colocá-la no contexto; **RAG é obrigatório**.
2. **Context window é recurso a gerenciar, não a maximizar** — recuperar 5–8 chunks bem segmentados supera recuperar dezenas.
3. **Cada tipo de fonte exige extração e chunking diferentes** — não existe pipeline "um tamanho serve para todos".

> **Premissa de modelo:** as estimativas de orçamento de contexto usam como âncora um modelo com janela de 128K tokens (GPT-4o). Para Claude (janela de 200K), o raciocínio "não maximize o contexto" permanece idêntico — apenas o teto absoluto muda.

---

## 1. Desafios por tipo de fonte

| Fonte | Desafio para o RAG | Impacto na resposta | Estratégia de tratamento |
|---|---|---|---|
| **PDFs com tabelas complexas** (frete, 15+ colunas) | Extratores de texto "achatam" a tabela: linhas/colunas viram texto corrido, perdendo a relação célula↔cabeçalho. Um multiplicador regional pode colar na região errada. | **Crítico** — respostas de frete com valor numérico errado, sem o atendente perceber. | Parser estrutural (`unstructured`, Azure Document Intelligence) que preserva a tabela como Markdown/HTML; **um chunk = uma tabela inteira**, nunca cortada no meio. |
| **PDFs escaneados (~15% da base)** | Sem camada de texto. OCR introduz erros (1↔7, O↔0) — fatais em valores de SLA/frete. | **Alto** — dado numérico corrompido vira alucinação ancorada. | OCR com pontuação de confiança (Azure Read API); revisão humana **apenas dos documentos de regra crítica** (ver §6). |
| **Wiki Confluence** (links internos + macros) | Macros customizadas não renderizam em texto; links internos quebram o contexto autocontido do chunk. | **Médio** — chunk incompleto, referência "ver página X" sem o conteúdo de X. | Exportar via API do Confluence (não scraping HTML), resolver macros, anexar título/breadcrumb da página como metadado de cada chunk. |
| **Planilhas com fórmulas interdependentes** | Embeddings capturam o *texto* da célula, não a *lógica* da fórmula; valor pode depender de outra aba. | **Médio/Alto** | Exportar **valores calculados** (não fórmulas) para texto/Markdown; cada linha = registro com cabeçalhos repetidos por chunk. |

---

## 2. Estimativa de tamanho da base (em tokens)

Regra prática: **~0,75 palavras/token** → tokens ≈ palavras ÷ 0,75.

| Fonte | Volume | Otimista | Realista (c/ overhead OCR + tabela + históricos) |
|---|---|---|---|
| 800 PDFs × 10 págs | 8.000 págs | ~5,3 M | **7–9 M** |
| 400 págs wiki (+ revisões) | — | ~0,8 M | **1–2 M** |
| 50 planilhas (valores expandidos) | — | ~0,13 M | **~0,3 M** |
| **Total** | | **~6,3 M** | **≈ 8–12 M tokens** |

> Trabalhar com **faixa**, não número único. O overhead de extração de tabela e OCR pode inflar a contagem em 30–80% (cabeçalhos repetidos por linha, texto verboso). A wiki "viva" pode ter históricos de página que multiplicam o volume indexável.

**Implicação:** base de milhões de tokens confirma que é impossível colocá-la no contexto. A seleção de poucos chunks por query (RAG) é a única abordagem viável.

---

## 3. Orçamento de contexto e custo por query

Âncora: modelo com **janela de 128K tokens**.

| Componente | Tokens |
|---|---|
| Janela total | 128.000 |
| System prompt + instruções + guardrails (estático) | ~2.000 |
| Histórico de conversa (Teams, multi-pergunta — dinâmico, crescente) | ~2.000–5.000 |
| Pergunta do usuário | ~100 |
| **Disponível para chunks** | **~120.000** |

**"Caber" ≠ "usar bem".** Encher 120K de chunks **degrada** a qualidade:

- **Orçamento de atenção:** muito contexto dilui a atenção e mistura fontes.
- **Lost in the middle:** com muitos chunks, o relevante cai no meio e é "esquecido"; início e fim são melhor processados.
- **Custo e latência:** crescem linearmente com o número de chunks recuperados.

**Recomendação:** recuperar **5–8 chunks (~3–4K tokens)**, não o teto teórico. Mais contexto não é melhor resposta.

**Dimensionamento de custo (lacuna do briefing — a detalhar no ADR de modelo do Tech Lead):**
320 chamados/dia × 60% com consulta × ~30 dias ≈ **5.760 queries/mês**. Cada chunk extra recuperado tem seu custo multiplicado por esse volume — por isso a contenção de chunks é também uma decisão financeira, não só de qualidade.

---

## 4. Estratégia de chunking recomendada

**Chunking por seção semântica, com overlap fixo de ~50–100 tokens, respeitando fronteiras estruturais.** Justificativa:

1. **Tipo de pergunta do usuário:** as dúvidas são pontuais e atômicas ("prazo de devolução?", "multiplicador do Sul?"). A resposta vive numa seção/linha específica → chunk por seção mantém a resposta autocontida e citável.
2. **Tabelas nunca cortadas:** chunk fixo de 512 tokens partiria uma tabela de frete no meio → metade dos multiplicadores some. Regra: **tabela inteira = 1 chunk** (ou linha = 1 chunk com cabeçalhos repetidos).
3. **Overlap em tokens absolutos (~50–100), não percentual:** para chunk de tamanho variável (por seção), "10%" é ambíguo e inútil em seções pequenas. Overlap absoluto evita perda de contexto em fronteiras de forma consistente.
4. **Lost in the middle:** recuperando poucos chunks bem segmentados, o relevante fica no topo → menor exposição ao efeito.
5. **Metadados obrigatórios por chunk:** `doc_id`, `versão`, **`data_de_vigência`**, `seção`. Essencial para os documentos contraditórios (PROC-042 vs PROC-042-v2) e para citar a fonte.
6. **Perguntas multi-domínio:** para queries que cruzam SLA + frete + devolução, prever **retrieval com diversidade** (garantir chunks de documentos distintos no top-k, ou decomposição da query) — senão o top-5 satura num só documento.
7. **Threshold de similaridade:** se o melhor chunk fica abaixo de um score mínimo, o pipeline aciona o guardrail "não encontrei" — enforcement **determinístico, fora do prompt**.

---

## 5. Mapa de riscos técnicos (prazo / custo / qualidade)

| # | Risco | Probabilidade | Impacto | Mitigação acionável |
|---|---|---|---|---|
| R1 | Extração de tabelas e escaneados consome mais tempo que o previsto | **Alta** | Prazo — pode estourar o discovery | Provar extração nos docs críticos primeiro (POL/PROC/SLA); parser estrutural + OCR com confiança. |
| R2 | Documentos contraditórios sem data de vigência → respostas misturam versões | **Alta** | Qualidade / confiança | Versionamento explícito com `data_de_vigência` no pipeline; instruir o modelo a priorizar a versão vigente; exibir ambas quando o requisito de produto exigir. |
| R3 | Expectativa "saber tudo" vs. RAG entrega "responder o que está documentado" | Média | Percepção do cliente | Alinhar critérios de sucesso mensuráveis (ex: % de respostas com fonte verificável). |
| R4 | Context rot em sessões longas no Teams | Média | Qualidade | Limitar/resumir histórico por sessão; reinjetar chunks a cada query em vez de confiar no histórico. |
| R5 | Custo por query alto se recuperar muitos chunks | Média | Custo | Limitar top-k a 5–8; medir tokens/mês; decidir modelo no ADR. |
| R6 | Retrieval traz chunk de baixa similaridade e "preenche lacuna" (alucinação) | Média | Qualidade | Threshold de score → aciona "não encontrei"; guardrail determinístico. |

---

## 6. OCR — dimensionamento acionável

Validar manualmente os ~800 documentos é inviável em 3 meses. Estratégia:

- OCR automatizado para toda a base, com **pontuação de confiança por documento**.
- **Revisão humana apenas dos documentos de regra crítica** (POL, PROC, SLA — dezenas, não centenas), priorizados por **frequência de consulta** (os ~60% de chamados que consultam documentação concentram-se em poucos temas: prazos, frete, devolução).
- Documentos de baixa frequência e baixa criticidade ficam indexados com flag de "OCR não revisado".

---

## 7. Três perguntas ao Tech Lead antes de confirmar o cronograma de 3 meses

1. **Fonte de verdade para versões contraditórias:** quem na NovaTech decide que PROC-042-v2 substitui o v1, e essa **data de vigência** existirá como metadado na origem — ou teremos que inferi-la durante a ingestão?
2. **Inventário dos escaneados:** os ~15% de documentos escaneados já estão identificados e classificados por criticidade? Sem isso, a estimativa de esforço de OCR (e o risco em valores) fica imprecisa para o cronograma.
3. **Build vs. Azure AI Search nativo:** dado que a base estima 8–12 M tokens e o cliente já tem Azure, prototipamos open-source (ChromaDB) ou vamos direto ao managed para não retrabalhar a ingestão?

---

## Anexo — Registro do uso do Claude (iteração)

Este documento foi produzido em duas passagens com o Claude, conforme pedido no item 2 da tarefa:

- **Passagem 1 — Geração:** análise inicial cobrindo fontes, estimativa de tokens, orçamento de contexto e chunking.
- **Passagem 2 — Revisão crítica (Claude como revisor):** identificou estimativas otimistas e lacunas. Correções incorporadas nesta versão final:
  - Estimativa de tokens passou de número único (6,3 M) para **faixa realista (8–12 M)** com overhead de OCR/tabela/históricos.
  - Removido o teto teórico de "240 chunks" da recomendação; foco em **5–8 chunks**.
  - Adicionado **dimensionamento de custo** (≈5.760 queries/mês) — lacuna do briefing do Tech Lead.
  - Corrigida a **incoerência do overlap** (de "10%" para **tokens absolutos**, coerente com chunk semântico).
  - Adicionados **perguntas multi-domínio**, **threshold de "não encontrei"** e **OCR acionável** (revisão só dos docs críticos).
