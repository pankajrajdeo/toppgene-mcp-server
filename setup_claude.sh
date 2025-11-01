#!/bin/bash
# Setup script for connecting ToppGene MCP server to Claude Desktop

set -euo pipefail

echo "🧬 ToppGene MCP Server - Claude Desktop Setup"
echo "=============================================="

# Determine paths
CLAUDE_CONFIG_DIR="$HOME/Library/Application Support/Claude"
CLAUDE_CONFIG_FILE="$CLAUDE_CONFIG_DIR/claude_desktop_config.json"
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
SERVER_PATH="$PROJECT_DIR/toppgene_mcp.py"

# Choose Python interpreter (override by exporting PYTHON_CMD)
PYTHON_CMD="${PYTHON_CMD:-python3}"
if [ -x "$PROJECT_DIR/.venv/bin/python" ]; then
    PYTHON_CMD="$PROJECT_DIR/.venv/bin/python"
elif [ -x "$PROJECT_DIR/venv/bin/python" ]; then
    PYTHON_CMD="$PROJECT_DIR/venv/bin/python"
fi

echo "📁 Project directory: $PROJECT_DIR"
echo "🐍 Python command: $PYTHON_CMD"
echo "🔌 Claude config directory: $CLAUDE_CONFIG_DIR"

# Create Claude config directory if it doesn't exist
if [ ! -d "$CLAUDE_CONFIG_DIR" ]; then
    echo "📂 Creating Claude config directory..."
    mkdir -p "$CLAUDE_CONFIG_DIR"
    echo "✅ Directory created"
else
    echo "✅ Claude config directory exists"
fi

# Backup existing config if present
if [ -f "$CLAUDE_CONFIG_FILE" ]; then
    echo "⚠️  Existing config file found"
    BACKUP_FILE="$CLAUDE_CONFIG_FILE.backup.$(date +%Y%m%d_%H%M%S)"
    echo "💾 Creating backup: $BACKUP_FILE"
    cp "$CLAUDE_CONFIG_FILE" "$BACKUP_FILE"
    echo "✅ Backup created"
fi

# Create the config file
echo "📝 Writing Claude desktop config..."
cat > "$CLAUDE_CONFIG_FILE" <<EOF
{
  "mcpServers": {
    "toppgene": {
      "command": "$PYTHON_CMD",
      "args": [
        "$SERVER_PATH"
      ]
    }
  }
}
EOF

echo "✅ Config file created"
echo ""
echo "📄 Config file contents:"
cat "$CLAUDE_CONFIG_FILE"
echo ""
echo "=============================================="
echo "✅ Setup complete!"
echo ""
echo "📋 Next steps:"
echo "1. If Claude Desktop is running, restart it completely"
echo "2. Open Claude Desktop"
echo "3. Look for the 🔌 tool icon in the bottom right"
echo "4. You should see 'toppgene' listed"
echo "5. Try asking Claude: 'Analyze these genes: TP53, BRCA1, EGFR'"
echo ""
echo "🔧 Troubleshooting:"
echo "- Config file location: $CLAUDE_CONFIG_FILE"
echo "- If tools don't appear, check Claude Desktop logs"
echo "- Ensure Python and dependencies are installed in the interpreter shown above"
echo ""
echo "📚 For more info, see: docs/CLAUDE_SETUP.md"

