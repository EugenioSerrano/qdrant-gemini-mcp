#!/usr/bin/env python3
"""
Script para indexar documentos en Qdrant usando embeddings de Gemini.
Soporta: PDF, Word (.docx), Markdown (.md), HTML (.html), TXT (.txt)
Uso: python3 index_pdfs.py <directorio_documentos>
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import google.generativeai as genai
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from tqdm import tqdm
from .document_extractors import extract_text, get_supported_extensions

# Cargar variables de entorno
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "proyecto-stm32")

if not GEMINI_API_KEY:
    print("Error: GEMINI_API_KEY no está configurada en las variables de entorno")
    sys.exit(1)

# Configurar Gemini
genai.configure(api_key=GEMINI_API_KEY)

# Conectar a Qdrant
client = QdrantClient(url=QDRANT_URL)

def extract_text_from_document(file_path):
    """Extrae texto de un documento (soporta múltiples formatos)."""
    return extract_text(file_path)

def chunk_text(text, chunk_size=1000, overlap=200):
    """Divide el texto en chunks con overlap."""
    chunks = []
    for i in range(0, len(text), chunk_size - overlap):
        chunk = text[i:i + chunk_size]
        if chunk.strip():
            chunks.append(chunk)
    return chunks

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

def ensure_collection_exists():
    """Crea la colección si no existe."""
    try:
        client.get_collection(QDRANT_COLLECTION)
    except:
        print(f"Creando colección '{QDRANT_COLLECTION}'...")
        client.create_collection(
            collection_name=QDRANT_COLLECTION,
            vectors_config=VectorParams(
                size=768,  # Dimensión de text-embedding-004
                distance=Distance.COSINE
            )
        )

def get_indexed_files():
    """Obtiene la lista de archivos ya indexados."""
    try:
        # Buscar todos los puntos
        scroll_result, _ = client.scroll(
            collection_name=QDRANT_COLLECTION,
            limit=10000  # Ajusta si tienes más puntos
        )
        indexed_files = set()
        for point in scroll_result:
            if hasattr(point, 'payload') and 'filename' in point.payload:
                indexed_files.add(point.payload['filename'])
        return indexed_files
    except:
        return set()

def index_pdfs(pdf_directory, force=False):
    """Indexa todos los documentos en un directorio.
    
    Soporta múltiples formatos: PDF, Word (.docx), Markdown (.md), HTML (.html), TXT
    
    Args:
        pdf_directory: Ruta al directorio con documentos
        force: Si True, reindexar todos los documentos
    """
    pdf_path = Path(pdf_directory)
    
    if not pdf_path.exists():
        print(f"Error: Directorio no existe: {pdf_directory}")
        sys.exit(1)
    
    # Buscar todos los archivos soportados
    supported_exts = get_supported_extensions()
    all_files = []
    for ext in supported_exts:
        all_files.extend(pdf_path.glob(f"*{ext}"))
    
    if not all_files:
        print(f"No se encontraron documentos soportados en: {pdf_directory}")
        print(f"Formatos soportados: {', '.join(supported_exts)}")
        return
    
    print(f"Encontrados {len(all_files)} documentos")
    # Contar por tipo
    ext_counts = {}
    for f in all_files:
        ext = f.suffix.lower()
        ext_counts[ext] = ext_counts.get(ext, 0) + 1
    for ext, count in sorted(ext_counts.items()):
        print(f"  {ext}: {count} archivo(s)")
    
    # Asegurar que la colección existe
    ensure_collection_exists()
    
    # Obtener archivos ya indexados
    indexed_files = get_indexed_files() if not force else set()
    
    # Filtrar documentos que ya fueron indexados
    new_files = [f for f in all_files if f.name not in indexed_files]
    
    if not new_files and not force:
        print(f"✓ Todos los {len(all_files)} documentos ya están indexados")
        if indexed_files:
            print(f"  Archivos indexados: {', '.join(sorted(list(indexed_files)[:10]))}")
            if len(indexed_files) > 10:
                print(f"  ... y {len(indexed_files) - 10} más")
        return
    
    if new_files:
        print(f"Nuevos documentos a indexar: {len(new_files)}")
        for doc_file in new_files[:10]:  # Mostrar solo los primeros 10
            print(f"  - {doc_file.name}")
        if len(new_files) > 10:
            print(f"  ... y {len(new_files) - 10} más")
    elif force:
        print(f"Forzando reindexación de {len(all_files)} documentos")
        new_files = all_files
    
    # Obtener el próximo ID disponible
    collection_info = client.get_collection(QDRANT_COLLECTION)
    next_id = collection_info.points_count + 1
    points = []
    
    for doc_file in tqdm(new_files, desc="Procesando documentos"):
        print(f"\nExtrayendo texto de: {doc_file.name}")
        text = extract_text_from_document(str(doc_file))
        
        if not text:
            print(f"  ⚠ No se pudo extraer texto de {doc_file.name}")
            continue
        
        # Dividir en chunks
        chunks = chunk_text(text)
        print(f"  {doc_file.name}: {len(chunks)} chunks")
        
        for chunk_idx, chunk in enumerate(tqdm(chunks, desc=f"  Procesando chunks de {doc_file.name}", leave=False)):
            # Obtener embedding
            embedding = get_embedding(chunk)
            
            if embedding is None:
                continue
            
            # Crear punto
            point = PointStruct(
                id=next_id,
                vector=embedding,
                payload={
                    "filename": doc_file.name,
                    "chunk_index": chunk_idx,
                    "text": chunk[:500],  # Guardar primeros 500 caracteres
                    "full_text": chunk  # Guardar texto completo
                }
            )
            points.append(point)
            next_id += 1
    
    if points:
        print(f"\nSubiendo {len(points)} puntos a Qdrant...")
        # Subir puntos en lotes para evitar problemas de memoria
        batch_size = 100
        for i in tqdm(range(0, len(points), batch_size), desc="Subiendo puntos"):
            batch = points[i:i + batch_size]
            client.upsert(
                collection_name=QDRANT_COLLECTION,
                points=batch
            )
        print(f"✓ Indexación completada: {len(points)} puntos")
    else:
        print("No se pudieron extraer embeddings")

def main():
    if len(sys.argv) < 2:
        print("Uso: python3 index_pdfs.py <directorio_documentos> [--force]")
        print("Ejemplo: python3 index_pdfs.py /home/eugenio/GitHubRepos/seykapro-stm32/Docs/")
        print("         python3 index_pdfs.py /home/eugenio/GitHubRepos/seykapro-stm32/Docs/ --force")
        print("\nFormatos soportados: PDF, Word (.docx), Markdown (.md), HTML (.html), TXT")
        print("\nOpciones:")
        print("  --force: Reindexar todos los documentos (borra índices anteriores)")
        sys.exit(1)
    
    pdf_directory = sys.argv[1]
    force = "--force" in sys.argv
    index_pdfs(pdf_directory, force=force)

if __name__ == "__main__":
    main()
