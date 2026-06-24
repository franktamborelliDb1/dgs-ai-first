"""
Configurações do pipeline de RAG para a NovaTech
"""

# Modelos e embeddings
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"  # Open-source, gratuito
EMBEDDING_DIMENSION = 384

# Estratégia de chunking
CHUNK_OVERLAP_TOKENS = 75  # Overlap fixo em tokens (não percentual)
MAX_TOKENS_PER_CHUNK = 512  # Máximo, mas respeitamos as fronteiras de seção
MIN_TOKENS_PER_CHUNK = 50   # Mínimo para não criar chunks muito pequenos

# ChromaDB
VECTOR_DB_PATH = "./chroma_db"
COLLECTION_NAME = "novatech_docs"

# Retrieval
TOP_K_CHUNKS = 5  # Número de chunks a recuperar (guardar alguns para context budget)
SIMILARITY_THRESHOLD = 0.5  # Score mínimo de similaridade (guardrail determinístico)

# System prompt (estático)
SYSTEM_PROMPT = """Você é o assistente de atendimento da NovaTech, empresa de logística.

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

---"""

# Guardrails para validation
MUST_HAVE_SOURCE = True  # Toda resposta deve citar fonte
NO_INVENTAR = True       # Nunca inventar dados numéricos
SHOW_CONTRADICTIONS = True  # Se houver versões diferentes, mostrar ambas
