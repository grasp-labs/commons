---
name: "ds-channels: outbound messaging"
slug: ds-channels
domain: service
description: "Playbook for outbound messaging (email, SMS, Slack, Teams, Google Chat): what ds-channels sends, who may send, what the assistant can and cannot send today, and how to answer notification requests without overpromising."
when_to_use: "A user asks to be notified, emailed, texted or pinged in Slack, Teams or Google Chat, wants alerts when a job succeeds or fails, asks who may send messages, or asks whether AI Commons can send messages on their behalf."
prefer_skills: []
related_tools: [send, status, ls, cat]
examples: []
---

## What exists today

- **The assistant sends with `send`** (see the `send` playbook): email,
  SMS, and chat messages through the tenant's own Slack, Teams or Google
  Chat install. Every send is confirmed by the user first. The tool is
  offered only where the tenant allows it.
- **Queued is not delivered.** `send` returns `/channels/messages/<id>`;
  `status` on it says what became of the message, `ls /channels/messages`
  lists the caller's messages. Canceling is not available yet. Claim
  delivery only once `status` says `delivered`.
- **Not available yet:** directory search ("find Anna"), messages to
  people in other organizations' chat, replies and answer buttons, file
  links, and workflow or pipeline `settings.notify`. Do not promise them or
  improvise them through `run`, a workflow or a raw provider call.
- **The email activity** in a workflow still sends through the platform's
  Microsoft Graph mailbox (see the `workflow-functional` playbook).

## What ds-channels sends

One message (Markdown, at most 100 KB) to one recipient or up to 50, all
queued or none. A recipient is a direct address or number, a chat user by
email in the tenant's own workspace, a verified channel (an opted-in email
or SMS, or a chat channel the app joined), or one of the sender's contacts.
A direct recipient may fall back over kinds of the same address, e.g. chat
then email.

SMS goes only to numbers in the tenant's SMS countries (EEA, Switzerland and
the UK at most). Sends can be scheduled up to 30 days ahead; quiet hours
defer instead of refusing. Every email and SMS carries an opt-out and every
chat DM mute buttons; opted-out or bounced recipients are refused, and the
tenant cannot lift a recipient's opt-out.

## Who may send

Access is ordinary IAM. Bind a published policy to a group (see the
`ds-iam` playbook):

| Policy | Gives |
| --- | --- |
| `service.channels.user` | send to channels, direct email, SMS and chat; own messages, contacts and send rules; read channels, rules and countries |
| `service.channels.admin` | everything in the tenant: channels, installs, suppressions, tenant rules, privacy requests, countries |
| `ChannelsAgentLimits` | attach beside the user policy: agents only message colleagues in the tenant's chat, at most 5 per request |
| `ChannelsAuditor` | read channels, messages, rules, suppressions and installs; cannot send |

Further restrictions (no SMS, internal domains only) are tenant deny
statements. Volume and timing belong in send rules, not IAM.

## Answering a notification request

1. For a message now or at a set time, use `send`: find the address first,
   ask when more than one person matches, never guess.
2. For job outcomes, offer an email task on the workflow; `settings.notify`
   sends nothing yet.
3. A refusal names its reason and next step: relay it. `not_installed`
   means a tenant admin must connect the chat tool; `recipient_unreachable`
   means the person is not in the tenant's chat, so send email.
