---
name: "ds-ai-gateway: the AI harness"
slug: ds-ai-gateway
domain: service
description: "How the AI Gateway harness behaves: OpenAI/Anthropic/MCP edges, the resolved LLM profile and its clamps, discover_tools/expand_tool and the working set, allow/ask/deny rules and approvals, plan posture, X-Session-ID, compaction, and rate limits."
when_to_use: "Integrating a client with the gateway, explaining why a tool is missing, a call needs confirmation, a request is refused (401/402/403/409/422), output is cut short, or a confirmation loops; or inspecting a tenant's LLM profile or governance rules."
prefer_skills: []
related_tools: [cat, ls, find, status, info]
examples: []
---

The gateway serves OpenAI chat, Anthropic messages, and MCP under
`/api/mcp/v1`. Clients use stock wire formats.

## The profile

Each request resolves **exactly one** LLM profile for the bearer. None
is 403 `no LLM policy`, two or more is 409, and a rejected token is 401.
Read it with `cat /config/llm/profiles/<uuid>/resolved`. Per request:

- `status` must be active (`policy.inactive`). A closed credit gate is
  402. `region_pin` must admit every place the model may be processed, or the
  gateway returns 422 `policy.region_mismatch`.
- A provider location the gateway does not serve returns 422
  `policy.provider_unavailable`. `eu` admits EU Vertex and bare or `eu.*`
  Bedrock models; `global.*` and ARN Bedrock models satisfy no region pin.
- `model` must be in `allowed_models` by id, name or provider model id,
  otherwise 422 `policy.model_not_allowed`.
- `max_tokens` is clamped to the lower of the model's `max_output_tokens`
  and the profile's `max_output_tokens_default`. If omitted, it gets that
  ceiling. Answers cut mid-sentence often mean a low ceiling.
- `system_prompt_prefix` is prepended, and the profile's `guardrails`
  replace the client's. Reasoning is off unless `allow_reasoning` and the
  model supports it.
- If the config service is down, the request is served without a profile
  and without the harness.

## When the harness runs

The agentic loop engages only when the model `supports_tools`,
`tool_choice` is not `none`, the mode is not `fast`, and the client sent
no `tools[]` (client tools mean client-side execution). Mode comes from
`default_mode`: `fast`, `adaptive` (the default), or `auto` (requires
`allow_auto_mode`; adds `request_more_tools` and `request_reasoning`).
The loop stops at `max_turns`: default 8, and the profile value is a
ceiling. On that stop the reason is `max_turns`.

## Discovery

The model starts with meta-tools, not the catalogue.

- `discover_tools {intent, k}` returns ranked tools, skills and playbooks
  (`type` `tool` | `skill` | `doc`). `k` defaults to 8, capped at 12.
  Summaries only.
- `expand_tool {token}` loads one result. A tool joins the working set, a
  skill becomes callable, and a playbook returns clamped guidance. Tokens
  are single-use and expire after 10 minutes.
- The working set holds 8 tools plus 2 skills and evicts the least
  recently used. Catalogue tools share about 8000 tokens of schema, and a
  tool that alone exceeds this is `tool_too_large`.
- Only active `allowed_tools` grants dispatch. Tenant MCP tools appear as
  `mcp_<slug>__<tool>`. Each tool result is clamped to that tool's
  `max_result_tokens`.
- Past sessions: `recall`, see the `memory` playbook. `remember` /
  `forget` keep up to 30 user facts of at most 300 characters.

## Approvals

The tenant's IAM rules say allow, ask or deny per tool and path
(`tools:invokeTool`; MCP tools `ai-gateway:callMcpTool`). Deny beats ask,
ask beats allow, no rule is a deny. The gateway decides nothing itself.

- **Ask**: the turn ends with a question plus the waiting tool call,
  carrying `approval_ref`: its approval in ds-config
  (`/llm/governance-approval/<id>/`), open 24 hours. Nothing has run.
- A user who may approve replies with an approval phrase as the whole
  message, or answers in the client's approval card. The next request
  runs the call as the requester. Changed arguments are asked about again.
- "Don't ask again" is a consent: it skips later questions, except where
  a rule asks every time. A skill asks once for all its steps.
- An app or agent never approves.

Usual rules: `write`, `rm` and `run` ask; changes to `/config/llm/**`,
`/config/billing/**` and `/vault` ask every time.

## Client contract

- **`X-Session-ID`**: one stable UUID per conversation. Without it every
  request is a new session, so there is no working-set reuse, a
  consent for the conversation does not hold, and recall hits do not join to transcripts.
- Store and replay assistant messages verbatim, tool calls included.
  Dropping or re-serialising them makes the confirmation loop forever.
- `X-DS-Posture: plan` makes the run propose instead of act: no mutation
  is dispatched, and `propose_plan` is offered. It is refused
  (`posture.harness_bypassed`) when the harness would not run, and an
  unknown value is `posture.unsupported`.
- `X-DS-Progress` sets the streaming progress detail.
- Replies are verified: see `verification`. Compaction: see `memory`.

## Limits

`rate_limit_tier` caps requests per minute, tokens per minute and per
day, and tool calls per minute and per day. Tool calls count against a global bucket, and `elevated` /
`restricted` tools also count against their own. A limit of 0 means
uncapped. Per-minute limits scale by `burst_multiplier`. Daily limits do
not.
