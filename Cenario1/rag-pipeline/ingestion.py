"""
Módulo de ingestão: lê documentos e cria chunks.
"""

import os
from typing import List, Dict
from chunker import Chunk, ChunkingStrategy
from config import CHUNK_OVERLAP_TOKENS, MAX_TOKENS_PER_CHUNK, MIN_TOKENS_PER_CHUNK

class DocumentMetadata:
    """Metadados de cada documento."""
    
    DOCUMENTS = {
        "POL-001": {
            "name": "POL-001 — Política de Devolução de Mercadorias",
            "version": "3.1",
            "date_of_validity": "2024-01-15",
            "description": "Define regras para devolução de mercadorias em até 7 dias."
        },
        "PROC-042": {
            "name": "PROC-042 — Procedimento de Cálculo de Frete Especial (v1)",
            "version": "1.0",
            "date_of_validity": "2023-03-03",
            "description": "Fórmula de cálculo de frete para cargas > 500kg (versão original)."
        },
        "PROC-042-v2": {
            "name": "PROC-042-v2 — Procedimento de Cálculo de Frete Especial (Revisado)",
            "version": "2.0",
            "date_of_validity": "2023-11-10",
            "description": "Fórmula de cálculo de frete para cargas > 500kg (versão revisada com multiplicadores atualizados)."
        },
        "SLA-2024": {
            "name": "SLA-2024 — Tabela de SLA por Tipo de Cliente",
            "version": "2024.1",
            "date_of_validity": "2024-01-02",
            "description": "Prazos de resposta e resolução por tier de cliente (Gold, Silver, Standard)."
        },
        "FAQ-Atendimento": {
            "name": "FAQ-Atendimento — Perguntas Frequentes do Time de Suporte",
            "version": "Não controlada",
            "date_of_validity": "2024-06-14",
            "description": "Respostas práticas do time de atendimento (documento informal, não validado oficialmente)."
        }
    }


class DocumentIngestion:
    """Gerencia ingestão de documentos e criação de chunks."""
    
    def __init__(self, docs_dir: str = "./docs"):
        self.docs_dir = docs_dir
        self.chunking_strategy = ChunkingStrategy(
            overlap_tokens=CHUNK_OVERLAP_TOKENS,
            max_chunk_tokens=MAX_TOKENS_PER_CHUNK,
            min_chunk_tokens=MIN_TOKENS_PER_CHUNK
        )
    
    def ingest_all_documents(self) -> List[Chunk]:
        """Ingere todos os 5 documentos da NovaTech e retorna chunks."""
        all_chunks = []
        
        for doc_id, metadata in DocumentMetadata.DOCUMENTS.items():
            print(f"Ingestando {doc_id}...")
            chunks = self.ingest_document(doc_id, metadata)
            all_chunks.extend(chunks)
            print(f"  ✓ {len(chunks)} chunks criados")
        
        print(f"\nTotal: {len(all_chunks)} chunks")
        return all_chunks
    
    def ingest_document(self, doc_id: str, metadata: Dict) -> List[Chunk]:
        """
        Ingere um documento individual.
        
        Args:
            doc_id: ID do documento (ex: "POL-001")
            metadata: Dicionário com version, date_of_validity, etc.
        
        Returns:
            Lista de chunks
        """
        # Tenta ler o arquivo do diretório ./docs
        # Esperado: ./docs/POL-001.md ou similar
        file_path = os.path.join(self.docs_dir, f"{doc_id}.md")
        
        if not os.path.exists(file_path):
            # Fallback: tenta com nomes alternativos
            alt_paths = [
                os.path.join(self.docs_dir, f"{doc_id.replace('-', '-')}.md"),
                os.path.join(self.docs_dir, f"{doc_id}-politica-devolucao.md"),
                os.path.join(self.docs_dir, f"{doc_id}-frete-especial-v1.md"),
                os.path.join(self.docs_dir, f"{doc_id}-frete-especial-revisado.md"),
                os.path.join(self.docs_dir, f"{doc_id}-tabela-sla-clientes.md"),
                os.path.join(self.docs_dir, f"{doc_id}-atendimento.md"),
            ]
            for alt_path in alt_paths:
                if os.path.exists(alt_path):
                    file_path = alt_path
                    break
        
        if not os.path.exists(file_path):
            print(f"  ⚠ Arquivo não encontrado: {file_path}")
            return []
        
        # Lê o arquivo
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Chunifica usando a estratégia
        chunks = self.chunking_strategy.chunk_document(
            content=content,
            doc_id=doc_id,
            version=metadata["version"],
            date_of_validity=metadata["date_of_validity"]
        )
        
        return chunks
    
    def ingest_from_content(self, 
                           doc_id: str, 
                           content: str, 
                           version: str, 
                           date_of_validity: str) -> List[Chunk]:
        """Ingere um documento a partir de conteúdo em memória (útil para testes)."""
        return self.chunking_strategy.chunk_document(
            content=content,
            doc_id=doc_id,
            version=version,
            date_of_validity=date_of_validity
        )


if __name__ == "__main__":
    # Teste: ler os documentos e exibir estatísticas
    ingestion = DocumentIngestion()
    chunks = ingestion.ingest_all_documents()
    
    print("\n=== Estatísticas de Chunks ===")
    by_doc = {}
    for chunk in chunks:
        if chunk.doc_id not in by_doc:
            by_doc[chunk.doc_id] = []
        by_doc[chunk.doc_id].append(chunk)
    
    for doc_id in sorted(by_doc.keys()):
        doc_chunks = by_doc[doc_id]
        total_tokens = sum(c.token_count for c in doc_chunks)
        print(f"{doc_id:20} {len(doc_chunks):3} chunks  |  {total_tokens:6} tokens")
