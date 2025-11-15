#!/usr/bin/env python3
"""
Script para buscar en Qdrant usando embeddings de Gemini.
Uso: python3 search_qdrant.py "tu consulta aquí"
"""

import os
import sys
from dotenv import load_dotenv
import google.generativeai as genai
from qdrant_client import QdrantClient

# Cargar variables de entorno
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "proyecto-stm32")

if not GEMINI_API_KEY:
    print("Error: GEMINI_API_KEY no está configurada")
    sys.exit(1)

# Configurar Gemini
genai.configure(api_key=GEMINI_API_KEY)

# Conectar a Qdrant
client = QdrantClient(url=QDRANT_URL)

def get_embedding(text):
    """Obtiene el embedding de un texto usando Gemini."""
    try:
        result = genai.embed_content(
            model="models/text-embedding-004",
            content=text
        )
        return result['embedding']
    except Exception as e:
        print(f"Error obteniendo embedding: {e}")
        return None

def search(query, limit=5):
    """Busca en Qdrant."""
    try:
        # Verificar que la colección existe
        collection_info = client.get_collection(QDRANT_COLLECTION)
        print(f"Total de puntos en la colección: {collection_info.points_count}\n")
        
        if collection_info.points_count == 0:
            print("⚠ La colección está vacía. Indexa PDFs primero con index_pdfs.py")
            return
        
        # Obtener embedding de la consulta
        query_embedding = get_embedding(query)
        
        if query_embedding is None:
            print("Error obteniendo embedding de la consulta")
            return
        
        # Buscar en Qdrant
        search_result = client.search(
            collection_name=QDRANT_COLLECTION,
            query_vector=query_embedding,
            limit=limit
        )
        
        if not search_result:
            print("No se encontraron resultados")
            return
        
        print(f"Resultados para: '{query}'\n")
        print("=" * 80)
        
        for i, result in enumerate(search_result, 1):
            score = result.score
            payload = result.payload
            
            print(f"\n[{i}] Score: {score:.4f}")
            print(f"    Archivo: {payload.get('filename', 'N/A')}")
            print(f"    Chunk: {payload.get('chunk_index', 'N/A')}")
            print(f"    Texto:\n    {payload.get('text', '')[:200]}...")
            print("-" * 80)
    
    except Exception as e:
        print(f"Error: {e}")

def main():
    if len(sys.argv) < 2:
        print("Uso: python3 search_qdrant.py \"tu consulta aquí\"")
        print("Ejemplo: python3 search_qdrant.py \"configuración de reloj STM32\"")
        sys.exit(1)
    
    query = " ".join(sys.argv[1:])
    search(query)

if __name__ == "__main__":
    main()
