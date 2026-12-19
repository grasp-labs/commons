---
title: Protection
---
# Protection

**Access rules** are IAM policies. Each matches a tool call on its tool and
path:

| Rule | In the AIC chat |
|---|---|
| **allow** | Runs |
| **ask** | The AI stops and asks. The exact call runs once a person who may approve says yes, within 24 hours |
| **deny** | Never runs |

Deny beats ask, ask beats allow. The defaults ask on every `write`, `rm` and
`run`. Changes to the AI profile, billing and the vault ask every time; other
questions a user can switch off with "don't ask again". Decide who may
**approve**: it is a permission of its own.

**Instructions and guardrails** in the profile are added to every
conversation. Use them for tone, language and what the AI must never do.

Do not rely on redaction to remove Norwegian national identity numbers.
Keep personal data out of prompts and files the AI reads.
