# 🚀 Quick Start Guide

Get your Qdrant-Gemini MCP server up and running in 5 minutes!

## Prerequisites Checklist

- [ ] Python 3.10+ installed
- [ ] Qdrant running (Docker or cloud)
- [ ] Gemini API key obtained
- [ ] Documents ready to index (PDF, Word, Markdown, HTML, or TXT)

## Step 1: Get Your API Key

Visit: https://makersuite.google.com/app/apikey

Click "Create API Key" and copy it.

## Step 2: Configure Environment

Edit `.env` file:

```bash
nano .env
```

Replace `your_gemini_api_key_here` with your actual API key.

## Step 3: Start Qdrant (if local)

```bash
docker run -d -p 6333:6333 --name qdrant qdrant/qdrant
```

Verify it's running:
```bash
curl http://localhost:6333
```

## Step 4: Activate Virtual Environment

```bash
cd /home/eugenio/GitHubRepos/qdrant-gemini-mcp
source venv/bin/activate
```

## Step 5: Index Your Documents

Index documents in multiple formats (PDF, Word, Markdown, HTML, TXT):

```bash
qdrant-gemini-index /path/to/your/documents/
```

Example:
```bash
qdrant-gemini-index ~/Documents/STM32/manuals/
```

The indexer will automatically detect and process all supported file formats. Wait for indexing to complete - you'll see progress bars for each document.

## Step 6: Test the Search

```bash
qdrant-gemini-search "your search query"
```

Example:
```bash
qdrant-gemini-search "STM32 timer configuration"
```

## Step 7: Configure VS Code MCP

The MCP configuration has been added to `~/.config/Code/User/mcp.json`.

**Important:** Update the `GEMINI_API_KEY` in the config:

```bash
nano ~/.config/Code/User/mcp.json
```

Find the `qdrant-gemini` section and replace `your_gemini_api_key_here`.

## Step 8: Restart VS Code

Close and reopen VS Code to load the new MCP server.

## Step 9: Test in VS Code

1. Open GitHub Copilot Chat
2. Type: `@qdrant-gemini search for STM32 clock configuration`
3. The server should return relevant documentation chunks!

## Troubleshooting

### Command not found

Make sure virtual environment is activated:
```bash
source venv/bin/activate
```

### Connection refused to Qdrant

Check if Qdrant is running:
```bash
docker ps | grep qdrant
```

If not running:
```bash
docker start qdrant
```

### Invalid API key

Check your `.env` file has the correct Gemini API key.

### No results found

Index some PDFs first:
```bash
qdrant-gemini-index /path/to/pdfs/
```

### MCP server not showing in VS Code

1. Check `~/.config/Code/User/mcp.json` has correct paths
2. Restart VS Code
3. Check VS Code logs: View → Output → Select "MCP" from dropdown

## Next Steps

- Read the full [README.md](README.md) for advanced usage
- Check out the [examples](examples/) directory
- Configure custom chunking parameters
- Set up CI/CD for automatic indexing

## Common Use Cases

### Index documentation for a project

```bash
qdrant-gemini-index ~/projects/myproject/docs/
```

### Search from command line

```bash
qdrant-gemini-search "how to setup authentication"
```

### Reindex everything

```bash
qdrant-gemini-index ~/projects/myproject/docs/ --force
```

### Check what's indexed

```bash
python -c "
from qdrant_client import QdrantClient
client = QdrantClient(url='http://localhost:6333')
info = client.get_collection('proyecto-stm32')
print(f'Total indexed chunks: {info.points_count}')
"
```

## Support

Having issues? Check:
- [README.md](README.md) - Full documentation
- [GitHub Issues](https://github.com/EugenioSerrano/qdrant-gemini-mcp/issues) - Report bugs
- Server logs in VS Code Output panel

Happy searching! 🎉
