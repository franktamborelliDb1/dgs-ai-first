# 🚀 Quickstart — RAG Pipeline NovaTech

Guia passo-a-passo para executar o pipeline de RAG.

## Pré-requisitos

- Python 3.9+
- Dependências instaladas: `pip install -r requirements.txt`

## ⚡ 3 Passos Rápidos

### 1️⃣ Setup dos Documentos

```bash
python setup.py
```

Este script:
- Procura pelos 5 documentos da NovaTech no workspace
- Vincula/copia para o diretório correto (`../`)
- Valida se todos estão presentes

**Esperado:**
```
✓ Todos os documentos estão vinculados!
```

### 2️⃣ Executar o Pipeline

```bash
python main.py
```

Este script:
1. **Ingere** os 5 documentos (lê e parseia)
2. **Chunifica** usando estratégia por seção
3. **Indexa** em ChromaDB (local, sem dependências externas)
4. **Testa** com 5 queries do Anexo B
5. **Gera relatório** em `rag_test_report.txt`

**Esperado:**
```
======================================================================
RAG PIPELINE PARA NOVATECH
======================================================================

[1/3] Ingestão de Documentos
------ ... ------
✓ Total: ~120-150 chunks criados

[2/3] Inicialização do Vector Store (ChromaDB)
------ ... ------
✓ Vector store persistido em ./chroma_db

[3/3] Inicialização do Searcher Semântico
------ ... ------
✓ Pipeline pronto!

======================================================================
EXECUTANDO TESTES COM 5 QUERIES DO ANEXO B
======================================================================

Query 1: Qual o prazo de devolução?
  ✓ Chunks recuperados: 2
  ✓ Confiança: Alta
```

Após rodar, você terá:
- `rag_test_report.txt` — Relatório de testes (legível)
- `rag_test_results.json` — Resultados em JSON
- `chroma_db/` — Vector store indexado

### 3️⃣ Usar com Claude

Após rodar `main.py`, você pode:

1. **Opção A: Manual (Copiar/Colar)**
   - Abra `rag_test_report.txt`
   - Localize um "Prompt Completo para Claude"
   - Copie e cole em uma conversa Claude
   - Claude responderá com base na documentação

2. **Opção B: Integração com API (Próximas versões)**
   - Será adicionado suporte a enviar automaticamente prompts para Claude via API

## 📊 Entendendo os Resultados

### `rag_test_report.txt`

Exemplo:
```
======================================================================
RELATÓRIO DE TESTES — RAG PIPELINE NOVATECH
======================================================================

Total de queries testadas: 5
Queries com confiança alta: 4
Queries prontas para Claude: 4

----------------------------------------------------------------------
DETALHES POR QUERY
----------------------------------------------------------------------

[Query 1] Qual o prazo de devolução?
  Confiança: ✓ Alta
  Chunks: 2
  Documentos: POL-001
  Qualidade: ✓ OK

[Query 2] Posso devolver carga perigosa?
  Confiança: ✓ Alta
  Chunks: 2
  Documentos: FAQ-Atendimento, POL-001
  Qualidade: ✓ OK

...
```

**O que procurar:**
- ✓ Alta confiança (score > 0.5)
- ✓ Múltiplos documentos (quando esperado)
- ✓ Qualidade OK

### `rag_test_results.json`

Estrutura:
```json
[
  {
    "query": "Qual o prazo de devolução?",
    "confident": true,
    "num_chunks": 2,
    "documents": ["POL-001"],
    "ready_for_claude": true
  },
  ...
]
```

## 🔧 Customizações

Edite `config.py` para ajustar:

```python
# Embedding model
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# Chunking strategy
CHUNK_OVERLAP_TOKENS = 75      # Overlap entre chunks
MAX_TOKENS_PER_CHUNK = 512     # Máximo por chunk
MIN_TOKENS_PER_CHUNK = 50      # Mínimo por chunk

# Retrieval
TOP_K_CHUNKS = 5               # Chunks a recuperar
SIMILARITY_THRESHOLD = 0.5     # Confiança mínima
```

## ⚙️ Troubleshooting

### Problema: "Arquivo não encontrado"

**Solução:**
1. Certifique-se de que os 5 documentos estão no diretório `../` (um nível acima de `rag-pipeline/`)
2. Rode `python setup.py` novamente
3. Verifique os nomes:
   ```
   POL-001.md (ou POL-001-politica-devolucao.md)
   PROC-042.md (ou PROC-042-frete-especial-v1.md)
   PROC-042-v2.md (ou PROC-042-v2-frete-especial-revisado.md)
   SLA-2024.md (ou SLA-2024-tabela-sla-clientes.md)
   FAQ-Atendimento.md (ou FAQ-atendimento.md)
   ```

### Problema: "Embedding model download lento"

**Solução:** Isto é normal na primeira execução. O modelo (~120 MB) é baixado e cacheado. Próximas execuções serão instantâneas.

### Problema: "Poucos chunks recuperados"

**Solução:** Verifique se as queries usam termos similares aos documentos:
- ✓ Bom: "Qual o prazo de devolução?"
- ✗ Ruim: "Tempo limite para devolver?"

### Problema: "Todos os chunks são do mesmo documento"

**Solução:** Isto indica que a query é muito específica. Para queries multi-domínio, use termos que atravessam múltiplos documentos:
- ✓ "Devolução de carga perigosa + frete especial"
- ✗ "Seção 3.2 da POL-001"

## 📈 Próximos Passos

1. **Análise de Qualidade**
   - Verifique o `rag_test_report.txt` para problemas
   - Se houver avisos (⚠), ajuste `config.py`

2. **Integração com Claude**
   - Use os prompts gerados para criar assistente no Claude
   - Valide que as respostas citam fontes corretamente

3. **Feedback Loop**
   - Coletar feedback de atendentes reais
   - Ajustar chunking conforme necessário

4. **Deploy**
   - Integrar com Microsoft Teams (Teams bot)
   - Adicionar guardrails adicionais (content filtering, etc.)

## 📚 Documentação Completa

- [README.md](README.md) — Arquitetura e detalhes técnicos
- [config.py](config.py) — Todas as configurações
- [chunker.py](chunker.py) — Estratégia de chunking
- [search.py](search.py) — Busca semântica e ChromaDB
- [prompt_builder.py](prompt_builder.py) — Montagem de prompts

## ✅ Checklist de Validação

Após rodar o pipeline, verifique:

- [ ] Todos os 5 documentos foram ingestados
- [ ] Total de chunks está entre 100-150
- [ ] Todas as 5 queries tiveram confiança "Alta" ou "Média"
- [ ] Não há avisos no relatório
- [ ] Os chunks recuperados citam a fonte correta
- [ ] Em queries com contradições (v1 vs v2), ambas as versões aparecem

## 🎯 Métricas de Sucesso

| Métrica | Esperado | Seu Pipeline |
|---------|----------|-------------|
| Total de chunks | 100-150 | |
| Confiança (queries altas) | > 80% | |
| Documentos por query | 1-3 | |
| Tokens por prompt | < 50K | |
| Tempo de setup | < 5 min | |
| Tempo de indexed | < 2 min | |

---

**Bem-vindo ao RAG Pipeline NovaTech! 🚀**

Dúvidas? Verifique [README.md](README.md) ou a estrutura do código.
