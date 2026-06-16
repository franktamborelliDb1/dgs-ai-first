"""
Módulo de montagem de prompt: estrutura o contexto para o LLM.

Anatomia do contexto:
1. System prompt (estático, ~2K tokens)
2. Chunks recuperados (dinâmico, ~3-4K tokens)
3. Pergunta do usuário (dinâmico, ~100 tokens)

Objetivo: manter chunks bem segmentados no topo para evitar lost-in-the-middle.
"""

from typing import List, Tuple, Dict
from config import SYSTEM_PROMPT


class PromptBuilder:
    """Monta prompts estruturados para o LLM."""
    
    def __init__(self, system_prompt: str = SYSTEM_PROMPT):
        self.system_prompt = system_prompt
        self.max_context_tokens = 128000  # GPT-4o
        self.system_prompt_tokens = 2000  # Estimativa
        self.user_message_buffer = 500  # Reserva para pergunta + margem
    
    def estimate_tokens(self, text: str) -> int:
        """Estima tokens: ~0.75 palavras por token."""
        words = len(text.split())
        return int(words / 0.75)
    
    def build_rag_prompt(self, 
                        query: str, 
                        chunks_with_scores: List[Tuple[str, float, dict]],
                        include_source_citations: bool = True) -> Dict[str, str]:
        """
        Monta um prompt RAG estruturado.
        
        Returns:
            Dicionário com:
            - system: system prompt
            - context: chunks formatados com citações
            - user: pergunta do usuário
            - full_prompt: prompt completo (system + context + user)
            - metadata: estatísticas (tokens, documentos, chunks)
        """
        # Formata chunks com citações
        formatted_chunks = self._format_chunks(chunks_with_scores, include_source_citations)
        
        # Monta a pergunta com instruções
        formatted_query = self._format_user_query(query)
        
        # Combina
        full_prompt = self.system_prompt + "\n\n" + formatted_chunks + "\n\n" + formatted_query
        
        # Calcula tokens
        total_tokens = (
            self.estimate_tokens(self.system_prompt) +
            self.estimate_tokens(formatted_chunks) +
            self.estimate_tokens(formatted_query)
        )
        
        # Coleta metadados
        docs = set()
        for text, score, meta in chunks_with_scores:
            docs.add(meta.get('doc_id'))
        
        metadata = {
            'total_tokens': total_tokens,
            'system_prompt_tokens': self.estimate_tokens(self.system_prompt),
            'context_tokens': self.estimate_tokens(formatted_chunks),
            'query_tokens': self.estimate_tokens(formatted_query),
            'num_chunks': len(chunks_with_scores),
            'documents': sorted(list(docs)),
            'available_budget': self.max_context_tokens - total_tokens
        }
        
        return {
            'system': self.system_prompt,
            'context': formatted_chunks,
            'user': formatted_query,
            'full_prompt': full_prompt,
            'metadata': metadata
        }
    
    def _format_chunks(self, chunks_with_scores: List[Tuple[str, float, dict]], 
                       include_citations: bool = True) -> str:
        """Formata chunks com metadados e citações."""
        if not chunks_with_scores:
            return "**Nenhum documento relevante encontrado.**"
        
        formatted = "## Documentos Recuperados:\n\n"
        
        for i, (text, score, meta) in enumerate(chunks_with_scores, 1):
            doc_id = meta.get('doc_id', 'N/A')
            version = meta.get('version', 'N/A')
            section = meta.get('section', 'N/A')
            date_validity = meta.get('date_of_validity', 'N/A')
            similarity = score
            
            # Cabeçalho do chunk
            formatted += f"### Chunk {i} — {doc_id} v{version}\n"
            formatted += f"**Seção:** {section}  \n"
            formatted += f"**Data de vigência:** {date_validity}  \n"
            formatted += f"**Similaridade:** {similarity:.2%}  \n\n"
            
            # Conteúdo
            formatted += f"```\n{text}\n```\n\n"
        
        # Instrução final
        formatted += ("---\n\n"
                     "**Instrução:** Use APENAS os documentos acima como fonte. "
                     "Se a informação não estiver presente, diga que não encontrou. "
                     "Sempre cite o documento e a seção na sua resposta.\n")
        
        return formatted
    
    def _format_user_query(self, query: str) -> str:
        """Formata a pergunta do usuário."""
        return f"## Pergunta do Atendente:\n\n{query}\n\n---\n\nResponda usando APENAS os documentos acima como referência."
    
    def validate_context_budget(self, metadata: Dict) -> Tuple[bool, str]:
        """Valida se o prompt cabe no context window."""
        total = metadata['total_tokens']
        available = metadata['available_budget']
        
        if available < 0:
            return False, f"Prompt excede context window: {total} / {self.max_context_tokens} tokens"
        
        if available < 1000:
            return True, f"⚠ Espaço reduzido: {available} tokens restantes"
        
        return True, f"✓ Context budget OK: {available} tokens disponíveis"


class ResponseBuilder:
    """Monta respostas finais (não-LLM, apenas formatting)."""
    
    @staticmethod
    def format_empty_result() -> str:
        """Formata resposta quando não há chunks relevantes."""
        return (
            "**[Guardrail de Confiança]**\n\n"
            "Não encontrei informação relevante na base de documentos sobre sua pergunta. "
            "Por favor, encaminhe a dúvida para:\n"
            "- Operações: ramal 4000\n"
            "- Compliance: ramal 4500\n"
            "- Comercial: ramal 4001\n"
        )
    
    @staticmethod
    def format_low_confidence(results: List[Tuple[str, float, dict]], threshold: float) -> str:
        """Formata resposta quando a confiança está baixa."""
        best_score = results[0][1] if results else 0
        return (
            f"**[Aviso de Baixa Confiança]**\n\n"
            f"Encontrei uma possível resposta, mas com confiança baixa ({best_score:.0%} < {threshold:.0%}).\n\n"
            f"Recomendo verificar manualmente ou encaminhar para o setor responsável.\n\n"
            f"Se desejar, o melhor resultado que encontrei foi:\n\n"
            f"```\n{results[0][0]}\n```\n"
            f"Fonte: {results[0][2].get('doc_id')} v{results[0][2].get('version')}"
        )


class PromptAnalyzer:
    """Analisa e valida prompts."""
    
    @staticmethod
    def analyze_prompt_quality(prompt_dict: Dict) -> Dict:
        """Analisa qualidade do prompt montado."""
        metadata = prompt_dict['metadata']
        
        # Checks
        checks = {
            'context_budget_ok': metadata['available_budget'] > 0,
            'has_chunks': metadata['num_chunks'] > 0,
            'has_multiple_docs': len(metadata['documents']) > 1,
            'not_too_large': metadata['total_tokens'] < 50000,
        }
        
        # Avisos
        warnings = []
        if metadata['num_chunks'] < 3:
            warnings.append("Poucos chunks recuperados (< 3)")
        if len(metadata['documents']) == 1:
            warnings.append("Todos os chunks são do mesmo documento (sem diversidade)")
        if metadata['context_tokens'] > 10000:
            warnings.append("Contexto muito grande (> 10K tokens)")
        
        return {
            'checks': checks,
            'warnings': warnings,
            'overall_quality': all(checks.values()) and len(warnings) == 0
        }


if __name__ == "__main__":
    # Teste de montagem de prompt
    print("=== Teste: Montagem de Prompt ===\n")
    
    # Simula chunks recuperados
    mock_chunks = [
        (
            "O cliente pode solicitar a devolução de mercadorias em até 7 (sete) dias úteis após a data de recebimento confirmada no sistema de tracking.",
            0.92,
            {'doc_id': 'POL-001', 'version': '3.1', 'section': '3.1 — Prazo geral', 'date_of_validity': '2024-01-15', 'token_count': 35}
        ),
        (
            "Cargas perigosas classificadas nas classes 1 a 6 da ANTT não são elegíveis para devolução pelo processo padrão.",
            0.85,
            {'doc_id': 'POL-001', 'version': '3.1', 'section': '3.2 — Exceções', 'date_of_validity': '2024-01-15', 'token_count': 28}
        )
    ]
    
    builder = PromptBuilder()
    prompt = builder.build_rag_prompt("Qual o prazo de devolução para carga perigosa?", mock_chunks)
    
    print("Metadata:")
    for k, v in prompt['metadata'].items():
        print(f"  {k}: {v}")
    
    print("\n" + "="*60)
    print("Full Prompt:")
    print("="*60)
    print(prompt['full_prompt'])
    
    # Valida
    validator = PromptAnalyzer()
    quality = validator.analyze_prompt_quality(prompt)
    print("\n" + "="*60)
    print("Quality Analysis:")
    print(f"  Checks: {quality['checks']}")
    print(f"  Warnings: {quality['warnings']}")
    print(f"  Overall: {'✓ OK' if quality['overall_quality'] else '⚠ Issues found'}")
