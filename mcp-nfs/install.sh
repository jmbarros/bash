#!/usr/bin/env bash
# Install the NFS MCP server dependencies and show Claude Code config snippet.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "==> Installing Python dependencies..."
pip install -r "$SCRIPT_DIR/requirements.txt"

echo
echo "==> Done. Add the block below to your Claude Code MCP config"
echo "    (~/.claude/claude_desktop_config.json or .claude/mcp.json):"
echo
cat <<JSON
{
  "mcpServers": {
    "nfs-file-copy": {
      "command": "python3",
      "args": ["$SCRIPT_DIR/server.py"],
      "env": {
        "NFS_MOUNT_PATH": "/mnt/nfs"
      }
    }
  }
}
JSON
echo
echo "Change NFS_MOUNT_PATH to the actual path where your NFS share is mounted."
