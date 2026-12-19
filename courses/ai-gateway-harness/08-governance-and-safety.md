---
title: Governance and safety
---
# Lesson 7 — Governance and safety

A model that can call tools can also call the wrong ones. This lesson shows what
stands between the model and a harmful action. The key idea: **safety is
enforced where tools are dispatched, not by asking the model to behave.**

## The gates, in order

Every real tool call, including each step of a skill, passes one chokepoint in
the harness (`dispatchTool`). The gates run in this order:

```
model asks for a tool
  1. Allowlist      is this tool granted to the tenant?
  2. Plan posture   is this run allowed to change things?
  3. Access rules   does a rule ask for a person's yes first?
  4. Rate limit     is there quota left?
  5. Dispatch       ds-tools or the MCP server (MCP adds an IAM check)
  6. Record         ledger events, retries, error routing
```

The order matters. A tool the tenant was never granted is refused as "not
permitted", which is more useful than blaming plan posture. A call plan posture
refuses never asks anyone. A call that will not run is never
charged quota.

## Gate 1 — The allowlist

Acme's LLM profile lists the tools it has been granted. A tool outside the list
is refused with an error the model can read, and it never reaches ds-tools:

```
tool not permitted: rm is not in this tenant's allowlist
```

For MCP tools the allowlist is narrowed further to what IAM grants the caller
(lesson 8), so an approved tool Kari may not use is neither shown nor callable.

ds-tools then checks tenant access again on its side. Two independent checks.

## Gate 2 — Plan posture: look, don't touch

A caller can ask for a plan instead of action:

```http
X-DS-Posture: plan
```

In plan posture, **reads run and writes are refused, always.** It does not rely
on the model following instructions; the dispatch path itself refuses.

Whether a tool "writes" comes from the catalogue. Each tool declares an `effect`:

| Tool | Effect | Why |
|---|---|---|
| `cat`, `ls`, `find`, `grep`, `schema`, `status` | read | only observe |
| `inspect`, `transcribe`, `extract` | read | read a file; any file they save is delivery of the answer |
| `write`, `rm`, `run` | write | change, delete or start something |
| `generate_image`, `frames` | write | new files are the product |
| anything unclassified | **write** | unknown is treated as dangerous |

The model's product in plan posture is a proposal, sent through the `propose_plan`
tool: a draft skill, with placeholders for results that do not exist yet ("the
file id step 1 will return"). It can then be reviewed and run as a skill.

Plan posture is refused, not ignored, when it cannot be honoured. Asking for a
plan in `fast` mode, or with `tool_choice: "none"`, gets a clear error instead of
a normal answer that would look safe but was not constrained.

## Gate 3 — Access rules: allow, ask or deny

The rules are Acme's IAM policies, not the gateway's. A statement names a tool
and the paths it covers:

```json
{ "sid": "AskBeforeChangingReports", "effect": "ask",
  "actions": ["tools:invokeTool"],
  "resources": ["crn:aic:*:tools:*:write:reports/**"],
  "conditions": { "StringNotEquals": { "tools:consent": "given" } } }
```

| Effect | Meaning |
|---|---|
| allow | runs |
| ask | runs only after a person who may approve says yes |
| deny | never runs; no approval lifts it |

Deny beats ask, ask beats allow, and no rule is a deny. ds-tools decides each
call where it is made, so nothing the gateway gets wrong can run one.

### Ask — a person says yes

The model calls `write /reports/globex-2026-09.md`. Before a turn's calls run,
the gateway asks ds-tools about all of them. This one waits, so **nothing in the
turn runs**. ds-tools records one approval in ds-config, and the turn ends with
a text saying what waits (the tool, the path, the arguments) and how to answer,
plus the waiting call, carrying its `approval_ref`.

Kari replies "yes" (or "ok", "approve", "go ahead"…, as the whole message). The
gateway passes her yes on to ds-config, runs the call as her, and lets the model
describe the result.

```
pending ──approve──▶ approved ──claim──▶ executing ──▶ executed
   │                                         └──────▶ failed
   ├──reject──▶ rejected
   └──24 hours──▶ expired
```

Points worth knowing:

- **The model never approves.** Nor does an app or an agent: ds-config takes a
  yes only from a person who may answer. Who that is, is an IAM permission.
- **The gateway keeps nothing.** The approval is a row in ds-config
  (`llm_governance_approval`); the waiting call lives in the conversation the
  client replays.
- **The record decides, not the reply.** A client can show its own approval
  card and answer in ds-config. If Kari may not approve, someone who may does
  it there. Her next request then runs the call.
- **Anything other than a clear yes leaves it waiting.** "Hmm, what folder is
  that?" runs nothing; the model answers the question. The gateway never
  rejects for anyone: a reject is given in ds-config, with a reason.
- **One yes, one call.** The call runs once, with the arguments shown. A
  changed call is asked about again.
- **Consent skips the question.** With a yes, a person can say "don't ask
  again", for this conversation or always. The condition in the rule above
  allows it; a rule without it asks every time, as the platform's rules on AI
  config, billing and the vault do.
- Secrets are never shown in an ask: password fields are masked.

A skill asks **once** for every step whose arguments are known up front, and one
yes runs them all. A step that needs an earlier step's output is asked about
when it is reached.

## Gate 4 — Rate limits

Limits live in Valkey and are shared by all replicas:

- requests per minute, charged at the door (`429` when over);
- tokens per minute and per day, charged after each answer;
- concurrent sessions per tenant;
- tool calls per minute, by cost tier (`standard`, `elevated`, `restricted`),
  charged **before** dispatch, so a throttled call is never run or billed.

A tool throttled mid-loop comes back to the model as a readable error ("retry
after 12s"), not as a failed request.

## After dispatch — when a tool fails, who fixes it?

Every failure has a class, and the class decides who can unblock it:

| Route | Classes | What happens |
|---|---|---|
| Model | validation, not_found, conflict | the error goes back to the model, which can fix its arguments |
| Retry | timeout, upstream_unavailable | the gateway retries a few times with back-off (a timeout is not retried), then hands the error to the model |
| Step in | unauthenticated, unauthorised, cancelled | the run stops; a person must act (log in, get access) |
| Terminal | internal, unknown | the error goes back to the model as a failed result; it can work around the broken tool |

The model is never asked to fix what only a person can fix. It would just waste
turns.

## Guardrails

Each tenant can turn on `pii_redaction` (emails, card numbers, US social
security numbers, IBANs) and `profanity_filter`. They mask text in the request, the
response, streamed chunks, and tool results inside the loop. If a guardrail
fails, the turn is refused rather than served unguarded.

## Modes: how much may the model reach for?

Posture asks "may it change things?". Mode asks "how much may it reach for?". They
are separate settings.

| Mode | What the model gets |
|---|---|
| `fast` | no tools; one direct model call |
| `adaptive` (default) | meta-tools + working set |
| `auto` | as adaptive, plus `request_more_tools` and `request_reasoning` to escalate itself |

In `auto`, the model can ask for extended reasoning on the next turn, within the
tenant's reasoning budget per session. When the budget is spent, the tool answers
`{"allowed": false}` and the model carries on without it.

The tenant's `max_turns` is a ceiling: a request can lower it, never raise it.

## Check yourself

1. The model is in plan posture and calls `extract` on a PDF. Does it run?
2. Kari replies "yes, but use the /archive folder" to an approval question. Is
   the write approved?
3. Why is the tool rate limit charged *before* dispatch?
4. A tool returns `unauthorised`. Does the model get a chance to retry?

<details><summary>Answers</summary>

1. Yes. `extract` is classified `read`: the file it saves only delivers what was
   asked for, and the source is untouched.
2. No. Only a clear approval, as the whole message, counts. Nothing runs, the
   call keeps waiting, and the model can propose a write to `/archive` instead.
3. So a throttled call is never run, and therefore never billed by ds-tools.
4. No. It is a "step in" failure: the run stops and the error goes to the caller,
   because only a person can grant access.

</details>

Next: Lesson 8 — External MCP servers
