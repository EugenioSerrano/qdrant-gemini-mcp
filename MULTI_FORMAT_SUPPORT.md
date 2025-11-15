# 📄 Multi-Format Document Support

## Overview

The Qdrant-Gemini MCP server now supports indexing and searching multiple document formats, not just PDFs. All document processing happens locally - only the embedding generation requires an internet connection to the Gemini API.

## Supported Formats

| Format | Extensions | Library Used | Description |
|--------|------------|--------------|-------------|
| **PDF** | `.pdf` | pypdf | Portable Document Format |
| **Word** | `.docx` | python-docx | Microsoft Word documents |
| **Markdown** | `.md`, `.markdown` | markdown | Markdown files |
| **HTML** | `.html`, `.htm` | beautifulsoup4 + lxml | Web pages and HTML files |
| **Text** | `.txt` | built-in | Plain text files |

## Architecture

### document_extractors.py

New module that provides unified text extraction across all formats:

```python
from document_extractors import extract_text, get_supported_extensions

# Extract text from any supported format
text = extract_text("path/to/document.docx")

# Get list of supported extensions
extensions = get_supported_extensions()
# Returns: ['.pdf', '.docx', '.md', '.markdown', '.html', '.htm', '.txt']
```

### Format-Specific Extractors

Each format has its own extraction function:

- `extract_from_pdf(file_path)` - Uses pypdf's PdfReader
- `extract_from_docx(file_path)` - Uses python-docx's Document
- `extract_from_markdown(file_path)` - Converts markdown to plain text
- `extract_from_html(file_path)` - Uses BeautifulSoup to extract text from HTML
- `extract_from_txt(file_path)` - Direct UTF-8 text reading

### Automatic Format Detection

The `extract_text()` function automatically detects the file format based on its extension and calls the appropriate extractor.

## Usage

### Indexing Mixed Documents

You can now place documents of different formats in the same directory:

```bash
documents/
├── manual.pdf
├── readme.md
├── notes.txt
├── report.docx
└── webpage.html
```

Then index them all at once:

```bash
qdrant-gemini-index documents/
```

Output:
```
Encontrados 5 documentos
  .pdf: 1 archivo(s)
  .md: 1 archivo(s)
  .txt: 1 archivo(s)
  .docx: 1 archivo(s)
  .html: 1 archivo(s)
```

### MCP Tools

The MCP server exposes the same tools, now with multi-format support:

1. **search-docs** - Search across all indexed documents
2. **index-documents** - Incrementally index new documents (any format)
3. **reindex-documents** - Force complete reindexing (requires confirm=true)

### CLI Usage

The CLI commands remain the same:

```bash
# Index documents
qdrant-gemini-index /path/to/documents/

# Force reindexing
qdrant-gemini-index /path/to/documents/ --force

# Search
qdrant-gemini-search "your query"
```

## Implementation Details

### Text Extraction Quality

Each extractor is optimized for its format:

- **PDF**: Extracts text page by page, maintains paragraph structure
- **Word**: Extracts text from paragraphs, preserves document structure
- **Markdown**: Converts markdown syntax to plain text (headers, lists, emphasis)
- **HTML**: Extracts visible text, removes scripts/styles
- **TXT**: Direct UTF-8 reading with fallback encodings

### Error Handling

If a document cannot be processed, the indexer:
1. Logs a warning message
2. Skips that document
3. Continues processing remaining files

### Chunking Strategy

All extracted text is processed identically:
- Chunk size: 1000 characters
- Overlap: 200 characters
- Preserves context between chunks

## Benefits

### 1. Flexibility
Index diverse document collections without format conversion

### 2. Privacy
All text extraction happens locally - documents never leave your machine

### 3. Simplicity
Single command indexes all formats - no format-specific configuration needed

### 4. Consistency
Same chunking and embedding strategy across all formats ensures consistent search quality

## Dependencies

New libraries added for multi-format support:

```txt
python-docx>=1.0.0    # Word document support
markdown>=3.0.0       # Markdown conversion
beautifulsoup4>=4.12.0  # HTML parsing
lxml>=4.9.0           # Fast XML/HTML parser
```

All dependencies process documents locally without internet access.

## Examples

### Example 1: Technical Documentation

```bash
# Index a mix of technical docs
qdrant-gemini-index ~/projects/docs/
# Contains: API.md, manual.pdf, guide.html, notes.txt

# Search across all formats
qdrant-gemini-search "authentication flow"
```

### Example 2: Research Papers

```bash
# Index research materials
qdrant-gemini-index ~/research/papers/
# Contains: paper1.pdf, paper2.pdf, summary.docx, notes.md

# Find specific concepts
qdrant-gemini-search "machine learning algorithms"
```

### Example 3: Project Documentation

```bash
# Index entire project documentation
qdrant-gemini-index ~/myproject/docs/
# Contains: README.md, CONTRIBUTING.md, API.html, changelog.txt

# Search for specific information
qdrant-gemini-search "getting started"
```

## Testing

Test documents are provided in `test_documents/` (excluded from git):

```bash
# Create test documents
mkdir -p test_documents

# Test indexing
qdrant-gemini-index test_documents/

# Verify all formats were detected
# Should show: .txt, .md, .html files found
```

## Limitations

1. **Word Documents**: Only `.docx` format is supported (not legacy `.doc`)
2. **PDF**: Complex layouts may not extract perfectly
3. **HTML**: Formatting and styling information is lost
4. **Encoding**: Assumes UTF-8 for text files (with fallback to Latin-1)

## Future Enhancements

Potential additions:
- [ ] PowerPoint (.pptx) support
- [ ] Excel (.xlsx) support
- [ ] ODT (OpenDocument) support
- [ ] RTF (Rich Text Format) support
- [ ] Image OCR for PDFs with scanned pages
- [ ] Configurable chunking strategies per format

## Migration from PDF-Only

No migration needed! Your existing indexed PDFs remain unchanged. Simply:

1. Update to the latest version
2. Start adding documents in new formats
3. Index as usual

The system automatically detects and processes all supported formats.
