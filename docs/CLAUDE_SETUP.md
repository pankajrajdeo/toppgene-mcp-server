# Using ToppGene MCP Server with Claude

## Claude Desktop App Setup (Recommended)

### Step 1: Install Claude Desktop App
Download and install Claude Desktop from: https://claude.ai/download

### Step 2: Configure MCP Server

1. **Find your Claude config directory:**
   - macOS: `~/Library/Application Support/Claude/`
   - Create the directory if it doesn't exist:
     ```bash
     mkdir -p ~/Library/Application\ Support/Claude/
     ```

2. **Create or edit the MCP config file:**
   ```bash
   nano ~/Library/Application\ Support/Claude/claude_desktop_config.json
   ```

3. **Add this configuration (update the absolute path to match your clone):**
  ```json
  {
    "mcpServers": {
      "toppgene": {
        "command": "python3",
        "args": ["/absolute/path/to/toppgene-mcp-server/toppgene_mcp.py"]
      }
    }
  }
  ```

4. **Save and restart Claude Desktop**

5. **Verify the connection:**
   - Open Claude Desktop
   - Look for a 🔌 hammer/tool icon in the bottom right
   - Click it to see available MCP servers
   - You should see "toppgene" listed with the enrichment analysis tool

### Step 3: Use with Claude

Now you can ask Claude things like:

- "Analyze these genes using ToppGene: TP53, BRCA1, EGFR, MYC"
- "What pathways are enriched in genes SOX2, NANOG, POU5F1?"
- "Find disease associations for CFTR, BRCA1, BRCA2"

Claude will automatically use your ToppGene MCP server to perform the analysis!

---

## Option 2: Use Via API (For Web/Programmatic Access)

The web version of Claude doesn't support MCP directly, but you can:

### A. Use the LangChain Agent (Already Created!)

```bash
python test_agent.py
```

This gives you a programmatic way to interact with ToppGene via OpenAI's API.

### B. Create an API Endpoint

If you want to expose your MCP server as a web API, you can run it in HTTP mode:

```python
# In toppgene_mcp.py, change the last line to:
if __name__ == "__main__":
    mcp.run(transport="streamable-http")  # Instead of default stdio
```

Then access it via HTTP at `http://localhost:8000/mcp`

---

## Option 3: Use with Other MCP Clients

Your MCP server works with any MCP-compatible client:

### Cursor IDE
Add to Cursor settings:
```json
{
  "mcpServers": {
    "toppgene": {
      "command": "python3",
      "args": ["/absolute/path/to/toppgene-mcp-server/toppgene_mcp.py"]
    }
  }
}
```

### Continue.dev
Similar configuration in Continue settings.

---

## Quick Test

To verify your MCP server is working before connecting to Claude:

```bash
# Test the server directly
python toppgene_mcp.py

# Test via the LangChain agent
python test_agent.py
```

---

## Troubleshooting

### Claude Desktop doesn't show the tool
1. Check config file location and syntax (must be valid JSON)
2. Restart Claude Desktop completely
3. Check that Python path is correct
4. Ensure all dependencies are installed in your environment

### Permission issues
```bash
chmod +x /absolute/path/to/toppgene-mcp-server/toppgene_mcp.py
```

### Python environment issues
Make sure to use the full path to Python if using a virtual environment:
```json
{
  "command": "/path/to/.venv/bin/python",
  "args": ["/absolute/path/to/toppgene-mcp-server/toppgene_mcp.py"]
}
```
