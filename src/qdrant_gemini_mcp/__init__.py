"""
Qdrant-Gemini MCP Server

MCP server for searching documentation indexed in Qdrant using Gemini embeddings.
"""

__version__ = "0.1.0"
__author__ = "Eugenio Serrano"

from .server import main as server_main
from .index_pdfs import main as index_main
from .search_qdrant import main as search_main

__all__ = ["server_main", "index_main", "search_main"]
