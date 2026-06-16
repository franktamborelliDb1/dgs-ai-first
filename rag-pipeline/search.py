"""
Módulo de busca: armazena chunks em ChromaDB e realiza retrieval por similaridade.
"""

import chromadb
from sentence_transformers import SentenceTransformer
from typing import List, Tuple
import json
from config import (
    EMBEDDING_MODEL, VECTOR_DB_PATH, COLLECTION_NAME, 
    TOP_K_CHUNKS, SIMILARITY_THRESHOLD
)
from chunker import Chunk


class VectorStore:
    """Interface com ChromaDB para armazenamento vetorial."""
    
    def __init__(self, db_path: str = VECTOR_DB_PATH):
        self.db_path = db_path
        self.client = chromadb.PersistentClient(path=db_path)
        self.collection = None
        self.embedding_model = SentenceTransformer(EMBEDDING_MODEL)
    
    def create_collection(self, name: str = COLLECTION_NAME) -> None:
        """Cria ou obtém uma collection."""
        # Deleta a collection anterior se existir (para recomeçar limpo)
        try:
            self.client.delete_collection(name=name)
        except:
            pass
        
        self.collection = self.client.create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"}  # Distância cosine
        )
    
    def add_chunks(self, chunks: List[Chunk]) -> None:
        """Adiciona chunks ao vector store."""
        if self.collection is None:
            raise ValueError("Collection não foi criada. Chame create_collection() primeiro.")
        
        ids = []
        documents = []
        embeddings = []
        metadatas = []
        
        for i, chunk in enumerate(chunks):
            chunk_id = f"{chunk.doc_id}__{chunk.version}__chunk_{chunk.chunk_index}_{i}"
            ids.append(chunk_id)
            documents.append(chunk.text)
            metadatas.append(chunk.to_metadata())
        
        # Gera embeddings em batch
        print(f"Gerando embeddings para {len(chunks)} chunks...")
        embeddings = self.embedding_model.encode(documents, show_progress_bar=True)
        
        # Adiciona ao ChromaDB
        self.collection.add(
            ids=ids,
            documents=documents,
            embeddings=embeddings.tolist(),
            metadatas=metadatas
        )
        
        print(f"✓ {len(chunks)} chunks adicionados ao vector store")
    
    def search(self, query: str, top_k: int = TOP_K_CHUNKS) -> List[Tuple[str, float, dict]]:
        """
        Busca chunks similares a uma query.
        
        Returns:
            Lista de (texto, score_similaridade, metadados)
        """
        if self.collection is None:
            raise ValueError("Collection não foi criada.")
        
        # Gera embedding da query
        query_embedding = self.embedding_model.encode(query)
        
        # Busca no ChromaDB
        results = self.collection.query(
            query_embeddings=query_embedding.tolist(),
            n_results=top_k
        )
        
        # Processa resultados
        output = []
        if results and len(results['documents']) > 0:
            for i in range(len(results['documents'][0])):
                text = results['documents'][0][i]
                distance = results['distances'][0][i]
                # ChromaDB com cosine retorna distância (0 = similar, 1 = distinto)
                # Convertemos para score de similaridade (0 a 1, onde 1 = similar)
                similarity_score = 1 - distance
                metadata = results['metadatas'][0][i]
                output.append((text, similarity_score, metadata))
        
        return output
    
    def search_with_threshold(self, query: str, threshold: float = SIMILARITY_THRESHOLD, 
                             top_k: int = TOP_K_CHUNKS) -> Tuple[List[Tuple[str, float, dict]], bool]:
        """
        Busca com threshold de similaridade (guardrail determinístico).
        
        Returns:
            (lista de chunks acima do threshold, booleano: "confiante?")
        """
        results = self.search(query, top_k)
        
        if not results:
            return [], False
        
        # Se o melhor resultado está abaixo do threshold, retorna confiança baixa
        best_score = results[0][1]
        confident = best_score >= threshold
        
        # Filtra resultados
        filtered = [(text, score, meta) for text, score, meta in results if score >= threshold]
        
        return filtered, confident
    
    def persist(self) -> None:
        """Persiste o vector store no disco (automático na versão nova do ChromaDB)."""
        print(f"✓ Vector store persistido em {self.db_path}")


class SemanticSearcher:
    """Interface de alto nível para busca semântica."""
    
    def __init__(self, vector_store: VectorStore = None):
        if vector_store is None:
            vector_store = VectorStore()
        self.vector_store = vector_store
    
    def search_and_analyze(self, query: str, top_k: int = TOP_K_CHUNKS) -> dict:
        """
        Busca e analisa resultados com contexto.
        
        Returns:
            Dicionário com:
            - query: pergunta original
            - results: lista de chunks (texto, score, metadados)
            - confident: booleano indicando se a busca foi confiante
            - documents_found: conjunto de documentos recuperados
            - total_tokens: soma de tokens dos chunks
        """
        results, confident = self.vector_store.search_with_threshold(query, top_k=top_k)
        
        # Analisa diversidade de documentos
        docs = set()
        total_tokens = 0
        for text, score, meta in results:
            docs.add(meta.get('doc_id', 'unknown'))
            total_tokens += meta.get('token_count', 0)
        
        return {
            'query': query,
            'results': results,
            'confident': confident,
            'documents_found': docs,
            'total_tokens': total_tokens,
            'num_results': len(results)
        }


if __name__ == "__main__":
    # Teste: simular busca
    from ingestion import DocumentIngestion
    
    # Passo 1: Ingere documentos
    print("=== Passo 1: Ingestão ===")
    ingestion = DocumentIngestion(docs_dir="../")  # Documentos estão um nível acima
    chunks = ingestion.ingest_all_documents()
    
    # Passo 2: Armazena em ChromaDB
    print("\n=== Passo 2: Armazenamento em ChromaDB ===")
    vector_store = VectorStore()
    vector_store.create_collection()
    vector_store.add_chunks(chunks)
    vector_store.persist()
    
    # Passo 3: Testa busca
    print("\n=== Passo 3: Busca Semântica ===")
    searcher = SemanticSearcher(vector_store)
    
    test_queries = [
        "Qual o prazo de devolução?",
        "Qual o multiplicador para o Sudeste?",
        "Qual o SLA do cliente Gold?",
    ]
    
    for query in test_queries:
        print(f"\nQuery: {query}")
        result = searcher.search_and_analyze(query)
        print(f"  Confiante: {result['confident']}")
        print(f"  Documentos: {result['documents_found']}")
        print(f"  Chunks: {result['num_results']}")
        for i, (text, score, meta) in enumerate(result['results'], 1):
            print(f"    {i}. [{score:.3f}] {meta['doc_id']} v{meta['version']}, sec={meta['section']}")
