"""
Tests for the MCP server
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock


def test_imports():
    """Test that all modules can be imported."""
    from qdrant_gemini_mcp import server
    from qdrant_gemini_mcp import index_pdfs
    from qdrant_gemini_mcp import search_qdrant
    
    assert server is not None
    assert index_pdfs is not None
    assert search_qdrant is not None


@pytest.mark.asyncio
async def test_server_initialization():
    """Test that the server can be initialized."""
    from qdrant_gemini_mcp.server import server
    
    assert server is not None
    assert server.name == "qdrant-gemini"


def test_get_embedding_mock():
    """Test embedding generation with mock."""
    from qdrant_gemini_mcp.server import get_embedding
    
    with patch('google.generativeai.embed_content') as mock_embed:
        mock_embed.return_value = {'embedding': [0.1] * 768}
        
        result = get_embedding("test query")
        
        assert result is not None
        assert len(result) == 768
        mock_embed.assert_called_once()


def test_chunk_text():
    """Test text chunking functionality."""
    from qdrant_gemini_mcp.index_pdfs import chunk_text
    
    text = "a" * 2500
    chunks = chunk_text(text, chunk_size=1000, overlap=200)
    
    assert len(chunks) > 1
    # Check overlap
    assert chunks[0][-200:] == chunks[1][:200]


# Add more tests as needed
