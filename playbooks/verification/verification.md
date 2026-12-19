---
name: verification
slug: verification
domain: verification
description: "How the AI Gateway verifies a finished reply: the code checks (tools, completion, grounding), the judge model and how it is chosen (X-DS-Judge, the LLM profile's judge_model_id, the deployment default, the request's model), the single retry, the x_ds_verification verdict, and where verdicts and failed calls are recorded."
when_to_use: "A reply was sent back or delivered with verdict fail, x_ds_verification shows findings or unchecked, X-DS-Judge returned 422, choosing or changing a tenant's judge model, requiring tools with X-DS-Require-Tools, or reading verdicts and call_errors from stored conversations."
prefer_skills: []
related_tools: [cat, ls, info]
examples: []
---

When a harness run finishes, the gateway checks its reply against what it
observed: the calls it ran, their results and the input. On by default.

## Code checks

- `tools`: a required tool never succeeded, the last step failed, or the reply
  writes a tool call or result out as text.
- `completion`: cut off at `max_tokens`, empty, or stopped at a bound.
- `grounding`: a UUID, URL, email or 3+ digit number in the reply is in no
  tool result, call argument, user message or system prompt. Numbers match on
  digits, so `1,284,330` and `1284330` agree. Images and documents make it
  `unchecked`, not passed.

A number in no result, when it is the only finding and the judge is on, is
`appealed`: the judge must work it out from what the run returned. A sum of two
figures passes; a total over a result too long to show is sent back, to be
computed by a tool. An id, a link or an address is never appealed.

## The judge

A reply that passes the code checks goes to the judge: one model call, with no
tools, asking whether the reply is true to the run. The most specific choice
wins:

1. `X-DS-Judge: <model>`: must be in `allowed_models` and the region pin,
   otherwise 422. `X-DS-Judge: off` skips the judge.
2. The LLM profile's `judge_model_id` (ds-config), resolved as `judge_model`.
   Any catalogue model, allowed or not; a caller cannot name it.
3. The deployment default.
4. The request's own model.

A profile or deployment judge outside the region pin gives way to the next.
A judge that fails, times out (15 s) or answers out of form changes nothing:
the verdict carries `unchecked: ["judge"]`. Judge tokens are billed under the
run's model.

Set it with `write` on `/config/llm/profiles/<uuid>` and `judge_model_id`; an
unknown model is 422. A full replace that omits it clears it, and deleting the
model clears it. Check with `cat /config/llm/profiles/<uuid>/resolved`.

## Retry

| Finding | Effect |
|---|---|
| Missing required tool, tool call as text, ungrounded value, empty reply, judge finding | Sent back once with the findings; the loop continues. A second failure is delivered with `fail` |
| Last step failed, `max_tokens`, a bound | `fail`, no retry |

The gateway never rewrites a reply. On a stream the failed reply is already
sent: a blank line and an `x_ds_progress` `retry` event precede the second
reply. Drop the text before `retry` and keep it out of history.

## Request headers

- `X-DS-Require-Tools: search_orders, get_invoice`: tools that must have run
  successfully. They are not forced.
- `X-DS-Self-Check: off`: drops the system-prompt line asking the model to
  check its reply before ending its turn.

## The verdict

`x_ds_verification` on the response, on the final chunk when streaming:

```json
{"verdict": "pass", "judge_ms": 1360, "mode": "enforce", "self_check": true,
 "judge_model": "eu.anthropic.claude-opus-5-5", "retried": true,
 "first": {"verdict": "fail", "appealed": ["4,950"], "findings": [
   {"check": "grounding", "source": "judge", "reason": "the invoice shows 4410 NOK, not 4,950"}]}}
```

The top level checks the delivered reply (`verdict`, `findings`, `unchecked`,
`judge_ms`, `appealed`); `first` is the reply that was sent back. A finding's
`source` is `code` or `judge`. `judge_model` is absent when nothing judged.

No verdict for a run that errors or is suspended, or when the harness is
bypassed (see `ds-ai-gateway`).

The verdict and `call_errors` (each failed model, judge or tool call: `turn`,
`target`, `error`, `retried`) are on the request trace and on the conversation
record. ds-skill-sink stores both on the request's last message in
`llm_conversation_message` (`verification`, `call_errors`) and erases them
with the user.

On the ledger, a call that succeeded once is `verify_failed` instead of
`user_kept` when the reply failed. Tool ranking ignores it; a skill run that
is not `user_kept` is not a success. Skill capture does not read it yet.
