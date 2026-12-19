---
slug: ds-channels-preview
title: "Preview: outbound messaging with ds-channels"
summary: "ds-channels is in development preview: send to members, verified channels, contacts and direct addresses over email, SMS, Slack, Teams and Google Chat, governed by two public IAM policies."
status: active
release_stage: preview
published_at: "2026-11-24"
audiences: [users, developers, administrators]
services: [ds-channels, ds-iam]
owner: ds-channels
cta:
  label: "Read the service guide"
  url: "https://github.com/grasp-labs/commons/blob/main/book/ai-commons.pdf"
---

# Outbound messaging is in development preview

ds-channels now runs in development. Applications send Markdown messages to
tenant members, verified channels, saved contacts, or a direct email address
or mobile number, over email, SMS, Slack, Microsoft Teams and Google Chat.

Every send is idempotent, passes the tenant's send rules and opt-outs, and
reports `sent`, `delivered` or `failed`. Every email and SMS carries an
opt-out.

Administrators grant access with two public IAM policies:
`service.channels.user` to send and manage one's own contacts and rules, and
`service.channels.admin` for channels, installs, suppressions and privacy
requests.

The assistant cannot send messages yet, and workflow and pipeline
notifications do not use ds-channels yet. Interfaces may change before
production.
