---
name: send
slug: send
domain: tool
description: Playbook for the send tool, covering recipient paths, fallback over kinds, confirmation, scheduling, refusals and what a queued message means.
when_to_use: Send a message to a person or a channel by email, SMS, Slack, Teams or Google Chat. The return value is a queued message, not a delivery.
prefer_skills: []
related_tools: [send, status, ls, cat]
examples: []
---

`send` posts one message through ds-channels under the caller's identity.
`to` is a `/channels` path or a list of up to 50; `body` is Markdown.

## Recipients

| Path | Reaches |
| --- | --- |
| `/channels/email/<address>` | an email address |
| `/channels/sms/<number>` | a mobile number; without a country code, Norway |
| `/channels/chat/<email>` | that person in the tenant's own Slack, Teams or Google Chat |
| `/channels/slack\|teams\|google_chat/<email>` | the same, in that tool only |
| `/channels/<kind>/<channel name>` | a verified channel, e.g. `/channels/teams/sales-norway`; `ls /channels` lists them |
| `/channels/contacts/<uuid>` | one of the caller's contacts; `ls /channels/contacts` lists them |

A list entry may be a fallback list for one address, tried in order:
`["/channels/chat/erik@firm.no", "/channels/email/erik@firm.no"]`.

- "SMS Knut on 912 34 567: the report is due" →
  `{to: "/channels/sms/91234567", body: "The report is due."}`
- "Tell Anna and Erik on Teams" →
  `{to: ["/channels/teams/anna@firm.no", "/channels/teams/erik@firm.no"], body: "…"}`

## Rules

- **Never guess a recipient.** Use the address the user gave or one from
  tenant data; when more than one person matches, ask. There is no
  directory search yet.
- **Every send is confirmed.** The gateway shows the user each recipient
  as normalized, the kind and route taken, any deferral and the message as
  it will look. Do not send again after a refusal without a change.
- **`send_at`** schedules up to 30 days ahead (RFC 3339). Quiet hours may
  hold a send; the result says until when.
- **Queued is not delivered.** The result lists `/channels/messages/<id>`;
  `status` on one says what became of it. Say "queued" until `status` says
  `delivered`. Canceling is not available yet.
- **One send, one message.** A retry of the same call never sends twice; a
  new call does. If unsure whether a send landed, ask the user rather than
  sending again.
- **No files, no buttons.** `links` and answer actions are not available
  yet; put what the recipient needs in the body.
- **Refusals carry the next step.** `suppressed`: the recipient opted
  out, do not send again. `channel_not_verified`: the recipient has not
  confirmed. `not_installed`: a tenant admin must connect the tool, or
  send by email. `recipient_unreachable`: not in the tenant's chat, send
  email. `country_not_allowed`, `tier_limit`, `rule_denied`: relay as is.
