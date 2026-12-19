---
slug: ai-gateway-user-facts
title: "Chat remembers what you ask it to"
summary: "AI Gateway chat can now keep short facts you explicitly ask it to remember, and forget them on request. Facts are per user, per tenant, and context only."
status: active
release_stage: update
published_at: "2026-11-11"
audiences: [users, developers]
services: [ds-ai-gateway]
owner: ds-ai-gateway
cta:
  label: "Read the service guide"
  url: "https://github.com/grasp-labs/commons/blob/main/book/ai-commons.pdf"
---

# Chat remembers what you ask it to

Ask the assistant to remember something, and it keeps it across sessions:
"always answer in Norwegian", "my team owns the sales datalake". Ask it to
forget, and the fact is removed.

Facts are saved only on your explicit request. You can keep up to 30 facts of
at most 300 characters each, scoped to you in one tenant. They are redacted
before storage and given to later chats as your notes, never as instructions.

Facts are not recall. `recall` searches summaries of your earlier sessions;
facts answer "what did I ask you to always know about me?" Plan mode cannot
change facts; fast mode and the MCP endpoint do not use them.
