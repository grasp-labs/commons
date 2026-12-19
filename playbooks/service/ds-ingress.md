---
name: "ds-ingress: webhook triggers"
slug: ds-ingress
domain: service
description: "How ds-ingress turns a verified webhook into runs: which route matches the event scheme, which blocks it publishes, and what the workflow, clone and pipeline receive."
when_to_use: "Use when a POST reached ds-ingress and you need the route, the published payload, or why a repeat did or did not start a run. Creating the event, the secret and the URL is the event playbook."
prefer_skills: []
related_tools: [cat, ls, status]
examples: []
---
ds-ingress receives the POST and publishes one run per compute block mapped to the event. The event, its scheme and its keys are ds-config rows. The signing secret is the ds-vault secret those keys name. Create them with the `event` playbook.

The URL is `POST /api/ingress/v1/<route>/<event_id>/`. Development is `/api/ingress-dev/v1/`. `<event_id>` is the config event's UUID. The route is the scheme:

| scheme | route |
| --- | --- |
| `standard_webhooks` | `standard-webhooks` |
| `http_message_signatures` | `http-signatures` |
| `oauth2` | `oauth/webhook` |
| `legacy` | `webhook` |

A scheme on another route is 400. An unknown id is 404. A status other than `active` is 409 (unset still runs). Each active mapped workflow, clone and pipeline is published on its `topic_id`. None active is 409.

A workflow or clone run receives the JSON body as `payload`. A body of 800 KiB or more, or an event that does not fit a Kafka message, is stored in the tenant data lake and sent as `payload_uri`. A pipeline run's payload is the mapping's `settings`. Bronze reads the source dataset (`pipeline-triggers`).

On `standard-webhooks` and `http-signatures`, a message already published is remembered for 10 minutes and a repeat returns 200. `legacy` and `oauth2` each start a run. Failure codes and the vendor presets: `event`.
