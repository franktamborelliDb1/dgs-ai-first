#!/usr/bin/env python3
"""
Script de setup: vincula os documentos da NovaTech para o diretório correto.

Uso:
    python setup.py

Este script detecta os documentos no workspace e os vincula (ou copia) 
para o diretório esperado pelo RAG pipeline.
"""

import os
import shutil
from pathlib import Path

# Mapeamento de nomes alternativos para o padrão esperado
DOC_MAPPING = {
    "POL-001-politica-devolucao.md": "POL-001.md",
    "PROC-042-frete-especial-v1.md": "PROC-042.md",
    "PROC-042-v2-frete-especial-revisado.md": "PROC-042-v2.md",
    "SLA-2024-tabela-sla-clientes.md": "SLA-2024.md",
    "FAQ-atendimento.md": "FAQ-Atendimento.md",
}

def find_documents(search_dir: str = ".") -> dict:
    """Procura por documentos da NovaTech no diretório e subdiretórios."""
    found = {}
    
    for filename in DOC_MAPPING.values():
        for root, dirs, files in os.walk(search_dir):
            for file in files:
                if file.lower() == filename.lower():
                    found[filename] = os.path.join(root, file)
                    break
            if filename in found:
                break
    
    # Procura também por nomes alternativos
    for alt_name, standard_name in DOC_MAPPING.items():
        if standard_name not in found:
            for root, dirs, files in os.walk(search_dir):
                for file in files:
                    if file.lower() == alt_name.lower():
                        found[standard_name] = os.path.join(root, file)
                        break
                if standard_name in found:
                    break
    
    return found

def setup():
    """Configura os documentos para o pipeline."""
    print("="*70)
    print("SETUP RAG PIPELINE - VINCULAÇÃO DE DOCUMENTOS")
    print("="*70)
    
    # Detecta documentos
    print("\n[1] Procurando documentos da NovaTech...")
    found_docs = find_documents(search_dir="..")
    
    if not found_docs:
        print("⚠ Nenhum documento encontrado!")
        print("\nDocumentos esperados:")
        for expected in DOC_MAPPING.values():
            print(f"  - {expected}")
        return False
    
    print(f"✓ {len(found_docs)} documento(s) encontrado(s)")
    
    # Vincula documentos
    parent_dir = ".."
    print(f"\n[2] Vinculando documentos para {parent_dir}/")
    
    for target_name, source_path in found_docs.items():
        target_path = os.path.join(parent_dir, target_name)
        
        # Se o arquivo já existe no local esperado, pula
        if os.path.exists(target_path):
            print(f"  ✓ {target_name} (já existe)")
            continue
        
        try:
            # Usa shutil.copy para copiar (evita problemas de permissão)
            shutil.copy(source_path, target_path)
            print(f"  ✓ {target_name}")
        except Exception as e:
            print(f"  ✗ {target_name}: {e}")
    
    # Verifica se todos os documentos estão disponíveis
    print(f"\n[3] Verificação final...")
    all_present = all(
        os.path.exists(os.path.join(parent_dir, name))
        for name in DOC_MAPPING.values()
    )
    
    if all_present:
        print("✓ Todos os documentos estão vinculados!")
        print("\nPróximo passo: python main.py")
        return True
    else:
        missing = [
            name for name in DOC_MAPPING.values()
            if not os.path.exists(os.path.join(parent_dir, name))
        ]
        print(f"⚠ Documentos faltantes: {', '.join(missing)}")
        print("\nVerifique os nomes e tente novamente.")
        return False

if __name__ == "__main__":
    success = setup()
    exit(0 if success else 1)
