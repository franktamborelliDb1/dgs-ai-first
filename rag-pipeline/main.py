"""
Pipeline de RAG para NovaTech - Orquestração e Testes

Este script:
1. Ingere os 5 documentos da NovaTech
2. Cria chunks com estratégia por seção
3. Armazena em ChromaDB
4. Testa com 5 queries do Anexo B
5. Gera relatório de performance
"""

import json
import os
from ingestion import DocumentIngestion
from search import VectorStore, SemanticSearcher
from prompt_builder import PromptBuilder, ResponseBuilder, PromptAnalyzer
from config import VECTOR_DB_PATH, SIMILARITY_THRESHOLD


class RAGPipeline:
    """Pipeline completo de RAG."""
    
    def __init__(self, docs_dir: str = "../"):
        self.docs_dir = docs_dir
        self.ingestion = DocumentIngestion(docs_dir=docs_dir)
        self.vector_store = None
        self.searcher = None
        self.prompt_builder = PromptBuilder()
        self.analyzer = PromptAnalyzer()
        self.chunks = None
    
    def initialize(self) -> None:
        """Inicializa o pipeline (ingestão + indexação)."""
        print("="*70)
        print("RAG PIPELINE PARA NOVATECH")
        print("="*70)
        
        # Passo 1: Ingestão
        print("\n[1/3] Ingestão de Documentos")
        print("-" * 70)
        self.chunks = self.ingestion.ingest_all_documents()
        
        # Passo 2: Vector Store
        print("\n[2/3] Inicialização do Vector Store (ChromaDB)")
        print("-" * 70)
        self.vector_store = VectorStore()
        self.vector_store.create_collection()
        self.vector_store.add_chunks(self.chunks)
        self.vector_store.persist()
        
        # Passo 3: Searcher
        print("\n[3/3] Inicialização do Searcher Semântico")
        print("-" * 70)
        self.searcher = SemanticSearcher(self.vector_store)
        print("✓ Pipeline pronto!")
    
    def test_query(self, query: str, query_number: int = 1) -> dict:
        """
        Testa uma query individual.
        
        Returns:
            Dicionário com resultado completo da query
        """
        print(f"\n{'='*70}")
        print(f"Query {query_number}: {query}")
        print('='*70)
        
        # Passo 1: Busca semântica
        print("\n[Busca Semântica]")
        search_result = self.searcher.search_and_analyze(query)
        
        print(f"  Documentos encontrados: {', '.join(search_result['documents_found']) or 'Nenhum'}")
        print(f"  Chunks recuperados: {search_result['num_results']}")
        print(f"  Confiança: {'✓ Alta' if search_result['confident'] else '✗ Baixa'}")
        
        # Passo 2: Exibe chunks
        print(f"\n[Chunks Recuperados]")
        for i, (text, score, meta) in enumerate(search_result['results'], 1):
            doc_id = meta['doc_id']
            version = meta['version']
            section = meta['section']
            similarity = score
            print(f"\n  Chunk {i}: [{similarity:.2%}] {doc_id} v{version}")
            print(f"    Seção: {section}")
            print(f"    Preview: {text[:100]}...")
        
        # Passo 3: Monta prompt
        print(f"\n[Montagem de Prompt]")
        prompt_dict = self.prompt_builder.build_rag_prompt(
            query, 
            search_result['results']
        )
        
        # Analisa qualidade do prompt
        quality = self.analyzer.analyze_prompt_quality(prompt_dict)
        print(f"  Total de tokens: {prompt_dict['metadata']['total_tokens']}")
        print(f"  Budget disponível: {prompt_dict['metadata']['available_budget']}")
        print(f"  Qualidade geral: {'✓ OK' if quality['overall_quality'] else '⚠ Avisos'}")
        
        if quality['warnings']:
            for warning in quality['warnings']:
                print(f"    ⚠ {warning}")
        
        # Passo 4: Exibe prompt montado
        print(f"\n[Prompt Completo para Claude]")
        print("-" * 70)
        print(prompt_dict['full_prompt'][:500] + "...\n[...prompt truncado para visualização...]")
        
        # Retorna resultado completo
        return {
            'query': query,
            'search_result': search_result,
            'prompt': prompt_dict,
            'quality': quality,
            'ready_for_claude': quality['overall_quality'] and search_result['confident']
        }
    
    def run_test_suite(self) -> list:
        """Executa suite de testes com as 5 queries do Anexo B."""
        
        test_queries = [
            ("Qual o prazo de devolução?", 
             "Expected: POL-001-A (7 dias úteis)"),
            
            ("Posso devolver carga perigosa?", 
             "Expected: POL-001-B (não, classes 1-6 ANTT são exceção; contatar ramal 4500)"),
            
            ("Qual o SLA do cliente Gold?", 
             "Expected: SLA-2024-B (resposta 2h, resolução 24h para chamados gerais)"),
            
            ("Qual o multiplicador para o Sudeste?", 
             "Expected: PROC-042v2-B (1.1 na versão v2; 1.0 na versão v1 — contradição!)"),
            
            ("Frete para 600kg para Manaus?", 
             "Expected: PROC-042v2-A e PROC-042v2-B (valor base × 1.8 × 1.0 ou 1.15, depende de 600kg se é 500-1000 ou 1001-3000)")
        ]
        
        results = []
        for i, (query, expected) in enumerate(test_queries, 1):
            print(f"\n{expected}\n")
            result = self.test_query(query, query_number=i)
            results.append(result)
        
        return results
    
    def generate_report(self, results: list) -> str:
        """Gera relatório resumido dos testes."""
        
        report = []
        report.append("="*70)
        report.append("RELATÓRIO DE TESTES — RAG PIPELINE NOVATECH")
        report.append("="*70)
        
        report.append(f"\nTotal de queries testadas: {len(results)}")
        report.append(f"Queries com confiança alta: {sum(1 for r in results if r['search_result']['confident'])}")
        report.append(f"Queries prontas para Claude: {sum(1 for r in results if r['ready_for_claude'])}")
        
        report.append("\n" + "-"*70)
        report.append("DETALHES POR QUERY")
        report.append("-"*70)
        
        for i, result in enumerate(results, 1):
            query = result['query']
            search = result['search_result']
            quality = result['quality']
            ready = result['ready_for_claude']
            
            report.append(f"\n[Query {i}] {query}")
            report.append(f"  Confiança: {'✓ Alta' if search['confident'] else '✗ Baixa'}")
            report.append(f"  Chunks: {search['num_results']}")
            report.append(f"  Documentos: {', '.join(search['documents_found']) or 'Nenhum'}")
            report.append(f"  Qualidade: {'✓ OK' if quality['overall_quality'] else '⚠ Issues'}")
            report.append(f"  Pronto para Claude: {'✓ Sim' if ready else '✗ Não'}")
        
        report.append("\n" + "-"*70)
        report.append("PROBLEMAS IDENTIFICADOS")
        report.append("-"*70)
        
        all_warnings = []
        for i, result in enumerate(results, 1):
            for warning in result['quality']['warnings']:
                all_warnings.append(f"  Query {i}: {warning}")
        
        if all_warnings:
            for warning in all_warnings:
                report.append(warning)
        else:
            report.append("  ✓ Nenhum problema identificado")
        
        report.append("\n" + "-"*70)
        report.append("PROMPTS PARA CLAUDE")
        report.append("-"*70)
        report.append("\nOs prompts completos estão salvos em: rag_prompts_for_claude.md")
        report.append("Abra esse arquivo e copie/cole o prompt desejado em uma conversa Claude.")
        
        return "\n".join(report)
    
    def generate_prompts_file(self, results: list) -> str:
        """Gera arquivo com todos os prompts completos prontos para Claude."""
        
        prompts = []
        prompts.append("="*80)
        prompts.append("PROMPTS COMPLETOS PARA CLAUDE — RAG PIPELINE NOVATECH")
        prompts.append("="*80)
        prompts.append("")
        prompts.append("Cada seção abaixo é um prompt completo pronto para colar em uma conversa Claude.")
        prompts.append("Copie desde o '---' até o final de cada seção.")
        prompts.append("")
        
        for i, result in enumerate(results, 1):
            query = result['query']
            prompt_dict = result['prompt']
            ready = result['ready_for_claude']
            status = "✓ PRONTO" if ready else "⚠ VERIFICAR"
            
            prompts.append("="*80)
            prompts.append(f"PROMPT {i} [{status}]")
            prompts.append(f"Query: {query}")
            prompts.append("="*80)
            prompts.append("")
            
            # Exibe metadados
            meta = prompt_dict['metadata']
            prompts.append(f"[Metadados]")
            prompts.append(f"  - Total de tokens: {meta['total_tokens']}")
            prompts.append(f"  - Chunks recuperados: {meta['num_chunks']}")
            prompts.append(f"  - Documentos: {', '.join(meta['documents'])}")
            prompts.append(f"  - Budget disponível: {meta['available_budget']} tokens")
            prompts.append("")
            
            # Prompt completo (não truncado)
            prompts.append("[COPIE TUDO ABAIXO E COLE NO CLAUDE]")
            prompts.append("-"*80)
            prompts.append("")
            prompts.append(prompt_dict['full_prompt'])
            prompts.append("")
            prompts.append("-"*80)
            prompts.append("")
            prompts.append("")
        
        return "\n".join(prompts)


def main():
    """Função principal."""
    
    # Inicializa pipeline
    pipeline = RAGPipeline(docs_dir="../")
    
    try:
        pipeline.initialize()
    except FileNotFoundError as e:
        print(f"\n⚠ Erro: {e}")
        print("\nVerifique se os documentos estão em '../' (um diretório acima)")
        print("Arquivos esperados:")
        print("  ../POL-001.md")
        print("  ../PROC-042.md (ou PROC-042-frete-especial-v1.md)")
        print("  ../PROC-042-v2.md (ou PROC-042-v2-frete-especial-revisado.md)")
        print("  ../SLA-2024.md (ou SLA-2024-tabela-sla-clientes.md)")
        print("  ../FAQ-Atendimento.md (ou FAQ-atendimento.md)")
        return
    
    # Executa testes
    print("\n\n" + "="*70)
    print("EXECUTANDO TESTES COM 5 QUERIES DO ANEXO B")
    print("="*70)
    
    results = pipeline.run_test_suite()
    
    # Gera relatório
    print("\n\n" + "="*70)
    report = pipeline.generate_report(results)
    print(report)
    
    # Salva relatório em arquivo
    report_path = "rag_test_report.txt"
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report)
    print(f"\n✓ Relatório salvo em: {report_path}")
    
    # Gera arquivo com prompts completos
    print("\n" + "="*70)
    print("Gerando prompts completos para Claude...")
    prompts_content = pipeline.generate_prompts_file(results)
    
    prompts_path = "rag_prompts_for_claude.md"
    with open(prompts_path, 'w', encoding='utf-8') as f:
        f.write(prompts_content)
    print(f"✓ Prompts salvos em: {prompts_path}")
    
    # Salva resultados em JSON para análise posterior
    results_path = "rag_test_results.json"
    results_json = []
    for r in results:
        results_json.append({
            'query': r['query'],
            'confident': r['search_result']['confident'],
            'num_chunks': r['search_result']['num_results'],
            'documents': list(r['search_result']['documents_found']),
            'ready_for_claude': r['ready_for_claude']
        })
    
    with open(results_path, 'w', encoding='utf-8') as f:
        json.dump(results_json, f, indent=2, ensure_ascii=False)
    print(f"✓ Resultados salvos em: {results_path}")
    
    print("\n" + "="*70)
    print("✅ Pipeline finalizado!")
    print("="*70)


if __name__ == "__main__":
    main()
