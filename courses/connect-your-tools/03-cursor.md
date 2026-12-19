---
title: Connect Cursor
---
# Connect Cursor

Add Commons to `~/.cursor/mcp.json` (all projects) or `.cursor/mcp.json` (one
project):

```json
{
  "mcpServers": {
    "commons": {
      "url": "{{API}}/ai-gateway{{ENV}}/v1/mcp",
      "headers": { "Authorization": "Bearer ${env:COMMONS_JWT}" }
    }
  }
}
```

Start Cursor from a shell where `COMMONS_JWT` is set. In **Settings → MCP**,
`commons` should be green with its tools listed.

For the Commons skills in Cursor, run `python3 install.py cursor` from the
`commons` repository.
