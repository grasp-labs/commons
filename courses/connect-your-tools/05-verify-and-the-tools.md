---
title: Verify, then use the tools
---
# Verify, then use the tools

Ask your assistant: *"List what is under /config."*

| You see | Meaning |
|---|---|
| `401` | Token missing or expired |
| `Unknown tool` | Tool not granted to your tenant |
| `retryAfter` | Rate limit; wait and retry |
| `isError: true` | The tool ran, but IAM or the input rejected it |

**The 22 tools**

- **Files**: `ls` `cat` `find` `grep` `write` `rm`
- **Data**: `query` `text_to_sql` `schema` `preview` `info`
- **Compute**: `run` `status`
- **Media**: `inspect` `extract` `transcribe` `frames` `plot` `report` `export` `generate_image`
- **Web**: `websearch`

Only `write`, `rm`, `run`, `frames`, `generate_image` and `export` change anything.
Experiment in dev first.
