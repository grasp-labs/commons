---
title: Connect Claude
---
# Connect Claude

**Claude Code**: install the `commons` plugin (Book of Commons, chapter 8). It
connects the server, refreshes tokens from your keychain, and adds the skills
and the data-safety guard. Read its `commons-safety` skill first. In a session,
`/mcp` shows the server.

Without the plugin:

```bash
claude mcp add --transport http commons \
  {{API}}/ai-gateway{{ENV}}/v1/mcp \
  --header "Authorization: Bearer $COMMONS_JWT"
```

**Claude Desktop** needs the `mcp-remote` bridge; the book has the config.

**Microsoft Copilot Studio**: take the course *How to build agents*.
