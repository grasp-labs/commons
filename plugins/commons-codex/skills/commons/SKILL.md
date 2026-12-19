---
name: commons
description: Entry point for AI Commons (Grasp DaaS). Platform map, environments, login and tokens, Commons MCP setup, error codes, and which commons-* skill to load next. Use for any Commons question or task, or when Commons MCP tools fail to connect.
---

# AI Commons

**1 IdP, 14 services, 4 compute blocks (clone, workflow, pipeline, agent), 22 tools.** Every tenant is
isolated; every request carries a JWT; every action is checked by IAM.

## Environments

| | prod (default) | dev (explicit) |
|---|---|---|
| APIs | `https://grasp-daas.com/api/{svc}/{v}` | `https://grasp-daas.com/api/{svc}-dev/{v}` |
| IdP | `https://auth.grasp-daas.com` | `https://auth-dev.grasp-daas.com` |
| MCP | `https://grasp-daas.com/api/ai-gateway/v1/mcp` | `https://grasp-daas.com/api/ai-gateway-dev/v1/mcp` |
| App | `https://aic-project.com` | `https://dev.aic-project.com` |

Versions: `config/v3`, `file/v2`, all others `v1`. OpenAPI docs at `<base>/docs/`.
Use **prod** unless the user explicitly selects dev. Production writes still
require the effect to be stated and the user to approve it.

## Two ways in

1. **MCP tools** (preferred). In Claude Code the plugin connects the `commons` MCP server; tools
   appear as `mcp__plugin_commons_commons__<tool>`. The Codex plugin connects through the local AIC session; portable skills alone do not connect MCP. Cursor connects it as in book chapter 7. Governed by tenant profile + IAM + audit. Load `commons-tools`.
2. **REST** with `curl` and `Authorization: Bearer $COMMONS_JWT`, for things tools do not cover.
   Use the variable; never print, echo or log its value.

## Setup (the user does this in their own terminal, never in chat)

For the Codex plugin, use the installed AIC CLI: `aic login --env prod`, then
`python3 install.py codex --plugin` from the Commons package. Restart the client.
The client invokes `commons-mcp-headers` privately; agents must never run it or
read its output or session cache. The following keychain setup is for Claude
and the existing manual REST/Cursor setup. Client prompts and hooks do not
replace IAM or gateway data-access enforcement.

1. Get an OAuth client (`client_id`, `client_secret`) for your tenant from the platform team.
   Prefer a dedicated, least-privilege client for the agent (`commons-safety`).
2. Store it in the OS keychain (prompts for the value; nothing lands in shell history):

   ```bash
   # macOS
   security add-generic-password -s commons-prod -a client_id -w
   security add-generic-password -s commons-prod -a client_secret -w
   # Linux (libsecret)
   secret-tool store --label commons-prod service commons-prod account client_id
   secret-tool store --label commons-prod service commons-prod account client_secret
   ```

   Or export `COMMONS_PROD_CLIENT_ID` / `COMMONS_PROD_CLIENT_SECRET`.
3. In Claude Code: `/plugin` → `commons` → configure the environment and `data_access`. `/mcp` must
   show `commons` connected. Tokens refresh automatically. With portable skills only, Cursor or
   Codex still needs the MCP setup in book chapter 7. Keep tool approvals on; those clients have no Commons guard hook.
4. For REST in a session, start the agent from a shell that ran
   `export COMMONS_JWT=$(<plugin dir>/scripts/auth.sh --token prod)` (valid 1 h).

Agents must never run `auth.sh`, read the keychain, or ask for a secret; in Claude Code the guard
hook blocks it.

## Identity

Token claims: `iss` (IdP), `sub` (email or client_id), `cls` (`user`|`app`), `rsc`
(`<tenant_uuid>:<tenant_name>`), `exp`. The token carries **no permissions**; IAM decides per request.
People log in via SSO (`{IdP}/oidc/authorize`, PKCE). Machines use `client_credentials` at
`{IdP}/oauth/token/` (1 h, no refresh token).

## Skill map

| Task | Skill |
|---|---|
| Keep data and secrets safe with agents | `commons-safety` |
| Use the 22 tools | `commons-tools` |
| Permissions, groups, policies | `commons-iam` |
| Secrets | `commons-vault` |
| Any configuration, schedules | `commons-config` |
| Run a block now | `commons-message` |
| Webhooks from source systems | `commons-ingress` |
| SQL over the datalake | `commons-fetch` |
| Files and documents | `commons-file` |
| Job status, key/value state | `commons-state` |
| Knowledge graph, retrieval | `commons-knowledge-graph` |
| LLM, MCP, AI policy | `commons-ai-gateway` |
| Build bronze → silver → gold (pipeline / Prism / Facet) | `commons-datalake` |
| Build a workflow DAG | `commons-workflow` |
| Copy provider datasets (clone) | `commons-clone` |
| Author a provider / protocol plugin | `commons-provider` |
| Build a Microsoft Copilot agent | `commons-copilot-agent` |
| Ask natural-language questions over data | `commons-talk-to-data` |
| Publish playbooks, courses, books | `commons-publish` |

## How it fits

```text
IdP ──JWT──► every API ──► IAM decides (default deny, deny wins)
config ─► message / ingress / scheduler ─► Kafka ─► dispatchers ─► clone | workflow | pipeline
                                                                   └─► state (cb-job), datalake (S3) ─► fetch
ai-gateway ─► tools ─► config | file | state | knowledge-graph | fetch | vault (metadata) | iam
```

## Errors

| Code | Meaning | Do |
|---|---|---|
| 401 | Token missing, expired or wrong env | Reconnect `/mcp`; check `iss` matches the env |
| 403 | IAM deny for `{service}:{operationId}` | `commons-iam`: check effective policies |
| 404 | Missing, or owned by another tenant | Check the id and tenant |
| 409 | Duplicate or version conflict | Re-read, then retry |
| 422 | Validation | Call `schema` for the path |
| 429 / -32000 | Rate limit | Wait `retryAfter` |
| 503 | IAM or backing service down | Retry later |

Look things up rather than guess: the OpenAPI docs at `<base>/docs/` and the book at
`book/ai-commons.pdf` in ds-file.
