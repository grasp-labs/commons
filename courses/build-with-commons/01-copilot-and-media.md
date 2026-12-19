---
title: Copilot, files and media
image: assets/copilot-media-flow.png
image_alt: Microsoft Copilot connects through Commons MCP to query data, inspect images and extract PDF text.
---
# Give Copilot governed Commons capabilities

Copilot Studio connects to the Commons gateway `/mcp` endpoint as one MCP
capability, signed in with OAuth. IAM and the tenant LLM profile's tool grants
decide what its users can access.

**Data answers**

`ls /datasets` → `preview {rows: 0}` → Copilot writes the SQL → `query`

**Image understanding**

Upload to DS File (app or File API) → `ls /files/<prefix>` → `inspect /files/<id>`

**Exact PDF text**

Upload the PDF to DS File, then `extract /files/<id>`. Use `inspect` instead when a scanned
PDF has no text layer.

Start in dev, prefer the approved AI Commons MCP connector, and grant only the
tools and paths required by the agent. Direct MCP tool calls follow the same
allow, ask and deny rules as the chat.
