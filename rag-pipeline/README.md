# RAG Pipeline para NovaTech

Pipeline de Retrieval-Augmented Generation (RAG) com estratégia de chunking por seção semântica e ChromaDB.

## 📋 Arquitetura

```
┌─ Documentos NovaTech (5 arquivos .md)
│  └─ POL-001, PROC-042, PROC-042-v2, SLA-2024, FAQ-Atendimento
│
├─ [Ingestão] DocumentIngestion
│  └─ Lê documentos + cria chunks por seção
│
├─ [Chunking] ChunkingStrategy
│  ├─ Por seção semântica (não fixo de 512 tokens)
│  ├─ Tabelas inteiras = 1 chunk (nunca cortadas)
│  ├─ Overlap fixo de 50-100 tokens
│  └─ Metadados: doc_id, versão, data_de_vigência, seção
│
├─ [Indexação] VectorStore (ChromaDB)
│  ├─ Embeddings: sentence-transformers/all-MiniLM-L6-v2
│  └─ Espaço: cosine similarity
│
├─ [Busca] SemanticSearcher
│  ├─ Top-K retrieval (default: 5 chunks)
│  ├─ Threshold de similaridade (default: 0.5)
│  └─ Guardrail determinístico: "não encontrei"
│
└─ [Prompt] PromptBuilder
   ├─ System prompt (estático)
   ├─ Chunks com citações
   ├─ Pergunta do usuário
   └─ Validação de context budget
```

## 🚀 Quickstart

### 1. Instalação de dependências

```bash
pip install -r requirements.txt
```

### 2. Preparar documentos

Copie os 5 documentos da NovaTech para a pasta `../` (um nível acima de `rag-pipeline/`):

```
../POL-001.md
../PROC-042.md (ou POL-001-politica-devolucao.md)
../PROC-042-v2.md (ou PROC-042-v2-frete-especial-revisado.md)
../SLA-2024.md (ou SLA-2024-tabela-sla-clientes.md)
../FAQ-Atendimento.md (ou FAQ-atendimento.md)
```

### 3. Executar pipeline

```bash
python main.py
```

Isto vai:
1. Ingerir os 5 documentos
2. Criar chunks (~100-150 chunks esperados)
3. Indexar em ChromaDB
4. Executar 5 testes do Anexo B
5. Gerar relatório em `rag_test_report.txt`

## 📊 Estratégia de Chunking

### Princípios

1. **Por seção semântica, não por tokens fixos**
   - Respeita a estrutura semântica dos documentos (títulos, subsecções)
   - Evita cortar tabelas ou listas no meio
   - Mantém chunks autocontidos e citáveis

2. **Tabelas inteiras = 1 chunk**
   - Exemplo: tabela de multiplicadores de frete (PROC-042-v2-B) é 1 chunk completo
   - Nunca corta coluna/linha

3. **Overlap fixo de 50-100 tokens**
   - Não é percentual (10% seria ambíguo em seções pequenas)
   - Evita perda de contexto em fronteiras de chunks
   - Aplicado entre chunks adjacentes

4. **Metadados obrigatórios**
   - `doc_id`: ID do documento (ex: "POL-001")
   - `version`: Versão (ex: "3.1")
   - `date_of_validity`: Data de vigência (essencial para contradições)
   - `section`: Seção (para citação em respostas)
   - `token_count`: Estimativa de tokens (para orçamento de contexto)

### Exemplo de Chunks

Query: "Qual o multiplicador para o Sudeste?"

Chunks recuperados:
1. `[92%] PROC-042-v2 v2.0 — Seção 2.1: Multiplicadores regionais (atualizados)`
   - Texto: "Multiplicadores regionais atualizados (novembro/2023): Sul 1.3, Sudeste 1.1, ..."
   - Data: 2023-11-10

2. `[78%] PROC-042 v1.0 — Seção 2.1: Multiplicadores regionais`
   - Texto: "Multiplicadores regionais: Sul 1.2, Sudeste 1.0, ..."
   - Data: 2023-03-03

→ **Resultado:** O assistente mostra ambas as versões (1.0 vs 1.1) com datas, permitindo ao atendente usar a versão correta.

## 🔍 Busca com Threshold

O pipeline implementa um **guardrail determinístico** de confiança:

```python
if best_similarity_score < SIMILARITY_THRESHOLD (0.5):
    → Retorna "Não encontrei informação relevante"
    → Sugere contatar setor responsável
else:
    → Recupera chunks acima do threshold
    → Monta prompt para Claude
```

Isto evita alucinações (o assistente não tenta inventar respostas para perguntas fora do escopo).

## 📦 Estrutura de Arquivos

```
rag-pipeline/
├── config.py              # Configurações (embeddings, chunking, retrieval)
├── chunker.py             # Estratégia de chunking por seção
├── ingestion.py           # Ingestão de documentos
├── search.py              # VectorStore (ChromaDB) + SemanticSearcher
├── prompt_builder.py      # Montagem de prompts estruturados
├── main.py                # Orquestração + testes
├── requirements.txt       # Dependências
├── README.md              # Este arquivo
├── chroma_db/             # Vector store (criado automaticamente)
├── rag_test_report.txt    # Relatório dos testes
└── rag_test_results.json  # Resultados em JSON
```

## 🧪 Testando com seu Claude

1. Após rodar `python main.py`, o pipeline gera prompts completos.

2. Copie um prompt (ex: de `main.py` output) e cole em uma conversa Claude:

   ```
   [Cole o system prompt + chunks + pergunta]
   ```

3. Claude vai gerar uma resposta fundamentada na documentação.

4. Valide:
   - ✓ A resposta cita a fonte?
   - ✓ Usa apenas informação dos chunks?
   - ✓ Em caso de contradição (PROC-042 v1 vs v2), mostra ambas com datas?

## 📈 Métricas de Performance

Após rodar os testes, verifique:

- **Confiança:** % de queries com score > 0.5
- **Diversidade:** # de documentos distintos recuperados
- **Qualidade de Chunks:** Relevância dos chunks (não devem ser "genéricos")
- **Budget de Contexto:** Total de tokens (deve ser < 50K para caber confortavelmente em Claude)

## ⚙️ Configuração Avançada

Edite `config.py` para ajustar:

```python
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"  # Modelo de embeddings
CHUNK_OVERLAP_TOKENS = 75                                    # Overlap fixo
TOP_K_CHUNKS = 5                                             # Chunks a recuperar
SIMILARITY_THRESHOLD = 0.5                                   # Guardrail de confiança
```

## 🐛 Troubleshooting

### "Arquivo não encontrado"
Verifique se os documentos estão na pasta `../` (um nível acima) e com os nomes corretos.

### "Embeddings lentos"
A primeira execução baixa o modelo (120 MB). Próximas execuções serão mais rápidas (cache local).

### "Poucos chunks recuperados"
Verifique se a query usa termos similares aos documentos. Exemplo:
- ✓ Bom: "Qual o prazo de devolução?"
- ✗ Ruim: "Quanto tempo para devolver?" (termos muito diferentes)

## 📚 Referências

- [ChromaDB Docs](https://docs.trychroma.com/)
- [Sentence Transformers](https://www.sbert.net/)
- [Engenharia de Contexto em RAG](https://ar5iv.labs.arxiv.org/html/2310.10760)

## ✅ Próximos Passos

1. **Integração com API Claude:** Automatizar o envio de prompts para Claude
2. **Feedback Loop:** Coletar feedback de atendentes para melhorar retrieval
3. **Decomposição de Queries:** Para perguntas multi-domínio, decompor em sub-queries
4. **Reranking:** Usar modelo de reranking (cross-encoder) para ordenar chunks
5. **Versionamento:** Gerenciar versões de prompts como código

---

**Autor:** RAG Team  
**Data:** 2026-06-14  
**Versão:** 1.0
