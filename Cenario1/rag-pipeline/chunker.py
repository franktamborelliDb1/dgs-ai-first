"""
Estratégia de chunking por seção semântica com metadados.

Estratégia:
1. Divide por seções e subsecções (não fixo por tokens)
2. Tabelas inteiras = 1 chunk (nunca corta tabela)
3. Overlap fixo de 50-100 tokens (não percentual)
4. Metadados: doc_id, versão, data_de_vigência, seção
5. Lost in the middle: chunks pequenos mas bem segmentados < chunks grandes mistos
"""

import re
from typing import List, Dict, Tuple
from datetime import datetime

class Chunk:
    """Representa um chunk único do pipeline RAG."""
    
    def __init__(self, 
                 text: str, 
                 doc_id: str, 
                 version: str, 
                 date_of_validity: str, 
                 section: str,
                 chunk_index: int):
        self.text = text.strip()
        self.doc_id = doc_id  # ex: "POL-001"
        self.version = version  # ex: "3.1"
        self.date_of_validity = date_of_validity  # ex: "2024-01-15"
        self.section = section  # ex: "3.2 — Exceções ao prazo geral"
        self.chunk_index = chunk_index  # posição no documento
        self.token_count = self._estimate_tokens()
    
    def _estimate_tokens(self) -> int:
        """Estima número de tokens usando heurística: ~0.75 palavras/token."""
        words = len(self.text.split())
        return int(words / 0.75)
    
    def to_metadata(self) -> Dict:
        """Converte chunk para formato de metadados (ChromaDB)."""
        return {
            "doc_id": self.doc_id,
            "version": self.version,
            "date_of_validity": self.date_of_validity,
            "section": self.section,
            "chunk_index": self.chunk_index,
            "token_count": self.token_count,
        }
    
    def __repr__(self) -> str:
        return f"Chunk({self.doc_id} v{self.version}, sec={self.section}, tokens={self.token_count})"


class ChunkingStrategy:
    """Implementa chunking por seção com overlay fixo."""
    
    def __init__(self, overlap_tokens: int = 75, max_chunk_tokens: int = 512, min_chunk_tokens: int = 50):
        self.overlap_tokens = overlap_tokens  # Overlap fixo em tokens
        self.max_chunk_tokens = max_chunk_tokens
        self.min_chunk_tokens = min_chunk_tokens
    
    def chunk_document(self, 
                      content: str, 
                      doc_id: str, 
                      version: str, 
                      date_of_validity: str) -> List[Chunk]:
        """
        Divide um documento em chunks por seção semântica.
        
        Args:
            content: Texto do documento
            doc_id: ID do documento (ex: "POL-001")
            version: Versão (ex: "3.1")
            date_of_validity: Data de vigência (ex: "2024-01-15")
        
        Returns:
            Lista de objetos Chunk
        """
        chunks = []
        chunk_index = 0
        
        # Estratégia 1: Separar por seções de nível 1 (## em Markdown)
        # Padrão: "## N. Nome da seção" ou "## Seção"
        section_pattern = r'^##\s+(.+?)$'
        sections = re.split(section_pattern, content, flags=re.MULTILINE)
        
        # sections = ['intro', 'Nome seção 1', 'conteúdo 1', 'Nome seção 2', 'conteúdo 2', ...]
        i = 0
        while i < len(sections):
            if i == 0:
                # Conteúdo antes da primeira seção (intro, cabeçalho, etc)
                intro = sections[i].strip()
                if intro and len(intro.split()) > self.min_chunk_tokens:
                    chunk = Chunk(intro, doc_id, version, date_of_validity, 
                                "Introdução", chunk_index)
                    chunks.append(chunk)
                    chunk_index += 1
                i += 1
            else:
                section_title = sections[i].strip()
                section_content = sections[i + 1].strip() if i + 1 < len(sections) else ""
                
                if section_content:
                    # Estratégia 2: Dentro de cada seção, separar subsecções (### em Markdown)
                    # ou tabelas (linhas que começam com | )
                    subsections = self._split_subsections(section_content, doc_id, version, 
                                                         date_of_validity, section_title, chunk_index)
                    chunks.extend(subsections)
                    chunk_index = len(chunks)  # Atualiza índice
                
                i += 2
        
        return chunks
    
    def _split_subsections(self, 
                          section_content: str, 
                          doc_id: str, 
                          version: str, 
                          date_of_validity: str, 
                          parent_section: str, 
                          start_chunk_index: int) -> List[Chunk]:
        """
        Divide uma seção em subsecções ou tabelas.
        
        Regras:
        - Tabelas inteiras = 1 chunk (nunca cortadas)
        - Subsecções (###) = chunks individuais
        - Parágrafos grandes = múltiplos chunks com overlap
        """
        chunks = []
        chunk_index = start_chunk_index
        
        # Separar tabelas de conteúdo normal
        # Padrão: linhas que começam com | são tabelas
        table_pattern = r'(^\|.+?$\n?)+'
        parts = re.split(f'({table_pattern})', section_content, flags=re.MULTILINE)
        
        for part in parts:
            if not part.strip():
                continue
            
            # É uma tabela?
            if part.strip().startswith('|'):
                # Estratégia: Tabela inteira = 1 chunk (nunca cortada)
                section_label = f"{parent_section} — Tabela"
                chunk = Chunk(part.strip(), doc_id, version, date_of_validity,
                            section_label, chunk_index)
                chunks.append(chunk)
                chunk_index += 1
            else:
                # É conteúdo normal: pode haver subsecções
                subsections = re.split(r'^###\s+(.+?)$', part, flags=re.MULTILINE)
                
                j = 0
                while j < len(subsections):
                    if j == 0:
                        # Conteúdo antes da primeira subsecção
                        text = subsections[j].strip()
                        if text:
                            sub_chunks = self._chunk_long_text(text, doc_id, version, 
                                                               date_of_validity, parent_section, 
                                                               chunk_index)
                            chunks.extend(sub_chunks)
                            chunk_index = len(chunks)
                        j += 1
                    else:
                        subsection_title = subsections[j].strip()
                        subsection_content = subsections[j + 1].strip() if j + 1 < len(subsections) else ""
                        
                        if subsection_content:
                            section_label = f"{parent_section} — {subsection_title}"
                            sub_chunks = self._chunk_long_text(subsection_content, doc_id, version,
                                                               date_of_validity, section_label, chunk_index)
                            chunks.extend(sub_chunks)
                            chunk_index = len(chunks)
                        
                        j += 2
        
        return chunks
    
    def _chunk_long_text(self, 
                        text: str, 
                        doc_id: str, 
                        version: str, 
                        date_of_validity: str, 
                        section: str, 
                        start_chunk_index: int) -> List[Chunk]:
        """
        Divide texto longo em múltiplos chunks com overlap fixo.
        
        Estratégia:
        - Respeita limites de parágrafos (não corta no meio de frase)
        - Overlap fixo de 50-100 tokens
        - Máximo 512 tokens por chunk
        """
        chunks = []
        
        paragraphs = text.split('\n\n')
        current_chunk_text = ""
        chunk_index = start_chunk_index
        
        for para in paragraphs:
            para_tokens = self._estimate_tokens(para)
            current_tokens = self._estimate_tokens(current_chunk_text)
            
            # Se adicionar este parágrafo não ultrapassa o máximo, adiciona
            if current_tokens + para_tokens <= self.max_chunk_tokens:
                if current_chunk_text:
                    current_chunk_text += "\n\n" + para
                else:
                    current_chunk_text = para
            else:
                # Parágrafo não cabe: se o chunk atual tem conteúdo, salva
                if current_chunk_text and self._estimate_tokens(current_chunk_text) >= self.min_chunk_tokens:
                    chunk = Chunk(current_chunk_text, doc_id, version, date_of_validity, 
                                section, chunk_index)
                    chunks.append(chunk)
                    chunk_index += 1
                    
                    # Inicia novo chunk com overlap
                    # Pega as últimas sentenças do chunk anterior como overlap
                    overlap_text = self._get_overlap(current_chunk_text, self.overlap_tokens)
                    current_chunk_text = overlap_text + "\n\n" + para
                else:
                    # Chunk vazio ou muito pequeno: descarta e começa novo
                    current_chunk_text = para
        
        # Salva o último chunk
        if current_chunk_text and self._estimate_tokens(current_chunk_text) >= self.min_chunk_tokens:
            chunk = Chunk(current_chunk_text, doc_id, version, date_of_validity, 
                        section, chunk_index)
            chunks.append(chunk)
        
        return chunks
    
    def _estimate_tokens(self, text: str) -> int:
        """Estima tokens: ~0.75 palavras por token."""
        words = len(text.split())
        return int(words / 0.75)
    
    def _get_overlap(self, text: str, target_overlap_tokens: int) -> str:
        """
        Extrai as últimas sentenças de um texto para usar como overlap.
        Tenta atingir target_overlap_tokens mantendo sentenças inteiras.
        """
        sentences = re.split(r'(?<=[.!?])\s+', text)
        overlap_text = ""
        overlap_tokens = 0
        
        # Começa do final
        for sentence in reversed(sentences):
            sentence_tokens = self._estimate_tokens(sentence)
            if overlap_tokens + sentence_tokens <= target_overlap_tokens + 20:  # Permite um pouco de folga
                overlap_text = sentence + " " + overlap_text
                overlap_tokens += sentence_tokens
            else:
                break
        
        return overlap_text.strip()
