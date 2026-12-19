---
slug: ai-gateway-reply-verification
title: "Every AI answer is checked against its tools"
summary: "AI Gateway now verifies each finished answer against what its tools returned, in code and then with a judge model each tenant can choose. A failing answer is sent back once, and the verdict is recorded."
status: active
release_stage: preview
published_at: "2026-11-29"
audiences: [users, developers, administrators]
services: [ds-ai-gateway, ds-config]
owner: ds-ai-gateway
cta:
  label: "Read the service guide"
  url: "https://github.com/grasp-labs/commons/blob/main/book/ai-commons.pdf"
---

# Every AI answer is checked against its tools

When the assistant finishes an answer, the gateway now checks it against the
record: the tools it ran, what they returned, and what you asked. Code checks
first catch a tool that never ran or failed, an answer cut short, and an id,
link or figure that appears in no result. Then a **judge model** reads the run
and says whether the answer is true to it.

An answer that fails is sent back to the model once, with the reason, so it can
look again or call the tool it skipped. The gateway never rewrites an answer.

- **Administrators** choose the judge on the tenant's LLM profile in Config
  (`judge_model_id`), any model in the catalogue. Without one, the answer's own
  model judges.
- **Developers** read the verdict as `x_ds_verification` on the response, and
  can skip the judge or require tools per request (`X-DS-Judge`,
  `X-DS-Require-Tools`).
- **Quality** is measurable: ds-skill-sink stores each verdict and the calls
  that failed beside the conversation, and a failed answer no longer counts as
  a kept result when ranking skills.

In preview: the gateway change ships with its next release.
