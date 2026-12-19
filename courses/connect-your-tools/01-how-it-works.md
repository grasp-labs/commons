---
title: How it works
---
# Your model, our governed tools

The AI gateway is an **MCP server**. Connect Cursor or Claude to it and their
own model calls your tenant's tools.

- No gateway model runs on this path. The gateway enforces your tenant's
  **allowed tools**, rate limits and audit, then forwards **your token** to the
  tools.
- Every call runs **as you**: IAM decides what you may read and change.
- Approval questions belong to the AIC app's own chat. Over MCP, what your
  tenant allows is decided by its allowed tools and your IAM grants.

| | URL |
|---|---|
| MCP | `{{API}}/ai-gateway{{ENV}}/v1/mcp` |
| Token | `{{IDP}}/oauth/token/` |

By the end you will have Commons connected and verified.
