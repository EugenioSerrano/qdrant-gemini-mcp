# Qdrant-Gemini MCP Server

MCP (Model Context Protocol) server for searching documentation indexed in Qdrant using Gemini embeddings. Perfect for integrating technical documentation search into AI assistants.

## Features

- 🔍 **Semantic Search**: Search through indexed documents using Gemini's powerful embeddings
- 📚 **Multi-Format Support**: Index PDF, Word (.docx), Markdown, HTML, and TXT documents
- 🚀 **MCP Integration**: Exposes search capabilities via Model Context Protocol
- 🔄 **Incremental Indexing**: Smart indexing that skips already processed documents
- 🎯 **Technical Documentation**: Optimized for technical documentation (works with any documents)
- 🏠 **Local Processing**: Document text extraction happens locally (only embeddings require internet)

## Architecture

This project consists of three main components:

1. **Index Documents** (`index_pdfs.py`): Extracts text from multiple document formats, generates embeddings, and stores them in Qdrant
2. **Search** (`search_qdrant.py`): CLI tool for searching indexed documents
3. **MCP Server** (`server.py`): Exposes search and indexing functionality via MCP for AI assistants

### Supported Document Formats

- **PDF** (.pdf) - Portable Document Format
- **Word** (.docx) - Microsoft Word documents
- **Markdown** (.md, .markdown) - Markdown files
- **HTML** (.html, .htm) - Web pages
- **Text** (.txt) - Plain text files

## Prerequisites

- Python 3.10 or higher
- Qdrant instance (local or cloud)
- Gemini API key

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/EugenioSerrano/qdrant-gemini-mcp.git
cd qdrant-gemini-mcp
```

### 2. Create virtual environment

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -e .
```

For development with testing tools:

```bash
pip install -e ".[dev]"
```

### 4. Configure environment variables

Copy the example environment file and edit it:

```bash
cp .env.example .env
```

Edit `.env` and add your Gemini API key:

```env
GEMINI_API_KEY=your_actual_api_key_here
QDRANT_URL=http://localhost:6333
QDRANT_COLLECTION=proyecto-stm32
```

Get your Gemini API key from: https://makersuite.google.com/app/apikey

### 5. Start Qdrant (if running locally)

Using Docker:

```bash
docker run -p 6333:6333 qdrant/qdrant
```

## Usage

### Indexing Documents

Index all supported documents in a directory (PDF, Word, Markdown, HTML, TXT):

```bash
qdrant-gemini-index /path/to/documents/directory
```

Force reindexing (useful if you want to update existing documents):

```bash
qdrant-gemini-index /path/to/documents/directory --force
```

The indexer will automatically detect and process all supported file formats in the directory.

### Searching from CLI

```bash
qdrant-gemini-search "your search query here"
```

Example:

```bash
qdrant-gemini-search "STM32 clock configuration"
```

### Running as MCP Server

The MCP server can be configured in your MCP client (like Claude Desktop or VS Code):

```json
{
  "mcpServers": {
    "qdrant-gemini": {
      "command": "python",
      "args": [
        "/home/eugenio/GitHubRepos/qdrant-gemini-mcp/src/qdrant_gemini_mcp/server.py"
      ],
      "env": {
        "GEMINI_API_KEY": "your_api_key",
        "QDRANT_URL": "http://localhost:6333",
        "QDRANT_COLLECTION": "proyecto-stm32"
      }
    }
  }
}
```

Or use the installed script:

```bash
qdrant-gemini-server
```

### VS Code MCP Configuration

Add to your `~/.config/Code/User/mcp.json`:

```json
{
  "servers": {
    "qdrant-gemini": {
      "command": "python",
      "args": [
        "-m",
        "qdrant_gemini_mcp.server"
      ],
      "env": {
        "GEMINI_API_KEY": "your_api_key_here",
        "QDRANT_URL": "http://localhost:6333",
        "QDRANT_COLLECTION": "proyecto-stm32"
      },
      "type": "stdio"
    }
  }
}
```

## MCP Tools

The server exposes the following MCP tool:

### `search-stm32-docs`

Search through indexed documentation using semantic search.

**Parameters:**
- `query` (string, required): The search query
- `limit` (integer, optional): Maximum number of results (default: 5)

**Returns:**
- List of relevant document chunks with:
  - Score (relevance)
  - Filename
  - Chunk index
  - Text content

## Development

### Project Structure

```
qdrant-gemini-mcp/
├── src/
│   └── qdrant_gemini_mcp/
│       ├── __init__.py
│       ├── server.py          # MCP server
│       ├── index_pdfs.py      # PDF indexing
│       └── search_qdrant.py   # Search CLI
├── tests/
│   └── test_server.py
├── .env                        # Your environment variables (not in git)
├── .env.example               # Template for environment variables
├── pyproject.toml             # Project configuration
├── requirements.txt           # Dependencies
└── README.md
```

### Running Tests

```bash
pytest
```

With coverage:

```bash
pytest --cov=qdrant_gemini_mcp
```

## How It Works

1. **Indexing Phase**:
   - PDFs are read and text is extracted
   - Text is split into overlapping chunks (1000 chars with 200 overlap)
   - Each chunk is embedded using Gemini's `text-embedding-004` model
   - Embeddings are stored in Qdrant with metadata (filename, chunk index, text)

2. **Search Phase**:
   - Query is embedded using the same Gemini model
   - Qdrant performs cosine similarity search
   - Top K most relevant chunks are returned

3. **MCP Integration**:
   - Server exposes search functionality via Model Context Protocol
   - AI assistants can call the search tool
   - Results are formatted for easy consumption

## Configuration

### Environment Variables

- `GEMINI_API_KEY`: Your Google Gemini API key (required)
- `QDRANT_URL`: Qdrant server URL (default: `http://localhost:6333`)
- `QDRANT_COLLECTION`: Collection name in Qdrant (default: `proyecto-stm32`)

### Embedding Model

The project uses Gemini's `text-embedding-004` model which produces 768-dimensional embeddings.

### Chunking Strategy

- Chunk size: 1000 characters
- Overlap: 200 characters
- This ensures context is preserved across chunk boundaries

## Troubleshooting

### "GEMINI_API_KEY not configured"

Make sure you've created a `.env` file with your API key:

```bash
cp .env.example .env
# Edit .env and add your key
```

### "Collection is empty"

Index some PDFs first:

```bash
qdrant-gemini-index /path/to/pdfs/
```

### Qdrant connection errors

Ensure Qdrant is running:

```bash
docker ps | grep qdrant
```

If not running, start it:

```bash
docker run -p 6333:6333 qdrant/qdrant
```

## License

MIT License - see LICENSE file for details

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Acknowledgments

- Built with [Model Context Protocol](https://modelcontextprotocol.io/)
- Uses [Google Gemini](https://ai.google.dev/) for embeddings
- Powered by [Qdrant](https://qdrant.tech/) vector database
