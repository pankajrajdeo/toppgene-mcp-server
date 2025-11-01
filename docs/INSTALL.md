# Installation & Usage

## Install
```bash
pip install -r requirements.txt
```

## Configure Claude Desktop

### macOS
`~/Library/Application Support/Claude/claude_desktop_config.json`

### Windows  
`%APPDATA%\Claude\claude_desktop_config.json`

### Linux
`~/.config/Claude/claude_desktop_config.json`

### Add Config
```json
{
  "mcpServers": {
    "toppgene": {
      "command": "python",
      "args": ["/absolute/path/to/toppgene_mcp.py"]
    }
  }
}
```

**Get absolute path:**
```bash
cd /directory/with/file
pwd
# Use: /output/toppgene_mcp.py
```

## Restart
Completely quit and restart Claude Desktop.

## Use
```
"Analyze genes: TP53, BRCA1, EGFR, MYC, KRAS"
```

## Output

**Every analysis generates:**
1. **TSV file** - Complete results in `<project>/outputs/toppgene_enrichment_TIMESTAMP.tsv`
2. **Text output** - Based on verbosity (concise/detailed) and format (markdown/json)

**TSV file contains:**
- All enrichment results
- Tab-separated format
- Ready for pandas, Excel, further analysis

**Text output options:**
- `verbosity='concise'` (default) - AI-friendly, 500-2000 tokens
- `verbosity='detailed'` - Comprehensive, 2000-10000 tokens
- `response_format='markdown'` (default) - Human-readable
- `response_format='json'` - Structured data

## Example Workflow

```
1. User: "Analyze TP53, BRCA1, EGFR for pathways"
   → Get concise text + TSV file

2. User: "Load that TSV and show top 5 pathways"
   → Claude uses code execution on TSV

3. User: "Plot those pathways"
   → Claude creates visualization from TSV
```

## Files
- `toppgene_mcp.py` - The server
- `requirements.txt` - Dependencies
- `TSV_FEATURE.md` - TSV usage details
- `INSTALL.md` - This file
