#!/usr/bin/env python3
"""
Servidor MCP para buscar en Qdrant usando embeddings de Gemini.
"""

import os
import sys
import asyncio
from typing import Any
from dotenv import load_dotenv
import google.generativeai as genai
from qdrant_client import QdrantClient
from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# Cargar variables de entorno
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "proyecto-stm32")
DOCUMENTS_DIRECTORY = os.getenv("DOCUMENTS_DIRECTORY", "")

if not GEMINI_API_KEY:
    print("Error: GEMINI_API_KEY no está configurada", file=sys.stderr)
    sys.exit(1)

# Configurar Gemini
genai.configure(api_key=GEMINI_API_KEY)

# Conectar a Qdrant
client = QdrantClient(url=QDRANT_URL)

# Crear servidor MCP
server = Server("qdrant-gemini")

def get_embedding(text: str) -> list[float] | None:
    """Obtiene el embedding de un texto usando Gemini."""
    try:
        result = genai.embed_content(
            model="models/text-embedding-004",
            content=text
        )
        return result['embedding']
    except Exception as e:
        print(f"Error obteniendo embedding: {e}", file=sys.stderr)
        return None

def index_documents(directory: str = None, force: bool = False) -> dict[str, Any]:
    """Indexa documentos PDFs en Qdrant."""
    from .index_pdfs import index_pdfs, ensure_collection_exists
    
    # Usar directorio configurado si no se proporciona uno
    if not directory:
        directory = DOCUMENTS_DIRECTORY
    
    if not directory:
        return {
            "success": False,
            "error": "No se especificó directorio. Configure DOCUMENTS_DIRECTORY o proporcione uno."
        }
    
    if not os.path.exists(directory):
        return {
            "success": False,
            "error": f"El directorio no existe: {directory}"
        }
    
    try:
        # Asegurar que la colección existe
        ensure_collection_exists()
        
        # Indexar PDFs
        from pathlib import Path
        pdf_files = list(Path(directory).glob("*.pdf"))
        
        if not pdf_files:
            return {
                "success": False,
                "error": f"No se encontraron PDFs en: {directory}"
            }
        
        # Realizar indexación (esto llamará a la función del módulo index_pdfs)
        index_pdfs(directory, force=force)
        
        return {
            "success": True,
            "message": f"Indexación completada exitosamente",
            "directory": directory,
            "pdfs_found": len(pdf_files),
            "force": force
        }
    
    except Exception as e:
        return {
            "success": False,
            "error": f"Error durante la indexación: {str(e)}"
        }

def search_qdrant(query: str, limit: int = 5) -> dict[str, Any]:
    """Busca en Qdrant usando embeddings de Gemini."""
    try:
        # Verificar que la colección existe
        collection_info = client.get_collection(QDRANT_COLLECTION)
        
        if collection_info.points_count == 0:
            return {
                "success": False,
                "error": "La colección está vacía. Indexa PDFs primero."
            }
        
        # Obtener embedding de la consulta
        query_embedding = get_embedding(query)
        
        if query_embedding is None:
            return {
                "success": False,
                "error": "Error obteniendo embedding de la consulta"
            }
        
        # Buscar en Qdrant
        search_result = client.search(
            collection_name=QDRANT_COLLECTION,
            query_vector=query_embedding,
            limit=limit
        )
        
        if not search_result:
            return {
                "success": True,
                "results": [],
                "message": "No se encontraron resultados"
            }
        
        # Formatear resultados
        results = []
        for result in search_result:
            results.append({
                "score": float(result.score),
                "filename": result.payload.get('filename', 'N/A'),
                "chunk_index": result.payload.get('chunk_index', 'N/A'),
                "text": result.payload.get('full_text', result.payload.get('text', ''))
            })
        
        return {
            "success": True,
            "query": query,
            "total_points": collection_info.points_count,
            "results": results
        }
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@server.list_tools()
async def handle_list_tools() -> list[Tool]:
    """Lista las herramientas disponibles."""
    return [
        Tool(
            name="search-docs",
            description="Busca información en la documentación indexada en Qdrant usando embeddings de Gemini. Devuelve los fragmentos más relevantes de los documentos.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "La consulta de búsqueda (ej: 'configuración de reloj STM32', 'uso de timers', 'DMA examples')"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Número máximo de resultados a devolver (por defecto: 5)",
                        "default": 5
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="index-documents",
            description="Indexa documentos PDF nuevos en Qdrant (indexación incremental). Solo procesa PDFs que aún no han sido indexados. Usa DOCUMENTS_DIRECTORY configurado o especifica un directorio diferente.",
            inputSchema={
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "Directorio con PDFs a indexar (opcional si DOCUMENTS_DIRECTORY está configurado)"
                    }
                },
                "required": []
            }
        ),
        Tool(
            name="reindex-documents",
            description="Reindexación completa: BORRA toda la base de datos actual y vuelve a indexar todos los documentos desde cero. Usar con precaución. Útil cuando actualizas documentos existentes o quieres empezar de nuevo.",
            inputSchema={
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "Directorio con PDFs a indexar (opcional si DOCUMENTS_DIRECTORY está configurado)"
                    },
                    "confirm": {
                        "type": "boolean",
                        "description": "REQUERIDO: Debe ser true para confirmar que quieres borrar toda la base de datos",
                        "default": False
                    }
                },
                "required": ["confirm"]
            }
        )
    ]

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Maneja las llamadas a las herramientas."""
    if name == "search-docs":
        query = arguments.get("query", "")
        limit = arguments.get("limit", 5)
        
        if not query:
            return [TextContent(
                type="text",
                text="Error: Se requiere una consulta"
            )]
        
        # Realizar búsqueda
        result = search_qdrant(query, limit)
        
        if not result["success"]:
            return [TextContent(
                type="text",
                text=f"Error: {result.get('error', 'Error desconocido')}"
            )]
        
        # Formatear respuesta
        if not result.get("results"):
            return [TextContent(
                type="text",
                text=f"No se encontraron resultados para: '{query}'"
            )]
        
        response_lines = [
            f"Resultados para: '{query}'",
            f"Total de documentos indexados: {result['total_points']}",
            f"Mostrando {len(result['results'])} resultado(s):\n",
            "=" * 80
        ]
        
        for i, res in enumerate(result["results"], 1):
            response_lines.extend([
                f"\n[{i}] Score: {res['score']:.4f}",
                f"Archivo: {res['filename']}",
                f"Chunk: {res['chunk_index']}",
                f"\nContenido:",
                f"{res['text'][:500]}..." if len(res['text']) > 500 else res['text'],
                "-" * 80
            ])
        
        return [TextContent(
            type="text",
            text="\n".join(response_lines)
        )]
    
    elif name == "index-documents":
        directory = arguments.get("directory", "")
        
        # Realizar indexación incremental (sin force)
        result = index_documents(directory if directory else None, force=False)
        
        if not result["success"]:
            return [TextContent(
                type="text",
                text=f"❌ Error en la indexación:\n{result.get('error', 'Error desconocido')}"
            )]
        
        response_lines = [
            "✅ Indexación incremental completada!",
            "",
            f"📁 Directorio: {result['directory']}",
            f"📄 PDFs encontrados: {result['pdfs_found']}",
            f"📊 Modo: Incremental (solo documentos nuevos)",
            "",
            "Los documentos nuevos han sido procesados y están listos para búsqueda.",
            "",
            "💡 Tip: Si actualizaste documentos existentes, usa 'reindex-documents' en su lugar."
        ]
        
        return [TextContent(
            type="text",
            text="\n".join(response_lines)
        )]
    
    elif name == "reindex-documents":
        directory = arguments.get("directory", "")
        confirm = arguments.get("confirm", False)
        
        # Verificar confirmación
        if not confirm:
            return [TextContent(
                type="text",
                text="⚠️ ADVERTENCIA: Esta acción BORRARÁ toda la base de datos actual.\n\n"
                     "Para confirmar, debes pasar 'confirm: true' en los argumentos.\n\n"
                     "Ejemplo: reindex-documents con confirm=true\n\n"
                     "Esta operación:\n"
                     "- Eliminará todos los documentos indexados\n"
                     "- Volverá a indexar desde cero\n"
                     "- No se puede deshacer"
            )]
        
        # Realizar reindexación completa (con force=True)
        result = index_documents(directory if directory else None, force=True)
        
        if not result["success"]:
            return [TextContent(
                type="text",
                text=f"❌ Error en la reindexación:\n{result.get('error', 'Error desconocido')}"
            )]
        
        response_lines = [
            "🔄 Reindexación completa exitosa!",
            "",
            f"📁 Directorio: {result['directory']}",
            f"📄 PDFs procesados: {result['pdfs_found']}",
            f"� Modo: Reindexación completa (todos los documentos)",
            "",
            "⚠️ La base de datos anterior fue eliminada.",
            "✅ Todos los documentos han sido reindexados desde cero.",
            "",
            "Los documentos están listos para búsqueda."
        ]
        
        return [TextContent(
            type="text",
            text="\n".join(response_lines)
        )]
    
    return [TextContent(
        type="text",
        text=f"Herramienta desconocida: {name}"
    )]

async def main():
    """Función principal del servidor."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="qdrant-gemini",
                server_version="0.1.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={}
                )
            )
        )

if __name__ == "__main__":
    asyncio.run(main())
