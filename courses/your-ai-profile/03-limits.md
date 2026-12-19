---
title: Limits
---
# Limits

| Setting | What it caps |
|---|---|
| **Rate limit tier** | Requests, tokens and tool calls per minute and per day |
| **Max output tokens** | The length of one answer. Answers cut mid-sentence often mean this is low |
| **Max turns** | Tool-calling rounds per request (default 8) |
| **Reasoning** | Off unless allowed and the model supports it |
| **Mode** | `fast` (no tools), `adaptive` (default), or `auto` if allowed |

Set limits from the work, not from fear: a data analyst needs more turns
than someone asking about policies. Usage is billed to the tenant; watch it
under **Billing → Usage**.
