---
title: Connect more tools
---
# Connect more tools

**External MCP servers** (**Management → AI Gateway → MCP servers**) bring
third-party tools under the same governance:

1. Store the server's credential in the **vault**.
2. Add the server with its HTTPS URL and the vault reference.
3. Allow its tools one by one. Everything else is denied.

They appear to the AI as `mcp_<server>__<tool>`. An IAM rule can allow, ask
about or deny each one.

**Checklist**

- [ ] Allowed and default models chosen, region pinned
- [ ] Only needed tools granted
- [ ] Limits set from the work
- [ ] Approvers chosen, access rules reviewed

Next: **Your first data product**.
