# ToppGene MCP - TSV Output Feature

## What Changed

The MCP server now **ALWAYS generates a TSV file** with enrichment results, regardless of output format.

## Why TSV?

The TSV file enables:
- **Code execution**: Agent can load and analyze with pandas
- **Subsequent analysis**: Filter, sort, visualize results programmatically
- **Data export**: Standard format for other tools
- **Complete data**: All enrichment results in structured format

## Output Structure

Every analysis returns:
```
**TSV File Generated:** `/path/to/toppgene-mcp-server/outputs/toppgene_enrichment_20241018_150523.tsv`
This file contains all enrichment results in tab-separated format for further analysis.

---

[Normal text output - concise/detailed, markdown/json]
```

## TSV File Format

Columns:
- `Category` - Enrichment category (Pathway, Disease, etc.)
- `Term_ID` - Term identifier (e.g., hsa05200, DOID:1612)
- `Term_Name` - Human-readable term name
- `PValue` - Raw p-value
- `QValue_FDR` - FDR-corrected q-value
- `QValue_Bonferroni` - Bonferroni-corrected q-value
- `Genes_In_Term` - Total genes in this term
- `Genes_In_Query` - Genes in your query
- `Genes_Overlap` - Overlap between term and query
- `Gene_Symbols` - Comma-separated gene symbols in overlap

## Usage Example

### Step 1: Run Analysis
```
User: "Analyze TP53, BRCA1, EGFR for pathways"

Claude calls toppgene_enrichment_analysis()

Output:
**TSV File Generated:** `/path/to/toppgene-mcp-server/outputs/toppgene_enrichment_20241018_150523.tsv`

[concise text output...]
```

### Step 2: Further Analysis with Code
```
User: "Load that TSV and show me the top 10 pathways by FDR q-value"

Claude uses code execution:

import pandas as pd

df = pd.read_csv('/path/to/toppgene-mcp-server/outputs/toppgene_enrichment_20241018_150523.tsv', sep='\t')
pathways = df[df['Category'] == 'Pathway'].nsmallest(10, 'QValue_FDR')
print(pathways[['Term_Name', 'QValue_FDR', 'Genes_Overlap']])
```

### Step 3: Visualization
```
User: "Create a bar plot of the top pathways"

Claude uses code execution:

import matplotlib.pyplot as plt

top = pathways.head(10)
plt.barh(top['Term_Name'], -np.log10(top['QValue_FDR']))
plt.xlabel('-log10(FDR q-value)')
plt.title('Top Enriched Pathways')
plt.tight_layout()
plt.savefig('/path/to/toppgene-mcp-server/outputs/pathway_enrichment.png')
```

## Benefits

**Separation of Concerns:**
- **Text output**: Immediate interpretation by AI
- **TSV file**: Programmatic analysis and visualization

**Workflow:**
1. Get quick insights from text (concise mode)
2. Dive deeper with code execution on TSV
3. Create custom visualizations
4. Filter/sort as needed
5. Compare multiple analyses

**No Configuration Needed:**
- TSV is ALWAYS generated
- Automatic timestamp naming
- Saved to `/mnt/user-data/outputs/`
- Agent can immediately use it

## Quick Start

Just use the server normally:

```bash
# Install
pip install -r requirements.txt

# Configure Claude Desktop
{
  "mcpServers": {
    "toppgene": {
      "command": "python",
      "args": ["/absolute/path/to/toppgene_mcp.py"]
    }
  }
}

# Use
"Analyze genes: TP53, BRCA1, EGFR"
```

The TSV file is automatically generated in `<project>/outputs/` and the agent can use it for further analysis!
